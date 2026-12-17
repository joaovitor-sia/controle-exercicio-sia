"""Anexos: bloqueio de arquivos perigosos, download seguro e .zip de todos os anexos."""
import io
import os
import zipfile

import pytest

from controle import config


def anexar(c, sid, arquivos, obs="teste"):
    return c.post(f"/passos/{sid}/anexar", data={"csrf": "t", "observacao": obs,
                  "arquivos": [(io.BytesIO(b), n) for n, b in arquivos]},
                  content_type="multipart/form-data", follow_redirects=True)


def qtd(db, sid):
    return db.execute("SELECT COUNT(*) FROM anexos WHERE passo_id=?", (sid,)).fetchone()[0]


@pytest.mark.parametrize("nome,conteudo", [
    ("virus.exe", b"MZ\x90"), ("script.ps1", b"Get-Item"), ("pagina.html", b"<script>"),
    ("relatorio.pdf.exe", b"MZ"), ("atalho.LNK", b"L\x00"), ("img.svg", b"<svg/>"),
    ("disfarcado.pdf", b"MZ\x90\x00 programa"),
])
def test_recusa_arquivo_perigoso(cu, novo_controle, passo, db, nome, conteudo):
    sid = passo(novo_controle())["id"]
    r = anexar(cu, sid, [(nome, conteudo)])
    assert qtd(db, sid) == 0 and "Recusado(s) por segurança" in r.get_data(as_text=True)


def test_lote_com_um_ruim_nao_grava_nada(cu, novo_controle, passo, db):
    sid = passo(novo_controle())["id"]
    anexar(cu, sid, [("ok.pdf", b"%PDF-1.4"), ("ruim.bat", b"echo")])
    assert qtd(db, sid) == 0


def test_aceita_e_serve_com_seguranca(cu, novo_controle, passo, db):
    sid = passo(novo_controle())["id"]
    anexar(cu, sid, [("relatorio.pdf", b"%PDF-1.4 x"), ("planilha.xlsx", b"PK\x03\x04"), ("ARQ.REM", b"0001"),
                     ("semextensao", b"dados"), ("compactado.zip", b"PK\x03\x04")])
    assert qtd(db, sid) == 5
    ids = {a["nome_original"]: a["id"] for a in db.execute("SELECT * FROM anexos WHERE passo_id=?", (sid,))}
    r = cu.get(f"/anexos/{ids['relatorio.pdf']}?abrir=1")
    assert r.mimetype == "application/pdf" and "inline" in r.headers.get("Content-Disposition", "")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    r.close()
    # um .html anexado antes da regra é sempre baixado, nunca aberto
    db.execute("UPDATE anexos SET nome_original='antigo.html' WHERE id=?", (ids["semextensao"],))
    r = cu.get(f"/anexos/{ids['semextensao']}?abrir=1")
    assert "attachment" in r.headers.get("Content-Disposition", "") and r.mimetype == "application/octet-stream"
    r.close()


def test_zip_de_todos_os_anexos(ca, anonimo, novo_controle, passo, db):
    pid = novo_controle(nome="Teste Zip", ano=2099)
    pag = ca.get(f"/processos/{pid}").get_data(as_text=True)
    assert "Nenhum arquivo anexado ainda." in pag
    assert ca.get(f"/processos/{pid}/anexos.zip").status_code == 302

    decreto = passo(pid, "item LIKE 'Obter o decreto%'")["id"]
    comp = passo(pid, "item LIKE 'Comparar lançamentos do Imob%'")["id"]
    livro = passo(pid, "item LIKE 'Consultar, imprimir%'")["id"]
    anexar(ca, decreto, [("decreto.pdf", b"%PDF decreto")], "Decreto 45/2098")
    anexar(ca, decreto, [("decreto.pdf", b"%PDF v2")], "Decreto retificado")
    anexar(ca, comp, [("comparativo: 5.18?.xlsx", b"planilha")], "Comparativo IPTU")
    anexar(ca, livro, [("livro.pdf", b"%PDF livro")], "Livro impresso")

    r = ca.get(f"/processos/{pid}/anexos.zip")
    assert r.status_code == 200 and r.mimetype == "application/zip"
    zf = zipfile.ZipFile(io.BytesIO(r.data))
    nomes = zf.namelist()
    assert len(nomes) == 5
    assert any(n.startswith("1 - Geral/01 - Obter o decreto") for n in nomes)
    assert any(n.startswith("2 - Imobiliário/") for n in nomes)
    assert any(n.endswith("decreto (2).pdf") for n in nomes)
    assert any("comparativo- 5.18-.xlsx" in n for n in nomes)
    assert zf.read(next(n for n in nomes if n.endswith("livro.pdf"))) == b"%PDF livro"
    indice = zf.read("00 - Índice dos anexos.txt").decode("utf-8-sig")
    assert all(t in indice for t in ("Decreto 45/2098", "Decreto retificado", "Comparativo IPTU", "Livro impresso"))
    assert "\r\n" in indice and "\r\r" not in indice

    # arquivo sumido do disco: o zip sai mesmo assim e o índice avisa
    a = db.execute("SELECT arquivo FROM anexos WHERE passo_id=?", (livro,)).fetchone()
    os.remove(os.path.join(config.ANEXOS_DIR, *a["arquivo"].split("/")))
    zf = zipfile.ZipFile(io.BytesIO(ca.get(f"/processos/{pid}/anexos.zip").data))
    assert len(zf.namelist()) == 4
    assert "ARQUIVO NÃO ENCONTRADO" in zf.read("00 - Índice dos anexos.txt").decode("utf-8-sig")

    assert anonimo.get(f"/processos/{pid}/anexos.zip").status_code == 302
