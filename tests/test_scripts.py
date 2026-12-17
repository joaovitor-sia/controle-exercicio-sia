"""Scripts auxiliares: dados de demonstração e gerador do manual."""
import os
import sqlite3
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(RAIZ, "scripts", "criar_dados_demo.py")


def rodar(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CONTROLE_")}
    return subprocess.run([sys.executable, DEMO, *args], capture_output=True, text=True, env=env, cwd=RAIZ,
                          timeout=120)


def test_dados_demo_criados_so_com_ficticios(tmp_path):
    pasta = tmp_path / "demo"
    r = rodar(str(pasta), "--senha", "x-teste")
    assert r.returncode == 0, r.stderr
    con = sqlite3.connect(pasta / "controle.db")
    nomes = {n for (n,) in con.execute("SELECT nome FROM municipios")}
    assert "Vila Fictícia" in nomes and len(nomes) == 7
    assert con.execute("SELECT COUNT(*) FROM processos").fetchone()[0] == 9
    assert con.execute("SELECT COUNT(*) FROM passos WHERE feito=1").fetchone()[0] > 100
    assert con.execute("SELECT COUNT(*) FROM usuarios WHERE admin=1").fetchone()[0] == 1
    con.close()
    # não sobrescreve uma pasta que já tem banco
    assert rodar(str(pasta)).returncode != 0


def test_dados_demo_recusa_pasta_real():
    r = rodar(os.path.join(RAIZ, "dados"))
    assert r.returncode != 0 and "REAL" in r.stderr


def test_manual_converte_markdown():
    sys.path.insert(0, os.path.join(RAIZ, "scripts"))
    import gerar_manual_pdf as g
    with open(g.ORIGEM, encoding="utf-8") as f:
        doc = g.montar_html(f.read())
    assert "SIA 7 e SIA 8" in doc and "<h2>" in doc and "<table>" in doc
    assert "](" not in doc, "links em Markdown precisam virar texto"
