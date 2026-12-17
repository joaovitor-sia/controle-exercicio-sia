"""Sugestões, backup, permissões e páginas gerais."""
import io
import os
import sqlite3
import zipfile
from datetime import datetime, timedelta

from controle import app as flask_app
from controle import config

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 50


def enviar(c, titulo, texto, imgs=()):
    return c.post("/sugestoes", data={"csrf": "t", "titulo": titulo, "texto": texto,
                                      "imagens": [(io.BytesIO(b), n) for n, b in imgs]},
                  content_type="multipart/form-data")


def total(db):
    return db.execute("SELECT COUNT(*) FROM sugestoes").fetchone()[0]


# ---------------------------------------------------------------- sugestões

def test_sugestao_validacoes(cu, db):
    n0 = total(db)
    enviar(cu, "", "sem título")
    r = enviar(cu, "Teste", "texto", [("virus.png", b"MZ\x90\x00 nao e imagem")])
    assert "não é uma imagem aceita" in r.get_data(as_text=True)
    enviar(cu, "Teste", "texto", [("doc.pdf", b"%PDF")])
    enviar(cu, "Teste", "texto", [(f"{i}.png", PNG) for i in range(6)])
    assert total(db) == n0


def test_sugestao_fluxo_completo(ca, cu, anonimo, db):
    enviar(cu, "Filtro por responsável", "Seria bom filtrar.", [("tela.png", PNG), ("foto.jpg", JPG)])
    s = db.execute("SELECT * FROM sugestoes ORDER BY id DESC LIMIT 1").fetchone()
    ims = db.execute("SELECT * FROM sugestao_imagens WHERE sugestao_id=?", (s["id"],)).fetchall()
    assert s["situacao"] == "Nova" and len(ims) == 2
    r = cu.get(f"/sugestoes/imagem/{ims[0]['id']}")
    assert r.mimetype == "image/png" and r.headers.get("X-Content-Type-Options") == "nosniff"
    r.close()
    assert anonimo.get(f"/sugestoes/imagem/{ims[0]['id']}").status_code == 302

    cu.post(f"/sugestoes/{s['id']}/responder", data={"csrf": "t", "situacao": "Feita", "resposta": "x"})
    assert db.execute("SELECT situacao FROM sugestoes WHERE id=?", (s["id"],)).fetchone()[0] == "Nova"
    ca.post(f"/sugestoes/{s['id']}/responder", data={"csrf": "t", "situacao": "Planejada", "resposta": "Boa ideia!"})
    assert "Boa ideia!" in cu.get("/sugestoes?situacao=Planejada").get_data(as_text=True)
    cu.post(f"/sugestoes/{s['id']}/excluir", data={"csrf": "t"})
    assert db.execute("SELECT COUNT(*) FROM sugestoes WHERE id=?", (s["id"],)).fetchone()[0] == 1

    ca.post(f"/sugestoes/{s['id']}/excluir", data={"csrf": "t"})
    assert db.execute("SELECT COUNT(*) FROM sugestoes WHERE id=?", (s["id"],)).fetchone()[0] == 0
    assert not os.path.exists(os.path.join(config.SUGESTOES_DIR, str(s["id"])))


def test_sugestao_escapa_html(cu):
    enviar(cu, "<script>alert(1)</script>", "<img src=x onerror=alert(1)>")
    pag = cu.get("/sugestoes").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in pag and "<img src=x onerror" not in pag


# ---------------------------------------------------------------- backup

def test_backup_gera_zip_completo_e_limpa_antigos(ca, cu, novo_controle, passo, tmp_path):
    pid = novo_controle()
    ca.post(f"/passos/{passo(pid)['id']}/anexar", data={"csrf": "t", "observacao": "decreto",
            "arquivos": (io.BytesIO(b"%PDF conteudo"), "decreto.pdf")}, content_type="multipart/form-data")
    assert cu.get("/backup").status_code == 403
    assert ca.get("/backup").status_code == 200

    caminho = config.backup.fazer()
    with zipfile.ZipFile(caminho) as zf:
        nomes = zf.namelist()
        assert "dados/controle.db" in nomes and nomes.count("dados/controle.db") == 1
        assert "dados/chave_secreta.txt" in nomes and "LEIA-ME.txt" in nomes
        assert any(n.startswith("dados/anexos/") and n.endswith(".pdf") for n in nomes)
        (tmp_path / "r.db").write_bytes(zf.read("dados/controle.db"))
    r = sqlite3.connect(tmp_path / "r.db")
    assert r.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert r.execute("SELECT COUNT(*) FROM processos WHERE id=?", (pid,)).fetchone()[0] == 1
    r.close()

    nome = os.path.basename(caminho)
    assert ca.get(f"/backup/{nome}").status_code == 200
    assert ca.get("/backup/..%2Fdados%2Fcontrole.db").status_code == 404

    destino = config.backup.destino
    for dias in (2, 5, 10):
        d = datetime.now() - timedelta(days=dias)
        open(os.path.join(destino, f"backup-controle-{d:%Y-%m-%d_%H%M%S}.zip"), "wb").close()
    config.backup.limpar()
    datas = [dt for _, _, dt in config.backup.listar()]
    assert all(dt > datetime.now() - timedelta(days=3, hours=1) for dt in datas), "só ficam até 3 dias"


# ---------------------------------------------------------------- páginas e permissões

def test_paginas_exigem_login(anonimo):
    for url in ("/", "/sugestoes", "/backup", "/usuarios"):
        assert anonimo.get(url).status_code == 302, url


def test_favicon_sem_login(anonimo):
    r = anonimo.get("/favicon.ico")
    assert r.status_code == 200 and r.mimetype == "image/svg+xml" and b"SIA" in r.data
    r.close()


def test_post_sem_csrf_e_recusado(novo_controle, db):
    c = flask_app.test_client()
    with c.session_transaction() as s:
        s["uid"] = db.execute("SELECT id FROM usuarios WHERE login='ana'").fetchone()[0]
        s["csrf"] = "certo"
    r = c.post("/processos/novo", data={"csrf": "errado", "municipio": "Sem CSRF", "exercicio": 2030,
                                        "sistema": "SIA 7"})
    assert r.status_code in (400, 403)
    assert not db.execute("SELECT 1 FROM municipios WHERE nome='Sem CSRF'").fetchone()


def test_usuario_comum_nao_ve_usuarios(cu):
    assert cu.get("/usuarios").status_code == 403


def test_login_e_senha_errada(anonimo):
    with anonimo.session_transaction() as s:
        s["csrf"] = "t"
    assert anonimo.post("/login", data={"login": "ana", "senha": "x"}).status_code == 400, "sem CSRF é recusado"
    r = anonimo.post("/login", data={"csrf": "t", "login": "ana", "senha": "errada"}, follow_redirects=True)
    assert "Login ou senha inválidos." in r.get_data(as_text=True)
    r = anonimo.post("/login", data={"csrf": "t", "login": "ana", "senha": "senha-teste-123"})
    assert r.status_code == 302
    with anonimo.session_transaction() as s:
        assert s.get("uid")
