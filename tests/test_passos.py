"""Marcar/desmarcar passos, anotações, Água e Esgoto e edição do modelo dos passos."""
import io
import json
import re

from controle import app as flask_app
from controle import banco, regras
from controle import checklists as P

FECHAR = P.PASSO_FECHAR_EXERCICIO


def feito(db, sid):
    return db.execute("SELECT feito FROM passos WHERE id=?", (sid,)).fetchone()[0]


def ultimo_hist(db, pid):
    return db.execute("SELECT acao, observacao FROM historico WHERE processo_id=? ORDER BY id DESC LIMIT 1",
                      (pid,)).fetchone()


def marcar(c, sid, **k):
    return c.post(f"/passos/{sid}/marcar", data={"csrf": "t", **k})


# ---------------------------------------------------------------- marcar e desmarcar

def test_desmarcar_exige_motivo(cu, novo_controle, passo, db):
    pid = novo_controle()
    s = passo(pid, "gera_relatorio=0 AND item<>?", (FECHAR,))
    marcar(cu, s["id"])
    assert feito(db, s["id"]) == 1
    marcar(cu, s["id"])
    assert feito(db, s["id"]) == 1
    marcar(cu, s["id"], motivo="marquei errado")
    assert feito(db, s["id"]) == 0
    assert ultimo_hist(db, pid)["observacao"] == "Motivo: marquei errado"


def test_relatorio_sem_anexo_exige_justificativa(cu, novo_controle, passo, db):
    pid = novo_controle()
    rel = passo(pid, "gera_relatorio=1")
    marcar(cu, rel["id"])
    assert feito(db, rel["id"]) == 0
    marcar(cu, rel["id"], justificativa="município não usa")
    assert feito(db, rel["id"]) == 1
    rel2 = passo(pid, "gera_relatorio=1 AND id<>?", (rel["id"],))
    cu.post(f"/passos/{rel2['id']}/anexar", data={"csrf": "t", "observacao": "ok",
            "arquivos": (io.BytesIO(b"x"), "r.txt")}, content_type="multipart/form-data")
    marcar(cu, rel2["id"])
    assert feito(db, rel2["id"]) == 1 and ultimo_hist(db, pid)["observacao"] is None


def test_fechar_exercicio_pede_confirmacoes_e_lista_pendencias(cu, novo_controle, passo, db):
    pid = novo_controle()
    f = passo(pid, "item=?", (FECHAR,))
    marcar(cu, f["id"])
    assert feito(db, f["id"]) == 0
    marcar(cu, f["id"], confirmo="1")
    assert feito(db, f["id"]) == 0
    pag = cu.get(f"/processos/{pid}").get_data(as_text=True)
    listas = [json.loads(b.replace("&#34;", '"').replace("&quot;", '"'))
              for b in re.findall(r"data-pendentes='([^']*)'", pag)]
    pend = [x for x in listas if x]
    assert len(pend) == 1 and len(pend[0]) > 20
    marcar(cu, f["id"], confirmo="1", confirmo_pendentes="1")
    assert feito(db, f["id"]) == 1
    assert ultimo_hist(db, pid)["observacao"].startswith("Fechamento marcado com passos pendentes")


def test_abas_e_fases_concluidas_ficam_verdes(ca, novo_controle, db):
    pid = novo_controle()
    db.execute("UPDATE passos SET feito=1 WHERE processo_id=?", (pid,))
    pag = ca.get(f"/processos/{pid}").get_data(as_text=True)
    assert pag.count('class="aba-btn completa"') == 5
    assert 'class="fase completa"' in pag and "· concluída" in pag
    parcial = novo_controle()
    assert "aba-btn completa" not in ca.get(f"/processos/{parcial}").get_data(as_text=True)


# ---------------------------------------------------------------- Água e Esgoto

def test_municipio_sem_agua(ca, novo_controle, db):
    pid = novo_controle()
    agua = db.execute("SELECT * FROM passos WHERE processo_id=? AND modulo='Água e Esgoto' ORDER BY ordem",
                      (pid,)).fetchall()
    assert len(agua) == 5
    marcar(ca, agua[1]["id"])
    assert "de 45 passos" in ca.get(f"/processos/{pid}").get_data(as_text=True)

    ca.post(f"/processos/{pid}/sem-agua", data={"csrf": "t", "sem_agua": "1"})
    pag = ca.get(f"/processos/{pid}").get_data(as_text=True)
    assert "0 de 40 passos" in pag and "não se aplica</span>" in pag
    assert len(re.findall(r'<li id="passo-\d+"[^>]*class="passo[^"]*\banulado\b', pag)) == 5
    assert pag.count('disabled title="Não se aplica') == 5

    marcar(ca, agua[0]["id"])
    assert feito(db, agua[0]["id"]) == 0
    ca.post(f"/passos/{agua[3]['id']}/anexar", data={"csrf": "t", "observacao": "x",
            "arquivos": (io.BytesIO(b"x"), "a.txt")}, content_type="multipart/form-data")
    assert db.execute("SELECT COUNT(*) FROM anexos WHERE passo_id=?", (agua[3]["id"],)).fetchone()[0] == 0

    fechar = db.execute("SELECT * FROM passos WHERE processo_id=? AND item=?", (pid, FECHAR)).fetchone()
    with flask_app.test_request_context():
        pend = regras.pendencias_fechamento(fechar)
    assert pend and not any("Água e Esgoto" in x for x in pend)

    ca.post(f"/processos/{pid}/sem-agua", data={"csrf": "t", "sem_agua": "0"})
    assert "1 de 45 passos" in ca.get(f"/processos/{pid}").get_data(as_text=True)


# ---------------------------------------------------------------- anotações

def test_anotacoes_varias_por_passo(ca, cu, cu2, novo_controle, passo, db):
    pid = novo_controle()
    sid = passo(pid)["id"]
    n = lambda: db.execute("SELECT COUNT(*) FROM anotacoes WHERE passo_id=?", (sid,)).fetchone()[0]
    cu.post(f"/passos/{sid}/anotacao", data={"csrf": "t", "anotacao": "   "})
    assert n() == 0
    cu.post(f"/passos/{sid}/anotacao", data={"csrf": "t", "anotacao": "Primeira: ofício 12/2026"})
    cu2.post(f"/passos/{sid}/anotacao", data={"csrf": "t", "anotacao": "Segunda: cliente confirmou"})
    assert n() == 2
    pag = cu.get(f"/processos/{pid}").get_data(as_text=True)
    assert 0 < pag.find("Primeira: ofício") < pag.find("Segunda: cliente")
    ini = pag.find(f'action="/passos/{sid}/anotacao"')
    trecho = pag[ini:pag.find("</form>", ini)]
    assert "></textarea>" in trecho and "Primeira" not in trecho, "o campo de nova anotação deve vir vazio"

    ids = [r[0] for r in db.execute("SELECT id FROM anotacoes WHERE passo_id=? ORDER BY id", (sid,))]
    cu2.post(f"/anotacoes/{ids[0]}/excluir", data={"csrf": "t"})
    assert n() == 2, "outro usuário não exclui anotação alheia"
    cu.post(f"/anotacoes/{ids[0]}/excluir", data={"csrf": "t"})
    assert n() == 1
    ca.post(f"/anotacoes/{ids[1]}/excluir", data={"csrf": "t"})
    assert n() == 0
    assert db.execute("SELECT COUNT(*) FROM historico WHERE acao='Excluiu anotação' AND processo_id=? "
                      "AND observacao LIKE '%Primeira: ofício%'", (pid,)).fetchone()[0] == 1


def test_anotacao_com_html_e_escapada(cu, novo_controle, passo):
    pid = novo_controle()
    cu.post(f"/passos/{passo(pid)['id']}/anotacao", data={"csrf": "t", "anotacao": "<script>alert(1)</script>"})
    assert "<script>alert(1)</script>" not in cu.get(f"/processos/{pid}").get_data(as_text=True)


def test_migracao_da_anotacao_antiga(tmp_path):
    import sqlite3
    con = sqlite3.connect(tmp_path / "antigo.db")
    con.executescript(banco.SCHEMA)
    con.execute("INSERT INTO processos (municipio_id, exercicio, criado_em) VALUES (1, 2020, '2020-01-01')")
    con.execute("INSERT INTO passos (processo_id, ordem, fase, item, anotacao) VALUES (1, 1, 'Abertura', 'x', ?)",
                ("Anotação antiga: backup em D:\\bkp",))
    banco.migrar_anotacoes(con)
    banco.migrar_anotacoes(con)  # rodar de novo não duplica
    linhas = con.execute("SELECT texto FROM anotacoes").fetchall()
    assert len(linhas) == 1 and linhas[0][0].startswith("Anotação antiga")
    assert con.execute("SELECT anotacao FROM passos").fetchone()[0] is None
    con.close()


# ---------------------------------------------------------------- modelo editável

def test_blocos_de_edicao_escondidos_por_padrao(ca, novo_controle, monkeypatch):
    pid = novo_controle(sistema="SIA 8")
    pag = ca.get(f"/processos/{pid}").get_data(as_text=True)
    assert "modelo-form" not in pag and "manual-form" not in pag
    monkeypatch.setitem(flask_app.config, "EDITAR_PASSOS", True)
    pag = ca.get(f"/processos/{pid}").get_data(as_text=True)
    assert "modelo-form" in pag and "manual-form" in pag


def test_editar_modelo_do_passo(ca, cu, novo_controle, db, admin_id):
    a, b, c_feito = (novo_controle(sistema="SIA 8") for _ in range(3))
    sete = novo_controle(sistema="SIA 7")
    db.execute("UPDATE passos SET feito=1, feito_por=? WHERE processo_id=? AND item=?", (admin_id, c_feito, FECHAR))
    p = lambda pid, item=FECHAR: db.execute("SELECT * FROM passos WHERE processo_id=? AND item=?",
                                            (pid, item)).fetchone()
    sa = p(a)
    assert sa["onde"] == P.A_DEFINIR_8
    cu.post(f"/passos/{sa['id']}/modelo", data={"csrf": "t", "onde": "hack", "observacao": ""})
    assert p(a)["onde"] == P.A_DEFINIR_8, "usuário comum não edita o modelo"

    novo = "Principal → 1.1 Entidade → Fechar Exercício"
    ca.post(f"/passos/{sa['id']}/modelo", data={"csrf": "t", "onde": novo, "observacao": "Nova", "aplicar": "1"})
    assert p(a)["onde"] == novo and p(b)["onde"] == novo
    assert p(c_feito)["onde"] == P.A_DEFINIR_8, "passo já feito não muda"
    assert p(sete)["onde"] != novo, "SIA 7 não é afetado"
    d = novo_controle(sistema="SIA 8")
    assert p(d)["onde"] == novo and p(d)["observacao"] == "Nova", "controle novo nasce com o ajuste"

    # campo vazio num passo "A definir" continua a definir
    sv = p(a, "Cancelar lançamentos indevidos ou prescritos")
    ca.post(f"/passos/{sv['id']}/modelo", data={"csrf": "t", "onde": "", "observacao": "Orientação"})
    assert p(a, "Cancelar lançamentos indevidos ou prescritos")["onde"] == P.A_DEFINIR_8

    # voltar ao texto original apaga o ajuste do modelo
    padrao = next(x for x in P.PASSOS_SIA8 if x[2] == FECHAR)
    ca.post(f"/passos/{sa['id']}/modelo", data={"csrf": "t", "onde": padrao[3], "observacao": padrao[4]})
    assert not db.execute("SELECT 1 FROM modelo_passos WHERE sistema='SIA 8' AND item=?", (FECHAR,)).fetchone()


def test_link_do_manual_por_sistema(ca, cu, novo_controle, passo, db):
    p8, outro8, p7 = novo_controle(sistema="SIA 8"), novo_controle(sistema="SIA 8"), novo_controle(sistema="SIA 7")
    item = "Abrir o novo exercício sem fechar o anterior"
    s8 = passo(p8, "item=?", (item,))
    for url in ("javascript:alert(1)", "file://servidor/x.pdf"):
        ca.post(f"/passos/{s8['id']}/manual", data={"csrf": "t", "url": url})
    cu.post(f"/passos/{s8['id']}/manual", data={"csrf": "t", "url": "https://exemplo.com/x"})
    assert not db.execute("SELECT 1 FROM manuais WHERE item=?", (item,)).fetchone()
    ca.post(f"/passos/{s8['id']}/manual", data={"csrf": "t", "url": "https://exemplo.com/sia8", "titulo": "M8"})
    assert "https://exemplo.com/sia8" in ca.get(f"/processos/{outro8}").get_data(as_text=True)
    assert "https://exemplo.com/sia8" not in ca.get(f"/processos/{p7}").get_data(as_text=True)
    ca.post(f"/passos/{s8['id']}/manual", data={"csrf": "t", "url": ""})
    assert not db.execute("SELECT 1 FROM manuais WHERE item=?", (item,)).fetchone()


def test_migracao_dos_links_de_manual(tmp_path):
    import sqlite3
    con = sqlite3.connect(tmp_path / "antigo.db")
    con.execute("CREATE TABLE usuarios (id INTEGER PRIMARY KEY)")
    con.execute("CREATE TABLE manuais (modulo TEXT, item TEXT, url TEXT, titulo TEXT, atualizado_por INTEGER, "
                "atualizado_em TEXT, PRIMARY KEY (modulo, item))")
    con.execute("INSERT INTO manuais VALUES ('Geral', 'x', 'https://a', 't', NULL, '2026-01-01')")
    banco.migrar_manuais(con)
    banco.migrar_manuais(con)
    assert con.execute("SELECT sistema, url FROM manuais").fetchall() == [("SIA 7", "https://a")]
    con.close()
