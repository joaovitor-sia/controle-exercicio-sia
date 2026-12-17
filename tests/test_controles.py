"""Criação de controles, sistema SIA 7/SIA 8, tela inicial e troca de sistema."""
import re

from controle import checklists as P
from controle import formatos
from conftest import nome_unico


def contar(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]


def test_criar_exige_sistema(ca, db):
    nome = nome_unico()
    r = ca.post("/processos/novo", data={"csrf": "t", "municipio": nome, "exercicio": 2030}, follow_redirects=True)
    assert "Escolha o sistema" in r.get_data(as_text=True)
    ca.post("/processos/novo", data={"csrf": "t", "municipio": nome, "exercicio": 2030, "sistema": "SIA 9"})
    assert contar(db, "SELECT COUNT(*) FROM municipios m JOIN processos p ON p.municipio_id=m.id WHERE m.nome=?",
                  nome) == 0


def test_cria_checklist_de_cada_sistema(novo_controle, db):
    p7, p8 = novo_controle(sistema="SIA 7"), novo_controle(sistema="SIA 8")
    assert contar(db, "SELECT COUNT(*) FROM passos WHERE processo_id=?", p7) == len(P.PASSOS)
    assert contar(db, "SELECT COUNT(*) FROM passos WHERE processo_id=?", p8) == len(P.PASSOS_SIA8)
    assert db.execute("SELECT sistema FROM processos WHERE id=?", (p8,)).fetchone()[0] == "SIA 8"


def test_nao_duplica_municipio_e_exercicio(ca, novo_controle, db):
    nome = nome_unico()
    novo_controle(nome=nome, ano=2031)
    r = ca.post("/processos/novo", data={"csrf": "t", "municipio": nome.upper(), "exercicio": 2031,
                                         "sistema": "SIA 8"}, follow_redirects=True)
    assert "já tem controle" in r.get_data(as_text=True)
    assert contar(db, "SELECT COUNT(*) FROM processos p JOIN municipios m ON m.id=p.municipio_id "
                      "WHERE m.nome=?", nome) == 1


def test_controle_novo_herda_cliente_e_sem_agua(ca, novo_controle, db):
    nome = nome_unico()
    p1 = novo_controle(nome=nome, ano=2040)
    ca.post(f"/processos/{p1}/sem-agua", data={"csrf": "t", "sem_agua": "1"})
    ca.post(f"/processos/{p1}/dados", data={"csrf": "t", "cliente": "Willian", "excecoes": "x", "erros": "",
                                            "saldo_anterior": "10,00", "saldo_inicial": "", "saldo_justificativa": ""})
    p2 = novo_controle(nome=nome, ano=2041)
    r = db.execute("SELECT * FROM processos WHERE id=?", (p2,)).fetchone()
    assert r["sem_agua"] == 1 and r["cliente"] == "Willian"
    assert r["excecoes"] is None and r["saldo_anterior"] is None


def test_tela_inicial_situacao_sistema_e_filtros(ca, novo_controle, db):
    ano = 2050
    nao, pre, fim = (novo_controle(nome=nome_unico("Sit"), ano=ano) for _ in range(3))
    p8 = novo_controle(nome=nome_unico("Sit"), ano=ano, sistema="SIA 8")
    db.execute("UPDATE passos SET feito=1 WHERE processo_id=? AND ordem=1", (pre,))
    db.execute("UPDATE passos SET feito=1 WHERE processo_id=?", (fim,))
    pag = ca.get(f"/?exercicio={ano}").get_data(as_text=True)

    def situacao(pid):
        nome = db.execute("SELECT m.nome FROM processos p JOIN municipios m ON m.id=p.municipio_id WHERE p.id=?",
                          (pid,)).fetchone()[0]
        i = pag.find(f'data-municipio="{nome}"')
        return re.search(r'data-situacao="([^"]+)"', pag[i:i + 300]).group(1)

    assert situacao(nao) == "Não iniciado"
    assert situacao(pre) == "Em Pré-Abertura"
    assert situacao(fim) == "Concluído"
    assert situacao(p8) == "Não iniciado"
    assert 'data-sistema="SIA 8"' in pag and 'id="filtro-sistema"' in pag and 'id="filtro-municipio"' in pag
    assert 'class="tabela ordenavel"' in pag
    # a janela de novo controle exige o sistema
    assert 'type="radio" name="sistema" value="SIA 8" required' in pag


def test_trocar_sistema_de_controle_nao_iniciado(ca, cu, novo_controle, db):
    pid = novo_controle(sistema="SIA 8")
    cu.post(f"/processos/{pid}/sistema", data={"csrf": "t", "sistema": "SIA 7"})
    assert db.execute("SELECT sistema FROM processos WHERE id=?", (pid,)).fetchone()[0] == "SIA 8"
    ca.post(f"/processos/{pid}/sistema", data={"csrf": "t", "sistema": "SIA 7"})
    assert db.execute("SELECT sistema FROM processos WHERE id=?", (pid,)).fetchone()[0] == "SIA 7"
    assert contar(db, "SELECT COUNT(*) FROM passos WHERE processo_id=?", pid) == len(P.PASSOS)
    assert db.execute("SELECT detalhe FROM historico WHERE processo_id=? AND acao='Trocou o sistema do controle'",
                      (pid,)).fetchone()[0] == "SIA 8 → SIA 7"
    assert ca.get(f"/processos/{pid}/historico").status_code == 200


def test_nao_troca_sistema_de_controle_iniciado(ca, novo_controle, passo, db):
    pid = novo_controle(sistema="SIA 8")
    ca.post(f"/passos/{passo(pid)['id']}/anotacao", data={"csrf": "t", "anotacao": "começou"})
    ca.post(f"/processos/{pid}/sistema", data={"csrf": "t", "sistema": "SIA 7"})
    assert db.execute("SELECT sistema FROM processos WHERE id=?", (pid,)).fetchone()[0] == "SIA 8"
    assert "já foi iniciado" in ca.get(f"/processos/{pid}").get_data(as_text=True)


def test_renomear_municipio(ca, cu, novo_controle, db):
    nome = nome_unico("Renomear")
    p1, p2 = novo_controle(nome=nome, ano=2060), novo_controle(nome=nome, ano=2061)
    mid = db.execute("SELECT municipio_id FROM processos WHERE id=?", (p1,)).fetchone()[0]
    outro = nome_unico("Outro")
    novo_controle(nome=outro)
    cu.post(f"/municipios/{mid}/renomear", data={"csrf": "t", "nome": "Hack", "pid": p1})
    assert db.execute("SELECT nome FROM municipios WHERE id=?", (mid,)).fetchone()[0] == nome
    r = ca.post(f"/municipios/{mid}/renomear", data={"csrf": "t", "nome": outro.upper(), "pid": p1},
                follow_redirects=True)
    assert "Já existe o município" in r.get_data(as_text=True)
    ca.post(f"/municipios/{mid}/renomear", data={"csrf": "t", "nome": "  Nome   Novo  ", "pid": p1})
    assert db.execute("SELECT nome FROM municipios WHERE id=?", (mid,)).fetchone()[0] == "Nome Novo"
    assert contar(db, "SELECT COUNT(*) FROM historico WHERE acao='Renomeou o município' AND processo_id IN (?,?)",
                  p1, p2) == 2
    # libera o nome para outras execuções
    ca.post(f"/municipios/{mid}/renomear", data={"csrf": "t", "nome": nome_unico("Renomeado"), "pid": p1})


def test_dados_do_controle_e_saldo(ca, novo_controle, db):
    pid = novo_controle()

    def salvar(**campos):
        dados = {"csrf": "t", "cliente": "", "excecoes": "", "erros": "", "saldo_anterior": "",
                 "saldo_inicial": "", "saldo_justificativa": ""}
        dados.update(campos)
        ca.post(f"/processos/{pid}/dados", data=dados)
        return db.execute("SELECT * FROM processos WHERE id=?", (pid,)).fetchone()

    p = salvar(cliente="Willian (Tributos)", saldo_anterior="965.436,18", saldo_inicial="R$ 1.212.309,23")
    assert p["saldo_anterior"] == 965436.18 and p["saldo_inicial"] == 1212309.23
    assert formatos.diferenca_saldo(p) == 246873.05 and formatos.saldo_pendente(p)
    assert "sem justificativa" in ca.get(f"/processos/{pid}").get_data(as_text=True)
    p = salvar(cliente="Willian (Tributos)", saldo_anterior="965.436,18", saldo_inicial="1.212.309,23",
               saldo_justificativa="Cliente excluiu dívidas")
    assert not formatos.saldo_pendente(p)
    assert salvar(saldo_anterior="abc")["saldo_anterior"] == 965436.18
    assert salvar(saldo_anterior="nan")["saldo_anterior"] == 965436.18
