"""Cria uma pasta de dados de DEMONSTRAÇÃO, só com municípios e pessoas fictícios.

Serve para mostrar o site, fazer capturas de tela para a documentação e experimentar
mudanças sem tocar nos dados reais.

Uso (na pasta do projeto):
    .venv\\Scripts\\python.exe scripts\\criar_dados_demo.py C:\\Temp\\demo-controle

Depois, para abrir o site com esses dados numa porta separada (o site real continua na 8585):
    set CONTROLE_DADOS=C:\\Temp\\demo-controle
    set CONTROLE_BACKUP=C:\\Temp\\demo-controle\\backups
    set CONTROLE_PORTA=8686
    .venv\\Scripts\\python.exe app.py

Login do administrador da demonstração: usuário "demo". A senha é a passada em --senha
(padrão: "demonstracao"). Use só nesta pasta de demonstração.
"""
import argparse
import io
import os
import random
import sqlite3
import sys
from datetime import datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (município, exercício, sistema, quanto já foi feito, sem Água e Esgoto)
CONTROLES = [
    ("Vila Fictícia", 2025, "SIA 7", 1.0, False),
    ("Vila Fictícia", 2026, "SIA 7", 0.62, False),
    ("Campo Exemplo", 2026, "SIA 7", 1.0, True),
    ("Porto Modelo", 2025, "SIA 7", 1.0, False),
    ("Porto Modelo", 2026, "SIA 7", 0.35, False),
    ("Santa Demonstração", 2026, "SIA 8", 0.2, False),
    ("Serra Teste", 2026, "SIA 7", 0.06, True),
    ("Lago Imaginário", 2026, "SIA 8", 0.0, False),
    ("Monte Amostra", 2026, "SIA 7", 0.85, False),
]
USUARIOS = [("demo", "Administrador Demo", 1), ("ana", "Ana Exemplo", 0), ("bruno", "Bruno Exemplo", 0),
            ("carla", "Carla Exemplo", 0)]
ANOTACOES = ["Decreto nº 45/2025 recebido por e-mail do cliente.", "Backup salvo em D:\\Backups\\antes-abertura.",
             "Cliente pediu para aguardar a aprovação da planta genérica.", "Ofício 12/2026 enviado à Fazenda.",
             "Conferido com o setor de tributos: valores ok."]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", help="pasta nova (ou vazia) onde criar os dados de demonstração")
    ap.add_argument("--senha", default="demonstracao", help="senha de todos os usuários da demonstração")
    args = ap.parse_args()

    pasta = os.path.abspath(args.pasta)
    if os.path.normcase(pasta).startswith(os.path.normcase(os.path.join(RAIZ, "dados"))):
        sys.exit("Recusado: esta é a pasta de dados REAL do site.")
    if os.path.exists(os.path.join(pasta, "controle.db")):
        sys.exit(f"Recusado: {pasta} já tem um banco. Escolha uma pasta nova ou vazia.")

    os.environ["CONTROLE_DADOS"] = pasta
    os.environ["CONTROLE_BACKUP"] = os.path.join(pasta, "backups")
    sys.path.insert(0, RAIZ)
    from werkzeug.security import generate_password_hash  # noqa: E402

    # Lê CONTROLE_DADOS ao carregar e cria o banco vazio.
    from controle import app as flask_app  # noqa: E402
    from controle.banco import agora  # noqa: E402
    from controle.config import DB_PATH  # noqa: E402

    con = sqlite3.connect(DB_PATH, isolation_level=None)
    con.row_factory = sqlite3.Row
    ids = {}
    for login, nome, admin in USUARIOS:
        ids[login] = con.execute(
            "INSERT INTO usuarios (login, nome, senha_hash, admin, criado_em) VALUES (?,?,?,?,?)",
            (login, nome, generate_password_hash(args.senha), admin, agora())).lastrowid

    def cliente(login):
        c = flask_app.test_client()
        with c.session_transaction() as s:
            s["uid"], s["csrf"] = ids[login], "demo"
        return c

    rnd = random.Random(2026)
    equipe = ["ana", "bruno", "carla"]
    agora = datetime.now()
    for nome, ano, sistema, fracao, sem_agua in CONTROLES:
        quem = rnd.choice(equipe)
        cliente(quem).post("/processos/novo", data={"csrf": "demo", "municipio": nome, "exercicio": ano,
                                                     "sistema": sistema})
        pid = con.execute("SELECT p.id FROM processos p JOIN municipios m ON m.id = p.municipio_id "
                          "WHERE m.nome = ? AND p.exercicio = ?", (nome, ano)).fetchone()[0]
        c = cliente(quem)
        if sem_agua:
            c.post(f"/processos/{pid}/sem-agua", data={"csrf": "demo", "sem_agua": "1"})
        c.post(f"/processos/{pid}/dados", data={
            "csrf": "demo", "cliente": f"Setor de Tributos de {nome}", "excecoes": "", "erros": "",
            "saldo_anterior": "1.254.300,00" if fracao == 1 else "", "saldo_inicial": "1.298.710,45" if fracao == 1 else "",
            "saldo_justificativa": "Diferença conferida com o relatório de inscrições do exercício." if fracao == 1 else ""})

        passos = con.execute("SELECT * FROM passos WHERE processo_id=? AND NOT (? AND modulo='Água e Esgoto') "
                             "ORDER BY ordem", (pid, sem_agua)).fetchall()
        feitos = passos[:round(len(passos) * fracao)]
        inicio = (agora - timedelta(days=400 if ano == 2025 else rnd.randint(20, 40)))
        for i, s in enumerate(feitos):
            c = cliente(rnd.choice(equipe))
            if s["gera_relatorio"] and i % 3 == 0:
                c.post(f"/passos/{s['id']}/anexar", data={
                    "csrf": "demo", "observacao": "Relatório de conferência (exemplo)",
                    "arquivos": (io.BytesIO(b"%PDF-1.4\n% arquivo de demonstracao\n"), "relatorio-exemplo.pdf")},
                    content_type="multipart/form-data")
            c.post(f"/passos/{s['id']}/marcar", data={"csrf": "demo", "justificativa": "Conferido na tela (demonstração).",
                                                      "confirmo": "1", "confirmo_pendentes": "1"})
            quando = (inicio + timedelta(hours=i * 9 + rnd.randint(0, 5))).strftime("%Y-%m-%d %H:%M:%S")
            con.execute("UPDATE passos SET feito_em=? WHERE id=?", (quando, s["id"]))
            con.execute("UPDATE historico SET em=? WHERE passo_id=?", (quando, s["id"]))
            if i % 7 == 2:
                cliente(rnd.choice(equipe)).post(f"/passos/{s['id']}/anotacao",
                                                 data={"csrf": "demo", "anotacao": rnd.choice(ANOTACOES)})
        con.execute("UPDATE historico SET em=? WHERE processo_id=? AND passo_id IS NULL",
                    (inicio.strftime("%Y-%m-%d %H:%M:%S"), pid))
        con.execute("UPDATE processos SET criado_em=? WHERE id=?",
                    ((inicio - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"), pid))
    con.execute("UPDATE anotacoes SET em=(SELECT feito_em FROM passos WHERE passos.id=anotacoes.passo_id) "
                "WHERE EXISTS (SELECT 1 FROM passos WHERE passos.id=anotacoes.passo_id AND feito_em IS NOT NULL)")
    con.execute("UPDATE anexos SET enviado_em=(SELECT feito_em FROM passos WHERE passos.id=anexos.passo_id) "
                "WHERE EXISTS (SELECT 1 FROM passos WHERE passos.id=anexos.passo_id AND feito_em IS NOT NULL)")
    con.close()
    print(f"Dados de demonstração criados em {pasta}: {len(CONTROLES)} controles, {len(USUARIOS)} usuários.")


if __name__ == "__main__":
    main()
