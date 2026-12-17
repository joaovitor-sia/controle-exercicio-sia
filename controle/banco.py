"""Banco SQLite: esquema, migrações de bancos antigos, conexão por requisição e histórico."""
import sqlite3
from datetime import datetime

from flask import abort, g, session

from . import app
from .config import DB_PATH


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def fechar_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY,
    login TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    admin INTEGER NOT NULL DEFAULT 0,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS municipios (
    id INTEGER PRIMARY KEY,
    nome TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS processos (
    id INTEGER PRIMARY KEY,
    municipio_id INTEGER NOT NULL REFERENCES municipios(id),
    exercicio INTEGER NOT NULL,
    criado_por INTEGER REFERENCES usuarios(id),
    criado_em TEXT NOT NULL,
    sem_agua INTEGER NOT NULL DEFAULT 0,
    cliente TEXT,
    excecoes TEXT,
    erros TEXT,
    saldo_anterior REAL,
    saldo_inicial REAL,
    saldo_justificativa TEXT,
    sistema TEXT NOT NULL DEFAULT 'SIA 7',
    UNIQUE (municipio_id, exercicio)
);
CREATE TABLE IF NOT EXISTS passos (
    id INTEGER PRIMARY KEY,
    processo_id INTEGER NOT NULL REFERENCES processos(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    fase TEXT NOT NULL,
    item TEXT NOT NULL,
    onde TEXT,
    observacao TEXT,
    gera_relatorio INTEGER NOT NULL DEFAULT 0,
    modulo TEXT,
    feito INTEGER NOT NULL DEFAULT 0,
    feito_por INTEGER REFERENCES usuarios(id),
    feito_em TEXT,
    anotacao TEXT
);
CREATE TABLE IF NOT EXISTS anexos (
    id INTEGER PRIMARY KEY,
    passo_id INTEGER NOT NULL REFERENCES passos(id) ON DELETE CASCADE,
    nome_original TEXT NOT NULL,
    arquivo TEXT NOT NULL,
    tamanho INTEGER NOT NULL,
    enviado_por INTEGER REFERENCES usuarios(id),
    enviado_em TEXT NOT NULL,
    observacao TEXT
);
CREATE TABLE IF NOT EXISTS historico (
    id INTEGER PRIMARY KEY,
    processo_id INTEGER REFERENCES processos(id) ON DELETE CASCADE,
    passo_id INTEGER,
    usuario_id INTEGER REFERENCES usuarios(id),
    acao TEXT NOT NULL,
    detalhe TEXT,
    em TEXT NOT NULL,
    observacao TEXT
);
CREATE TABLE IF NOT EXISTS sugestoes (
    id INTEGER PRIMARY KEY,
    usuario_id INTEGER REFERENCES usuarios(id),
    titulo TEXT NOT NULL,
    texto TEXT NOT NULL,
    situacao TEXT NOT NULL DEFAULT 'Nova',
    resposta TEXT,
    respondido_por INTEGER REFERENCES usuarios(id),
    respondido_em TEXT,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS anotacoes (
    id INTEGER PRIMARY KEY,
    passo_id INTEGER NOT NULL REFERENCES passos(id) ON DELETE CASCADE,
    usuario_id INTEGER REFERENCES usuarios(id),
    texto TEXT NOT NULL,
    em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_anotacoes_passo ON anotacoes(passo_id);
CREATE TABLE IF NOT EXISTS manuais (
    sistema TEXT NOT NULL DEFAULT 'SIA 7',
    modulo TEXT NOT NULL,
    item TEXT NOT NULL,
    url TEXT NOT NULL,
    titulo TEXT,
    atualizado_por INTEGER REFERENCES usuarios(id),
    atualizado_em TEXT NOT NULL,
    PRIMARY KEY (sistema, modulo, item)
);
CREATE TABLE IF NOT EXISTS modelo_passos (
    sistema TEXT NOT NULL,
    modulo TEXT NOT NULL,
    item TEXT NOT NULL,
    onde TEXT,
    observacao TEXT,
    atualizado_por INTEGER REFERENCES usuarios(id),
    atualizado_em TEXT NOT NULL,
    PRIMARY KEY (sistema, modulo, item)
);
CREATE TABLE IF NOT EXISTS sugestao_imagens (
    id INTEGER PRIMARY KEY,
    sugestao_id INTEGER NOT NULL REFERENCES sugestoes(id) ON DELETE CASCADE,
    nome_original TEXT NOT NULL,
    arquivo TEXT NOT NULL,
    tamanho INTEGER NOT NULL
);
"""

# Colunas acrescentadas depois da primeira versão: (tabela, coluna, tipo).
# Bancos antigos recebem a coluna na inicialização, sem perder dados.
COLUNAS_NOVAS = [
    ("passos", "modulo", "TEXT"),
    ("processos", "sem_agua", "INTEGER NOT NULL DEFAULT 0"),
    ("processos", "cliente", "TEXT"),
    ("processos", "excecoes", "TEXT"),
    ("processos", "erros", "TEXT"),
    ("processos", "saldo_anterior", "REAL"),
    ("processos", "saldo_inicial", "REAL"),
    ("processos", "saldo_justificativa", "TEXT"),
    ("anexos", "observacao", "TEXT"),
    ("historico", "observacao", "TEXT"),
    ("processos", "sistema", "TEXT NOT NULL DEFAULT 'SIA 7'"),  # controles antigos são do SIA 7
]


def agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def iniciar_banco():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    for tabela, coluna, tipo in COLUNAS_NOVAS:
        existentes = [r[1] for r in conn.execute(f"PRAGMA table_info({tabela})")]
        if coluna not in existentes:
            conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")
    migrar_anotacoes(conn)
    migrar_manuais(conn)
    tem_usuario = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    conn.commit()
    conn.close()
    return tem_usuario > 0


def migrar_manuais(conn):
    """Os links de manual eram por (módulo, passo). Com o SIA 8 passam a ser por sistema também,
    porque o mesmo passo tem manual diferente em cada sistema. Os links antigos ficam no SIA 7."""
    if "sistema" in [r[1] for r in conn.execute("PRAGMA table_info(manuais)")]:
        return
    conn.executescript(f"""
        ALTER TABLE manuais RENAME TO manuais_antigo;
        {SCHEMA[SCHEMA.index('CREATE TABLE IF NOT EXISTS manuais'):SCHEMA.index('CREATE TABLE IF NOT EXISTS modelo_passos')]}
        INSERT INTO manuais (sistema, modulo, item, url, titulo, atualizado_por, atualizado_em)
            SELECT 'SIA 7', modulo, item, url, titulo, atualizado_por, atualizado_em FROM manuais_antigo;
        DROP TABLE manuais_antigo;
    """)


def migrar_anotacoes(conn):
    """Versões antigas tinham UMA anotação editável por passo (passos.anotacao).
    Agora cada anotação é um registro em "anotacoes". Move o texto antigo para lá,
    com o autor e a data da última edição registrada no histórico, e limpa a coluna velha."""
    for sid, texto in conn.execute("SELECT id, anotacao FROM passos WHERE anotacao IS NOT NULL").fetchall():
        if texto.strip():
            h = conn.execute("SELECT usuario_id, em FROM historico WHERE passo_id=? AND acao='Editou a anotação'"
                             " ORDER BY em DESC, id DESC LIMIT 1", (sid,)).fetchone()
            conn.execute("INSERT INTO anotacoes (passo_id, usuario_id, texto, em) VALUES (?,?,?,?)",
                         (sid, h[0] if h else None, texto.strip(), h[1] if h else agora()))
        conn.execute("UPDATE passos SET anotacao=NULL WHERE id=?", (sid,))


def titulo_passo(s):
    """Ex.: "12. [Mobiliário] Conferir descontos". Passos da aba Geral (ou de controles antigos) sem o módulo."""
    modulo = s["modulo"] if "modulo" in s.keys() else None
    prefixo = f"[{modulo}] " if modulo and modulo != "Geral" else ""
    return f"{s['ordem']}. {prefixo}{s['item']}"


def registrar(processo_id, acao, detalhe=None, passo_id=None, observacao=None):
    db().execute(
        "INSERT INTO historico (processo_id, passo_id, usuario_id, acao, detalhe, em, observacao)"
        " VALUES (?,?,?,?,?,?,?)",
        (processo_id, passo_id, session.get("uid"), acao, detalhe, agora(), observacao))


def carregar_processo(pid):
    p = db().execute("""
        SELECT p.*, m.nome AS municipio, u.nome AS criado_por_nome
        FROM processos p JOIN municipios m ON m.id = p.municipio_id
        LEFT JOIN usuarios u ON u.id = p.criado_por WHERE p.id=?""", (pid,)).fetchone()
    if not p:
        abort(404)
    return p


def carregar_passo(sid):
    s = db().execute("SELECT * FROM passos WHERE id=?", (sid,)).fetchone()
    if not s:
        abort(404)
    return s
