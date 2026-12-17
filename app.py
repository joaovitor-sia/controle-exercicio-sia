"""
Controle de Abertura e Fechamento do Exercício (SIA 7 e SIA 8)
App simples para a rede interna: municípios x exercícios, checklist dos passos,
anexos de relatórios e histórico de quem fez o quê e quando.
"""
import os
import re
import secrets
import shutil
import sqlite3
import tempfile
import uuid
import zipfile
from datetime import datetime
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template, request,
                   send_file, send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from backup import Backup
from passos import (FASES, MODULO_AGUA, MODULOS, PASSO_FECHAR_EXERCICIO, PASSOS_POR_SISTEMA, SISTEMA_PADRAO,
                    SISTEMAS)

# Nome antigo do passo de fechamento (controles criados antes da divisão em três módulos).
PASSO_FECHAR_ANTIGO = "Fechar o exercício"
ITENS_FECHAR = (PASSO_FECHAR_EXERCICIO, PASSO_FECHAR_ANTIGO)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DADOS_DIR = os.environ.get("CONTROLE_DADOS", os.path.join(BASE_DIR, "dados"))
DB_PATH = os.path.join(DADOS_DIR, "controle.db")
ANEXOS_DIR = os.path.join(DADOS_DIR, "anexos")
CHAVE_PATH = os.path.join(DADOS_DIR, "chave_secreta.txt")
SUGESTOES_DIR = os.path.join(DADOS_DIR, "sugestoes")
TAMANHO_MAX_MB = int(os.environ.get("CONTROLE_TAMANHO_MAX_MB", "100"))
# Backup automático: pasta de destino (de preferência outro disco ou pasta de rede) e dias guardados.
BACKUP_DIR = os.environ.get("CONTROLE_BACKUP", os.path.join(os.path.dirname(DADOS_DIR), "backups"))
BACKUP_DIAS = int(os.environ.get("CONTROLE_BACKUP_DIAS", "30"))
# Blocos de administrador "Caminho e orientação do passo" e "Link do manual" na página do controle.
# Ficam escondidos até haver documentação atualizada; ligue com CONTROLE_EDITAR_PASSOS=1 (iniciar.bat).
# As rotas continuam funcionando, e links de manual já cadastrados continuam aparecendo nos passos.
EDITAR_PASSOS = os.environ.get("CONTROLE_EDITAR_PASSOS", "0") == "1"

os.makedirs(ANEXOS_DIR, exist_ok=True)
os.makedirs(SUGESTOES_DIR, exist_ok=True)
backup = Backup(DADOS_DIR, DB_PATH, ANEXOS_DIR, BACKUP_DIR, BACKUP_DIAS)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = TAMANHO_MAX_MB * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

if not os.path.exists(CHAVE_PATH):
    with open(CHAVE_PATH, "w") as f:
        f.write(secrets.token_hex(32))
with open(CHAVE_PATH) as f:
    app.secret_key = f.read().strip()


# ---------------------------------------------------------------- banco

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

TAMANHO_MAX_OBS = 2000

# Condição SQL (tabela "passos" com o alias s) para os passos que CONTAM no controle:
# quando o controle está marcado como "município não possui Água e Esgoto",
# os passos dessa aba ficam anulados (fora do progresso e das pendências).
PASSO_CONTA = (f"NOT (COALESCE(s.modulo, '') = '{MODULO_AGUA}' AND "
               "(SELECT sem_agua FROM processos px WHERE px.id = s.processo_id) = 1)")


def passo_anulado(s):
    if (s["modulo"] or "") != MODULO_AGUA:
        return False
    r = db().execute("SELECT sem_agua FROM processos WHERE id=?", (s["processo_id"],)).fetchone()
    return bool(r and r["sem_agua"])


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


# ---------------------------------------------------------------- segurança

@app.before_request
def csrf_e_primeiro_acesso():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        if request.form.get("csrf") != session.get("csrf"):
            abort(400, "Formulário expirado. Volte e tente de novo.")
    # Sem nenhum usuário cadastrado, só a tela de primeiro acesso funciona.
    if request.endpoint not in ("primeiro_acesso", "static", "favicon"):
        if db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
            return redirect(url_for("primeiro_acesso"))


@app.context_processor
def contexto():
    usuario = None
    if session.get("uid"):
        usuario = db().execute("SELECT * FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
    novas = 0
    if usuario and usuario["admin"]:
        novas = db().execute("SELECT COUNT(*) FROM sugestoes WHERE situacao='Nova'").fetchone()[0]
    return {"csrf": session.get("csrf"), "usuario_atual": usuario, "sugestoes_novas": novas}


def login_obrigatorio(f):
    @wraps(f)
    def interno(*a, **k):
        if not session.get("uid"):
            return redirect(url_for("login", proximo=request.path))
        u = db().execute("SELECT ativo FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
        if not u or not u["ativo"]:
            session.clear()
            return redirect(url_for("login"))
        return f(*a, **k)
    return interno


def admin_obrigatorio(f):
    @wraps(f)
    @login_obrigatorio
    def interno(*a, **k):
        u = db().execute("SELECT admin FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
        if not u["admin"]:
            abort(403)
        return f(*a, **k)
    return interno


# ---------------------------------------------------------------- filtros

@app.template_filter("databr")
def databr(valor):
    if not valor:
        return ""
    try:
        return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return valor


@app.template_filter("moeda")
def moeda(v):
    """1234567.8 -> "1.234.567,80" (formato brasileiro)."""
    if v is None:
        return ""
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_moeda(texto):
    """Lê valor digitado: "965.436,18", "965436,18", "R$ 1.212.309,23" ou "965436.18". Vazio -> None."""
    t = (texto or "").replace("R$", "").replace(" ", "").strip()
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    valor = float(t)
    if valor != valor or valor in (float("inf"), float("-inf")):  # NaN ou infinito
        raise ValueError(texto)
    return round(valor, 2)


def diferenca_saldo(p):
    """Saldo inicial - saldo anterior, ou None se faltar um dos dois."""
    if p["saldo_anterior"] is None or p["saldo_inicial"] is None:
        return None
    return round(p["saldo_inicial"] - p["saldo_anterior"], 2)


def saldo_pendente(p):
    """Há diferença no saldo da Dívida Ativa sem justificativa?"""
    dif = diferenca_saldo(p)
    return dif is not None and abs(dif) >= 0.01 and not (p["saldo_justificativa"] or "").strip()


app.jinja_env.globals.update(diferenca_saldo=diferenca_saldo, saldo_pendente=saldo_pendente)


@app.template_filter("tamanho")
def tamanho(n):
    for un in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {un}" if un == "B" else f"{n:.1f} {un}"
        n /= 1024
    return f"{n:.1f} TB"


# ---------------------------------------------------------------- acesso

@app.route("/favicon.ico")
def favicon():
    # Alguns navegadores pedem /favicon.ico direto (ex.: ao abrir um PDF anexado).
    return send_from_directory(app.static_folder, "favicon.svg", mimetype="image/svg+xml", max_age=86400)


@app.route("/primeiro-acesso", methods=["GET", "POST"])
def primeiro_acesso():
    if db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] > 0:
        return redirect(url_for("login"))
    if request.method == "POST":
        login_ = request.form.get("login", "").strip().lower()
        nome = request.form.get("nome", "").strip()
        senha = request.form.get("senha", "")
        if not login_ or not nome or len(senha) < 6:
            flash("Preencha tudo. A senha precisa ter pelo menos 6 caracteres.", "erro")
        else:
            db().execute(
                "INSERT INTO usuarios (login, nome, senha_hash, admin, criado_em) VALUES (?,?,?,1,?)",
                (login_, nome, generate_password_hash(senha), agora()))
            db().commit()
            flash("Administrador criado. Entre com o login e a senha.", "ok")
            return redirect(url_for("login"))
    return render_template("primeiro_acesso.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db().execute("SELECT * FROM usuarios WHERE login=?",
                         (request.form.get("login", "").strip().lower(),)).fetchone()
        if u and u["ativo"] and check_password_hash(u["senha_hash"], request.form.get("senha", "")):
            session.clear()
            session["uid"] = u["id"]
            session["csrf"] = secrets.token_hex(16)
            proximo = request.args.get("proximo", "")
            return redirect(proximo if proximo.startswith("/") and not proximo.startswith("//") else url_for("inicio"))
        flash("Login ou senha inválidos.", "erro")
    return render_template("login.html")


@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))


@app.route("/minha-senha", methods=["GET", "POST"])
@login_obrigatorio
def minha_senha():
    if request.method == "POST":
        u = db().execute("SELECT * FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
        nova = request.form.get("nova", "")
        if not check_password_hash(u["senha_hash"], request.form.get("atual", "")):
            flash("Senha atual incorreta.", "erro")
        elif len(nova) < 6:
            flash("A nova senha precisa ter pelo menos 6 caracteres.", "erro")
        else:
            db().execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (generate_password_hash(nova), u["id"]))
            db().commit()
            flash("Senha alterada.", "ok")
            return redirect(url_for("inicio"))
    return render_template("minha_senha.html")


# ---------------------------------------------------------------- usuários (admin)

@app.route("/usuarios", methods=["GET", "POST"])
@admin_obrigatorio
def usuarios():
    if request.method == "POST":
        acao = request.form.get("acao")
        if acao == "criar":
            login_ = request.form.get("login", "").strip().lower()
            nome = request.form.get("nome", "").strip()
            senha = request.form.get("senha", "")
            if not login_ or not nome or len(senha) < 6:
                flash("Preencha tudo. A senha precisa ter pelo menos 6 caracteres.", "erro")
            elif db().execute("SELECT 1 FROM usuarios WHERE login=?", (login_,)).fetchone():
                flash("Já existe um usuário com esse login.", "erro")
            else:
                db().execute(
                    "INSERT INTO usuarios (login, nome, senha_hash, admin, criado_em) VALUES (?,?,?,?,?)",
                    (login_, nome, generate_password_hash(senha), 1 if request.form.get("admin") else 0, agora()))
                db().commit()
                flash(f"Usuário {login_} criado.", "ok")
        else:
            uid = int(request.form.get("id", 0))
            if uid == session["uid"] and acao in ("desativar", "tirar_admin"):
                flash("Você não pode fazer isso com o seu próprio usuário.", "erro")
            elif acao == "desativar":
                db().execute("UPDATE usuarios SET ativo=0 WHERE id=?", (uid,))
            elif acao == "ativar":
                db().execute("UPDATE usuarios SET ativo=1 WHERE id=?", (uid,))
            elif acao == "dar_admin":
                db().execute("UPDATE usuarios SET admin=1 WHERE id=?", (uid,))
            elif acao == "tirar_admin":
                db().execute("UPDATE usuarios SET admin=0 WHERE id=?", (uid,))
            elif acao == "resetar":
                nova = request.form.get("senha", "")
                if len(nova) < 6:
                    flash("A senha precisa ter pelo menos 6 caracteres.", "erro")
                else:
                    db().execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (generate_password_hash(nova), uid))
                    flash("Senha redefinida.", "ok")
            db().commit()
        return redirect(url_for("usuarios"))
    lista = db().execute("SELECT * FROM usuarios ORDER BY ativo DESC, nome").fetchall()
    return render_template("usuarios.html", lista=lista)


# ---------------------------------------------------------------- sugestões

SITUACOES_SUGESTAO = ["Nova", "Em análise", "Planejada", "Feita", "Recusada"]
MAX_IMAGENS_SUGESTAO = 5
MAX_MB_IMAGEM = 10
# Assinatura dos primeiros bytes de cada tipo de imagem aceito (não confia só na extensão).
TIPOS_IMAGEM = {
    ".png": (lambda c: c.startswith(b"\x89PNG\r\n\x1a\n"), "image/png"),
    ".jpg": (lambda c: c.startswith(b"\xff\xd8\xff"), "image/jpeg"),
    ".jpeg": (lambda c: c.startswith(b"\xff\xd8\xff"), "image/jpeg"),
    ".gif": (lambda c: c[:6] in (b"GIF87a", b"GIF89a"), "image/gif"),
    ".webp": (lambda c: c[:4] == b"RIFF" and c[8:12] == b"WEBP", "image/webp"),
}


def validar_imagem(f):
    """Devolve a extensão se o arquivo enviado for uma imagem aceita, senão None."""
    ext = os.path.splitext(f.filename or "")[1].lower()
    tipo = TIPOS_IMAGEM.get(ext)
    if not tipo:
        return None
    inicio = f.stream.read(12)
    f.stream.seek(0)
    return ext if tipo[0](inicio) else None


@app.route("/sugestoes", methods=["GET", "POST"])
@login_obrigatorio
def sugestoes():
    if request.method == "POST":
        titulo = " ".join(request.form.get("titulo", "").split())
        texto = request.form.get("texto", "").strip()
        imagens = [f for f in request.files.getlist("imagens") if f and f.filename]
        erro = None
        if not titulo or not texto:
            erro = "Preencha o título e a descrição da sugestão."
        elif len(titulo) > 150 or len(texto) > 5000:
            erro = "O título pode ter até 150 caracteres e a descrição até 5000."
        elif len(imagens) > MAX_IMAGENS_SUGESTAO:
            erro = f"Envie no máximo {MAX_IMAGENS_SUGESTAO} imagens por sugestão."
        else:
            for f in imagens:
                if not validar_imagem(f):
                    erro = f"\"{f.filename}\" não é uma imagem aceita (PNG, JPG, GIF ou WEBP)."
                    break
                f.stream.seek(0, os.SEEK_END)
                grande = f.stream.tell() > MAX_MB_IMAGEM * 1024 * 1024
                f.stream.seek(0)
                if grande:
                    erro = f"\"{f.filename}\" passa de {MAX_MB_IMAGEM} MB."
                    break
        if erro:
            flash(erro, "erro")
            return render_template("sugestoes.html", **dados_sugestoes(), form=request.form)

        cur = db().execute("INSERT INTO sugestoes (usuario_id, titulo, texto, criado_em) VALUES (?,?,?,?)",
                           (session["uid"], titulo, texto, agora()))
        sid = cur.lastrowid
        if imagens:
            pasta = os.path.join(SUGESTOES_DIR, str(sid))
            os.makedirs(pasta, exist_ok=True)
            for f in imagens:
                ext = validar_imagem(f)
                nome_disco = f"{uuid.uuid4().hex}{ext}"
                caminho = os.path.join(pasta, nome_disco)
                f.save(caminho)
                db().execute(
                    "INSERT INTO sugestao_imagens (sugestao_id, nome_original, arquivo, tamanho) VALUES (?,?,?,?)",
                    (sid, os.path.basename(f.filename.replace("\\", "/"))[:200], f"{sid}/{nome_disco}",
                     os.path.getsize(caminho)))
        db().commit()
        flash("Sugestão enviada. Obrigado!", "ok")
        return redirect(url_for("sugestoes") + f"#sugestao-{sid}")
    return render_template("sugestoes.html", **dados_sugestoes(), form={})


def dados_sugestoes():
    filtro = request.args.get("situacao", "")
    sql = """SELECT s.*, u.nome AS autor, r.nome AS respondido_por_nome FROM sugestoes s
             LEFT JOIN usuarios u ON u.id = s.usuario_id
             LEFT JOIN usuarios r ON r.id = s.respondido_por"""
    args = []
    if filtro in SITUACOES_SUGESTAO:
        sql += " WHERE s.situacao = ?"
        args.append(filtro)
    lista = db().execute(sql + " ORDER BY s.criado_em DESC, s.id DESC", args).fetchall()
    imagens = {}
    for im in db().execute("SELECT * FROM sugestao_imagens ORDER BY id"):
        imagens.setdefault(im["sugestao_id"], []).append(im)
    contagem = dict(db().execute("SELECT situacao, COUNT(*) FROM sugestoes GROUP BY situacao").fetchall())
    return {"lista": lista, "imagens": imagens, "situacoes": SITUACOES_SUGESTAO, "filtro": filtro,
            "contagem": contagem, "max_imagens": MAX_IMAGENS_SUGESTAO, "max_mb_imagem": MAX_MB_IMAGEM}


@app.route("/sugestoes/imagem/<int:iid>")
@login_obrigatorio
def imagem_sugestao(iid):
    im = db().execute("SELECT * FROM sugestao_imagens WHERE id=?", (iid,)).fetchone()
    if not im:
        abort(404)
    pasta, nome = im["arquivo"].split("/", 1)
    tipo = TIPOS_IMAGEM.get(os.path.splitext(nome)[1].lower())
    resp = send_from_directory(os.path.join(SUGESTOES_DIR, pasta), nome,
                               mimetype=tipo[1] if tipo else "application/octet-stream")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@app.route("/sugestoes/<int:sid>/responder", methods=["POST"])
@admin_obrigatorio
def responder_sugestao(sid):
    s = db().execute("SELECT * FROM sugestoes WHERE id=?", (sid,)).fetchone()
    if not s:
        abort(404)
    situacao = request.form.get("situacao", "")
    resposta = request.form.get("resposta", "").strip()
    if situacao not in SITUACOES_SUGESTAO or len(resposta) > 5000:
        flash("Situação inválida ou resposta longa demais (até 5000 caracteres).", "erro")
    else:
        db().execute("UPDATE sugestoes SET situacao=?, resposta=?, respondido_por=?, respondido_em=? WHERE id=?",
                     (situacao, resposta or None, session["uid"], agora(), sid))
        db().commit()
        flash("Sugestão atualizada.", "ok")
    return redirect(url_for("sugestoes", situacao=request.args.get("situacao", "")) + f"#sugestao-{sid}")


@app.route("/sugestoes/<int:sid>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_sugestao(sid):
    s = db().execute("SELECT * FROM sugestoes WHERE id=?", (sid,)).fetchone()
    if not s:
        abort(404)
    u = db().execute("SELECT admin FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
    if not u["admin"] and not (s["usuario_id"] == session["uid"] and s["situacao"] == "Nova"):
        flash("Só quem enviou (enquanto a sugestão está como Nova) ou um administrador pode excluí-la.", "erro")
        return redirect(url_for("sugestoes") + f"#sugestao-{sid}")
    pasta = os.path.join(SUGESTOES_DIR, str(sid))
    if os.path.isdir(pasta):
        shutil.rmtree(pasta, ignore_errors=True)
    db().execute("DELETE FROM sugestoes WHERE id=?", (sid,))
    db().commit()
    flash("Sugestão excluída.", "ok")
    return redirect(url_for("sugestoes"))


# ---------------------------------------------------------------- processos

@app.route("/")
@login_obrigatorio
def inicio():
    filtro_ano = request.args.get("exercicio", "").strip()
    filtro_mun = request.args.get("municipio", "").strip()
    sql = """
        SELECT p.id, p.exercicio, p.sem_agua, p.cliente, COALESCE(p.sistema, 'SIA 7') AS sistema, p.saldo_anterior, p.saldo_inicial, p.saldo_justificativa,
               m.nome AS municipio,
               COUNT(s.id) AS total, COALESCE(SUM(s.feito),0) AS feitos,
               SUM(CASE WHEN s.fase='Pré-Abertura' THEN 1 ELSE 0 END) AS tot_pre,
               SUM(CASE WHEN s.fase='Pré-Abertura' THEN s.feito ELSE 0 END) AS feitos_pre,
               SUM(CASE WHEN s.fase='Abertura' THEN 1 ELSE 0 END) AS tot_ab,
               SUM(CASE WHEN s.fase='Abertura' THEN s.feito ELSE 0 END) AS feitos_ab,
               SUM(CASE WHEN s.fase='Fechamento' THEN 1 ELSE 0 END) AS tot_fe,
               SUM(CASE WHEN s.fase='Fechamento' THEN s.feito ELSE 0 END) AS feitos_fe,
               (SELECT MAX(em) FROM historico h WHERE h.processo_id = p.id) AS ultima
        FROM processos p
        JOIN municipios m ON m.id = p.municipio_id
        LEFT JOIN passos s ON s.processo_id = p.id
             AND NOT (p.sem_agua = 1 AND COALESCE(s.modulo, '') = ?)
        WHERE 1=1
    """
    args = [MODULO_AGUA]  # passos de Água e Esgoto não contam quando o município não possui
    if filtro_ano.isdigit():
        sql += " AND p.exercicio = ?"
        args.append(int(filtro_ano))
    # O filtro por município é feito na própria página (instantâneo, sem acento), por isso não entra no SQL.
    sql += " GROUP BY p.id ORDER BY p.exercicio DESC, m.nome"
    processos = [dict(p, **situacao_controle(p)) for p in db().execute(sql, args)]
    anos = [r[0] for r in db().execute("SELECT DISTINCT exercicio FROM processos ORDER BY exercicio DESC")]
    municipios = db().execute("SELECT * FROM municipios ORDER BY nome").fetchall()
    # Todos os controles (sem filtro), para a janela de "Novo controle" avisar dos que já existem.
    existentes = [{"id": r["id"], "municipio": r["nome"], "exercicio": r["exercicio"], "sistema": r["sistema"]}
                  for r in db().execute(
        "SELECT p.id, m.nome, p.exercicio, COALESCE(p.sistema, 'SIA 7') AS sistema FROM processos p"
        " JOIN municipios m ON m.id = p.municipio_id ORDER BY m.nome, p.exercicio DESC")]
    return render_template("inicio.html", processos=processos, anos=anos, municipios=municipios, existentes=existentes,
                           sistemas=SISTEMAS,
                           filtro_ano=filtro_ano, filtro_mun=filtro_mun, ano_atual=datetime.now().year)


def situacao_controle(p):
    """Situação para a tela inicial: Não iniciado, Em <fase> (a primeira fase com passos pendentes) ou Concluído.
    "ordem_situacao" serve para ordenar a coluna na sequência do processo."""
    if not p["total"] or not p["feitos"]:
        return {"situacao": "Não iniciado", "classe_situacao": "nao-iniciado", "ordem_situacao": 0}
    for i, (fase, tot, feitos) in enumerate([("Pré-Abertura", p["tot_pre"], p["feitos_pre"]),
                                             ("Abertura", p["tot_ab"], p["feitos_ab"]),
                                             ("Fechamento", p["tot_fe"], p["feitos_fe"])], start=1):
        if (tot or 0) > (feitos or 0):
            classe = {"Pré-Abertura": "pre", "Abertura": "abertura", "Fechamento": "fechamento"}[fase]
            return {"situacao": f"Em {fase}", "classe_situacao": classe, "ordem_situacao": i}
    if p["feitos"] < p["total"]:  # passos de fases fora do modelo (controles antigos)
        return {"situacao": "Em andamento", "classe_situacao": "abertura", "ordem_situacao": 2}
    return {"situacao": "Concluído", "classe_situacao": "concluido", "ordem_situacao": 4}


@app.route("/processos/novo", methods=["POST"])
@login_obrigatorio
def novo_processo():
    nome = " ".join(request.form.get("municipio", "").split())
    exercicio = request.form.get("exercicio", "").strip()
    sistema = request.form.get("sistema", "").strip()
    if not nome or not exercicio.isdigit() or not (2000 <= int(exercicio) <= 2100):
        flash("Informe o município e um exercício válido (ex.: 2026).", "erro")
        return redirect(url_for("inicio"))
    if sistema not in SISTEMAS:
        flash("Escolha o sistema do município (" + " ou ".join(SISTEMAS) + ").", "erro")
        return redirect(url_for("inicio"))
    exercicio = int(exercicio)
    mun = db().execute("SELECT * FROM municipios WHERE nome = ? COLLATE NOCASE", (nome,)).fetchone()
    if not mun:
        cur = db().execute("INSERT INTO municipios (nome) VALUES (?)", (nome,))
        mun_id = cur.lastrowid
    else:
        mun_id = mun["id"]
    if db().execute("SELECT 1 FROM processos WHERE municipio_id=? AND exercicio=?", (mun_id, exercicio)).fetchone():
        flash("Esse município já tem controle para esse exercício.", "erro")
        return redirect(url_for("inicio"))
    # Herda do controle anterior mais recente do município a marcação "não possui Água e Esgoto".
    anterior = db().execute(
        "SELECT exercicio, sem_agua, cliente FROM processos WHERE municipio_id=? AND exercicio<?"
        " ORDER BY exercicio DESC LIMIT 1", (mun_id, exercicio)).fetchone()
    sem_agua = 1 if anterior and anterior["sem_agua"] else 0
    cliente = anterior["cliente"] if anterior else None  # o contato costuma ser o mesmo; pode ser editado
    cur = db().execute(
        "INSERT INTO processos (municipio_id, exercicio, criado_por, criado_em, sem_agua, cliente, sistema)"
        " VALUES (?,?,?,?,?,?,?)", (mun_id, exercicio, session["uid"], agora(), sem_agua, cliente, sistema))
    pid = cur.lastrowid
    criar_passos(pid, sistema)
    registrar(pid, "Criou o controle", f"{nome} – exercício {exercicio} – {sistema}",
              observacao=(f"Município não possui {MODULO_AGUA} (marcação herdada do controle {anterior['exercicio']})."
                          if sem_agua else None))
    db().commit()
    return redirect(url_for("processo", pid=pid))


def sistema_de(p):
    return p["sistema"] or SISTEMA_PADRAO


def padrao_passo(sistema, modulo, item):
    """(onde, observação) do passo no modelo do código (passos.py), ou None se não estiver no modelo."""
    for _f, m, i, onde, obs, _g in PASSOS_POR_SISTEMA.get(sistema, []):
        if m == modulo and i == item:
            return onde, obs
    return None


def criar_passos(pid, sistema):
    """Cria o checklist do controle a partir do modelo do sistema, com os ajustes de caminho e
    orientação que os administradores fizeram pelo site (tabela modelo_passos)."""
    ajustes = {(r["modulo"], r["item"]): r for r in
               db().execute("SELECT * FROM modelo_passos WHERE sistema=?", (sistema,))}
    for i, (fase, modulo, item, onde, obs, gera) in enumerate(PASSOS_POR_SISTEMA[sistema], start=1):
        aj = ajustes.get((modulo, item))
        if aj:
            onde, obs = aj["onde"], aj["observacao"]
        db().execute(
            "INSERT INTO passos (processo_id, ordem, fase, modulo, item, onde, observacao, gera_relatorio)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (pid, i, fase, modulo, item, onde, obs, 1 if gera else 0))


def controle_iniciado(pid):
    """Algum passo feito, anexo ou anotação: o checklist já está em uso."""
    return bool(db().execute("""
        SELECT 1 FROM passos s WHERE s.processo_id=? AND (s.feito=1
            OR EXISTS (SELECT 1 FROM anexos a WHERE a.passo_id=s.id)
            OR EXISTS (SELECT 1 FROM anotacoes n WHERE n.passo_id=s.id)) LIMIT 1""", (pid,)).fetchone())


@app.route("/processos/<int:pid>/sistema", methods=["POST"])
@admin_obrigatorio
def trocar_sistema(pid):
    p = carregar_processo(pid)
    voltar = redirect(url_for("processo", pid=pid))
    novo, atual = request.form.get("sistema", ""), sistema_de(p)
    if novo not in SISTEMAS or novo == atual:
        flash("Escolha o outro sistema.", "erro")
        return voltar
    if controle_iniciado(pid):
        flash("Este controle já foi iniciado (tem passo feito, anexo ou anotação): o sistema não pode mais ser "
              "trocado. Se for mesmo necessário, exclua o controle e crie de novo.", "erro")
        return voltar
    db().execute("DELETE FROM passos WHERE processo_id=?", (pid,))
    criar_passos(pid, novo)
    db().execute("UPDATE processos SET sistema=? WHERE id=?", (novo, pid))
    registrar(pid, "Trocou o sistema do controle", f"{atual} → {novo}",
              observacao="O checklist foi refeito com os passos do " + novo + ".")
    db().commit()
    flash(f"Sistema trocado para o {novo}. O checklist foi refeito com os passos do {novo}.", "ok")
    return voltar


@app.route("/passos/<int:sid>/modelo", methods=["POST"])
@admin_obrigatorio
def editar_modelo_passo(sid):
    """Corrige o caminho ("onde") e a orientação de um passo no modelo do sistema: vale para os próximos
    controles e, se pedido, para os passos ainda não feitos dos controles existentes do mesmo sistema."""
    s = carregar_passo(sid)
    voltar = redirect(url_for("processo", pid=s["processo_id"]) + f"#passo-{sid}")
    sistema = sistema_de(carregar_processo(s["processo_id"]))
    modulo = s["modulo"] or "Geral"
    onde = " ".join(request.form.get("onde", "").split())
    if not onde:  # campo vazio: um passo "A definir" continua a definir; os outros ficam sem caminho
        onde = s["onde"] if (s["onde"] or "").startswith("A definir") else "—"
    obs = request.form.get("observacao", "").strip()
    if len(onde) > 300 or len(obs) > TAMANHO_MAX_OBS:
        flash(f"Texto longo demais (caminho até 300 caracteres; orientação até {TAMANHO_MAX_OBS}).", "erro")
        return voltar
    padrao = padrao_passo(sistema, modulo, s["item"])
    if padrao is None:
        flash("Este passo não faz parte do modelo atual do " + sistema + ": não dá para editar o modelo dele.", "erro")
        return voltar
    if onde == (s["onde"] or "—") and obs == (s["observacao"] or ""):
        return voltar
    if (onde, obs) == ((padrao[0] or "—"), (padrao[1] or "")):
        db().execute("DELETE FROM modelo_passos WHERE sistema=? AND modulo=? AND item=?", (sistema, modulo, s["item"]))
    else:
        db().execute("INSERT OR REPLACE INTO modelo_passos (sistema, modulo, item, onde, observacao, atualizado_por,"
                     " atualizado_em) VALUES (?,?,?,?,?,?,?)",
                     (sistema, modulo, s["item"], onde, obs, session["uid"], agora()))
    detalhe = f"Onde: {onde}" + (f" (antes: {s['onde']})" if (s["onde"] or "—") != onde else "")
    if obs != (s["observacao"] or ""):
        detalhe += f"\nOrientação: {obs or '(vazia)'}"
    alvos = [s["id"]]
    if request.form.get("aplicar") == "1":
        alvos += [r["id"] for r in db().execute("""
            SELECT s.id FROM passos s JOIN processos p ON p.id = s.processo_id
            WHERE COALESCE(p.sistema, ?) = ? AND COALESCE(s.modulo, 'Geral') = ? AND s.item = ?
              AND s.feito = 0 AND s.id <> ?""", (SISTEMA_PADRAO, sistema, modulo, s["item"], sid))]
    for alvo in alvos:
        outro = carregar_passo(alvo)
        db().execute("UPDATE passos SET onde=?, observacao=? WHERE id=?", (onde, obs or None, alvo))
        registrar(outro["processo_id"], "Atualizou o caminho/orientação do passo", titulo_passo(outro), alvo,
                  detalhe if alvo == sid else detalhe + f"\n(Atualizado pelo modelo do {sistema}.)")
    db().commit()
    outros = len(alvos) - 1
    flash(f"Passo atualizado no modelo do {sistema}: vale para os próximos controles"
          + (f" e foi aplicado em mais {outros} controle(s) em andamento." if outros else "."), "ok")
    return voltar


def carregar_processo(pid):
    p = db().execute("""
        SELECT p.*, m.nome AS municipio, u.nome AS criado_por_nome
        FROM processos p JOIN municipios m ON m.id = p.municipio_id
        LEFT JOIN usuarios u ON u.id = p.criado_por WHERE p.id=?""", (pid,)).fetchone()
    if not p:
        abort(404)
    return p


@app.route("/processos/<int:pid>")
@login_obrigatorio
def processo(pid):
    p = carregar_processo(pid)
    passos = db().execute("""
        SELECT s.*, u.nome AS feito_por_nome FROM passos s
        LEFT JOIN usuarios u ON u.id = s.feito_por
        WHERE s.processo_id=? ORDER BY s.ordem""", (pid,)).fetchall()
    anexos = {}
    for a in db().execute("""
        SELECT a.*, u.nome AS enviado_por_nome FROM anexos a
        JOIN passos s ON s.id = a.passo_id
        LEFT JOIN usuarios u ON u.id = a.enviado_por
        WHERE s.processo_id=? ORDER BY a.enviado_em""", (pid,)):
        anexos.setdefault(a["passo_id"], []).append(a)
    anotacoes = {}
    for n in db().execute("""
        SELECT n.*, u.nome AS autor FROM anotacoes n
        JOIN passos s ON s.id = n.passo_id
        LEFT JOIN usuarios u ON u.id = n.usuario_id
        WHERE s.processo_id=? ORDER BY n.em, n.id""", (pid,)):
        anotacoes.setdefault(n["passo_id"], []).append(n)
    pendentes_fechar = {s["id"]: pendencias_fechamento(s) for s in passos
                        if s["item"] in ITENS_FECHAR and not s["feito"]}
    # Controles antigos não têm módulo: os passos deles ficam na aba Geral.
    passos = [dict(s, modulo=s["modulo"] or "Geral") for s in passos]
    manuais = {(m["modulo"], m["item"]): m
               for m in db().execute("SELECT * FROM manuais WHERE sistema=?", (sistema_de(p),))}
    for s in passos:
        s["anulado"] = bool(p["sem_agua"]) and s["modulo"] == MODULO_AGUA
        s["manual"] = manuais.get((s["modulo"], s["item"]))
        s["a_definir"] = (s["onde"] or "").startswith("A definir")
    contam = [s for s in passos if not s["anulado"]]
    total = len(contam)
    feitos = sum(s["feito"] for s in contam)

    # Abas (módulos) na ordem do modelo; dentro de cada aba, seções por fase.
    ordem_fases = [f for f, _ in FASES]
    ordem_fases += [f for f in dict.fromkeys(s["fase"] for s in passos) if f not in ordem_fases]
    nomes_abas = MODULOS + [m for m in dict.fromkeys(s["modulo"] for s in passos) if m not in MODULOS]
    abas = []
    for nome in nomes_abas:
        da_aba = [s for s in passos if s["modulo"] == nome]
        if not da_aba:
            continue
        secoes = [(f, [s for s in da_aba if s["fase"] == f]) for f in ordem_fases]
        abas.append({
            "nome": nome,
            "total": len(da_aba),
            "feitos": sum(s["feito"] for s in da_aba),
            "secoes": [(f, lista) for f, lista in secoes if lista],
            "e_agua": nome == MODULO_AGUA,
            "anulada": bool(p["sem_agua"]) and nome == MODULO_AGUA,
        })
    return render_template("processo.html", p=p, abas=abas, anexos=anexos, anotacoes=anotacoes,
                           modulo_agua=MODULO_AGUA, sistemas=SISTEMAS, sistema=sistema_de(p),
                           iniciado=controle_iniciado(pid), editar_passos=EDITAR_PASSOS,
                           total=total, feitos=feitos, tamanho_max=TAMANHO_MAX_MB,
                           descricoes=dict(FASES), itens_fechar=ITENS_FECHAR,
                           pendentes_fechar=pendentes_fechar)


CAMPOS_TEXTO_CONTROLE = [
    ("cliente", "Cliente / contato"),
    ("excecoes", "Exceções do exercício"),
    ("erros", "Erros encontrados"),
    ("saldo_justificativa", "Justificativa da diferença no saldo da Dívida Ativa"),
]
CAMPOS_SALDO = [
    ("saldo_anterior", "Saldo anterior da Dívida Ativa (consolidação até 31/12 do ano anterior)"),
    ("saldo_inicial", "Saldo inicial da Dívida Ativa (relatório de saldo inicial)"),
]


@app.route("/processos/<int:pid>/dados", methods=["POST"])
@login_obrigatorio
def salvar_dados_controle(pid):
    p = carregar_processo(pid)
    voltar = redirect(url_for("processo", pid=pid) + "#dados-controle")
    novos = {}
    for campo, rotulo in CAMPOS_TEXTO_CONTROLE:
        texto = request.form.get(campo, "").strip()
        if len(texto) > TAMANHO_MAX_OBS:
            flash(f"{rotulo}: no máximo {TAMANHO_MAX_OBS} caracteres.", "erro")
            return voltar
        novos[campo] = texto or None
    for campo, rotulo in CAMPOS_SALDO:
        try:
            novos[campo] = ler_moeda(request.form.get(campo))
        except ValueError:
            flash(f"{rotulo}: valor inválido. Use o formato 965.436,18.", "erro")
            return voltar

    mudancas = [(c, r) for c, r in CAMPOS_TEXTO_CONTROLE + CAMPOS_SALDO if novos[c] != p[c]]
    if not mudancas:
        return voltar
    db().execute(f"UPDATE processos SET {', '.join(c + '=?' for c, _ in mudancas)} WHERE id=?",
                 [novos[c] for c, _ in mudancas] + [pid])
    for campo, rotulo in mudancas:
        valor = novos[campo]
        if campo in dict(CAMPOS_SALDO):
            texto = f"R$ {moeda(valor)}" if valor is not None else "(apagado)"
            if p[campo] is not None:
                texto += f" (antes: R$ {moeda(p[campo])})"
        else:
            texto = valor if valor is not None else f"(texto apagado: {p[campo]})"
        registrar(pid, "Editou dados do controle", rotulo, observacao=texto)
    novo_p = dict(p, **novos)
    dif = diferenca_saldo(novo_p)
    if any(c in dict(CAMPOS_SALDO) for c, _ in mudancas) and dif is not None:
        registrar(pid, "Conferência do saldo da Dívida Ativa",
                  "Saldo confere" if abs(dif) < 0.01 else f"Diferença de R$ {moeda(dif)}")
    db().commit()
    if saldo_pendente(novo_p):
        flash(f"O saldo da Dívida Ativa tem diferença de R$ {moeda(dif)}. Informe a justificativa.", "erro")
    else:
        flash("Dados do controle salvos.", "ok")
    return voltar


@app.route("/municipios/<int:mid>/renomear", methods=["POST"])
@admin_obrigatorio
def renomear_municipio(mid):
    m = db().execute("SELECT * FROM municipios WHERE id=?", (mid,)).fetchone()
    if not m:
        abort(404)
    pid = request.form.get("pid", type=int)
    voltar = redirect(url_for("processo", pid=pid) if pid else url_for("inicio"))
    novo = " ".join(request.form.get("nome", "").split())
    if not novo:
        flash("Informe o novo nome do município.", "erro")
        return voltar
    if len(novo) > 100:
        flash("O nome do município pode ter no máximo 100 caracteres.", "erro")
        return voltar
    if novo == m["nome"]:
        return voltar
    outro = db().execute("SELECT nome FROM municipios WHERE nome=? COLLATE NOCASE AND id<>?", (novo, mid)).fetchone()
    if outro:
        flash(f"Já existe o município \"{outro['nome']}\". Escolha outro nome (juntar dois municípios não é "
              "possível por aqui).", "erro")
        return voltar
    db().execute("UPDATE municipios SET nome=? WHERE id=?", (novo, mid))
    controles = db().execute("SELECT id FROM processos WHERE municipio_id=?", (mid,)).fetchall()
    for c in controles:
        registrar(c["id"], "Renomeou o município", f"De \"{m['nome']}\" para \"{novo}\"",
                  observacao=f"Vale para os {len(controles)} controle(s) do município." if len(controles) > 1 else None)
    db().commit()
    flash(f"Município renomeado para \"{novo}\" em {len(controles)} controle(s).", "ok")
    return voltar


def url_valida(url):
    from urllib.parse import urlparse
    try:
        u = urlparse(url)
    except ValueError:
        return False
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in url)


@app.route("/passos/<int:sid>/manual", methods=["POST"])
@admin_obrigatorio
def definir_manual(sid):
    s = carregar_passo(sid)
    voltar = redirect(url_for("processo", pid=s["processo_id"]) + f"#passo-{sid}")
    modulo = s["modulo"] or "Geral"
    sistema = sistema_de(carregar_processo(s["processo_id"]))
    url = request.form.get("url", "").strip()
    titulo = " ".join(request.form.get("titulo", "").split())[:100] or None
    atual = db().execute("SELECT * FROM manuais WHERE sistema=? AND modulo=? AND item=?",
                         (sistema, modulo, s["item"])).fetchone()
    if not url:
        if atual:
            db().execute("DELETE FROM manuais WHERE sistema=? AND modulo=? AND item=?", (sistema, modulo, s["item"]))
            registrar(s["processo_id"], "Removeu o link do manual", titulo_passo(s), sid,
                      f"Link removido: {atual['url']}")
            db().commit()
            flash(f"Link do manual removido (vale para todos os controles do {sistema}).", "ok")
        return voltar
    if len(url) > 1000 or not url_valida(url):
        flash("Link inválido. Use um endereço que comece com http:// ou https://.", "erro")
        return voltar
    if atual and atual["url"] == url and (atual["titulo"] or None) == titulo:
        return voltar
    db().execute("INSERT OR REPLACE INTO manuais (sistema, modulo, item, url, titulo, atualizado_por, atualizado_em)"
                 " VALUES (?,?,?,?,?,?,?)", (sistema, modulo, s["item"], url, titulo, session["uid"], agora()))
    registrar(s["processo_id"], "Definiu o link do manual", titulo_passo(s), sid,
              f"{titulo + ': ' if titulo else ''}{url}" + (f" (antes: {atual['url']})" if atual else ""))
    db().commit()
    flash(f"Link do manual salvo. Ele aparece neste passo em todos os controles do {sistema}.", "ok")
    return voltar


@app.route("/processos/<int:pid>/sem-agua", methods=["POST"])
@login_obrigatorio
def marcar_sem_agua(pid):
    p = carregar_processo(pid)
    novo = 1 if request.form.get("sem_agua") == "1" else 0
    if novo != p["sem_agua"]:
        db().execute("UPDATE processos SET sem_agua=? WHERE id=?", (novo, pid))
        if novo:
            marcados = db().execute(
                "SELECT COUNT(*) FROM passos WHERE processo_id=? AND modulo=? AND feito=1",
                (pid, MODULO_AGUA)).fetchone()[0]
            registrar(pid, f"Marcou: município não possui {MODULO_AGUA}",
                      f"Aba {MODULO_AGUA} anulada: não conta para o progresso nem para o fechamento.",
                      observacao=(f"{marcados} passo(s) da aba já estavam concluídos e foram mantidos, "
                                  "mas deixam de contar." if marcados else None))
        else:
            registrar(pid, f"Desmarcou: município não possui {MODULO_AGUA}",
                      f"Aba {MODULO_AGUA} volta a contar para o progresso e para o fechamento.")
        db().commit()
    return redirect(url_for("processo", pid=pid) + "#aba-agua")


def carregar_passo(sid):
    s = db().execute("SELECT * FROM passos WHERE id=?", (sid,)).fetchone()
    if not s:
        abort(404)
    return s


def pendencias_fechamento(s):
    """Passos ainda pendentes antes de fechar o exercício.

    - Passos anteriores a este no mesmo controle.
    - No passo "Fechar o exercício anterior" (módulo Abertura): também o Fechamento
      (inscrição em Dívida Ativa e livro) do controle do mesmo município no ano anterior.
    """
    lista = [titulo_passo(p) for p in db().execute(
        f"SELECT ordem, item, modulo FROM passos s WHERE processo_id=? AND ordem<? AND feito=0 AND {PASSO_CONTA}"
        " ORDER BY ordem", (s["processo_id"], s["ordem"]))]
    if s["item"] == PASSO_FECHAR_EXERCICIO:
        ant = db().execute("""
            SELECT ant.id, ant.exercicio FROM processos atual
            JOIN processos ant ON ant.municipio_id = atual.municipio_id AND ant.exercicio = atual.exercicio - 1
            WHERE atual.id=?""", (s["processo_id"],)).fetchone()
        if ant:
            lista += [f"Controle {ant['exercicio']} – {titulo_passo(p)}" for p in db().execute(
                f"SELECT ordem, item, modulo FROM passos s WHERE processo_id=? AND fase='Fechamento' AND feito=0"
                f" AND {PASSO_CONTA} ORDER BY ordem",
                (ant["id"],))]
    return lista


@app.route("/passos/<int:sid>/marcar", methods=["POST"])
@login_obrigatorio
def marcar_passo(sid):
    s = carregar_passo(sid)
    voltar = redirect(url_for("processo", pid=s["processo_id"]) + f"#passo-{sid}")
    titulo = titulo_passo(s)
    if passo_anulado(s):
        flash(f"Este controle está marcado como \"município não possui {MODULO_AGUA}\". "
              "Os passos dessa aba não se aplicam.", "erro")
        return voltar

    if s["feito"]:
        # Desmarcar exige um motivo, que fica no histórico.
        motivo = request.form.get("motivo", "").strip()
        if not motivo:
            flash("Para desmarcar um passo, informe o motivo.", "erro")
            return voltar
        if len(motivo) > TAMANHO_MAX_OBS:
            flash(f"O motivo pode ter no máximo {TAMANHO_MAX_OBS} caracteres.", "erro")
            return voltar
        db().execute("UPDATE passos SET feito=0, feito_por=NULL, feito_em=NULL WHERE id=?", (sid,))
        registrar(s["processo_id"], "Desmarcou o passo", titulo, sid, f"Motivo: {motivo}")
        db().commit()
        return voltar

    notas = []
    if s["item"] in ITENS_FECHAR:
        if not request.form.get("confirmo"):
            flash("Para marcar o fechamento, confirme que o exercício foi fechado (é irreversível).", "erro")
            return voltar
        pendentes = pendencias_fechamento(s)
        if pendentes:
            if not request.form.get("confirmo_pendentes"):
                flash(f"Ainda há {len(pendentes)} passo(s) pendente(s) antes do fechamento. "
                      "Confirme o fechamento ciente das pendências.", "erro")
                return voltar
            notas.append("Fechamento marcado com passos pendentes: " + "; ".join(pendentes))

    if s["gera_relatorio"]:
        tem_anexo = db().execute("SELECT 1 FROM anexos WHERE passo_id=?", (sid,)).fetchone()
        if not tem_anexo:
            justificativa = request.form.get("justificativa", "").strip()
            if not justificativa:
                flash("Este passo gera relatório e não tem anexo. Anexe o relatório ou "
                      "informe a justificativa para concluir sem ele.", "erro")
                return voltar
            if len(justificativa) > TAMANHO_MAX_OBS:
                flash(f"A justificativa pode ter no máximo {TAMANHO_MAX_OBS} caracteres.", "erro")
                return voltar
            notas.append(f"Concluído sem anexo. Justificativa: {justificativa}")

    db().execute("UPDATE passos SET feito=1, feito_por=?, feito_em=? WHERE id=?", (session["uid"], agora(), sid))
    registrar(s["processo_id"], "Concluiu o passo", titulo, sid, "\n".join(notas) or None)
    db().commit()
    return voltar


@app.route("/passos/<int:sid>/anotacao", methods=["POST"])
@login_obrigatorio
def anotar_passo(sid):
    """Acrescenta uma anotação nova ao passo (as anteriores ficam guardadas, com autor e data)."""
    s = carregar_passo(sid)
    voltar = redirect(url_for("processo", pid=s["processo_id"]) + f"#passo-{sid}")
    texto = request.form.get("anotacao", "").strip()
    if not texto:
        flash("Escreva o texto da anotação antes de salvar.", "erro")
        return voltar
    if len(texto) > TAMANHO_MAX_OBS:
        flash(f"A anotação pode ter no máximo {TAMANHO_MAX_OBS} caracteres.", "erro")
        return voltar
    db().execute("INSERT INTO anotacoes (passo_id, usuario_id, texto, em) VALUES (?,?,?,?)",
                 (sid, session["uid"], texto, agora()))
    registrar(s["processo_id"], "Adicionou anotação", titulo_passo(s), sid, texto)
    db().commit()
    return voltar


@app.route("/anotacoes/<int:nid>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_anotacao(nid):
    n = db().execute("""SELECT n.*, s.processo_id, s.ordem, s.item, s.modulo FROM anotacoes n
                        JOIN passos s ON s.id = n.passo_id WHERE n.id=?""", (nid,)).fetchone()
    if not n:
        abort(404)
    voltar = redirect(url_for("processo", pid=n["processo_id"]) + f"#passo-{n['passo_id']}")
    u = db().execute("SELECT admin FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
    if n["usuario_id"] != session["uid"] and not u["admin"]:
        flash("Só quem escreveu a anotação ou um administrador pode excluí-la.", "erro")
        return voltar
    db().execute("DELETE FROM anotacoes WHERE id=?", (nid,))
    registrar(n["processo_id"], "Excluiu anotação", titulo_passo(n), n["passo_id"],
              f"(texto excluído, de {databr(n['em'])}: {n['texto']})")
    db().commit()
    return voltar


@app.route("/passos/<int:sid>/anexar", methods=["POST"])
@login_obrigatorio
def anexar(sid):
    s = carregar_passo(sid)
    destino = url_for("processo", pid=s["processo_id"]) + f"#passo-{sid}"
    # Envio pela janela com barra de progresso (X-Envio: 1): responde com o endereço de volta
    # em vez de redirecionar, para os avisos (flash) aparecerem na página recarregada.
    voltar = jsonify(url=destino) if request.headers.get("X-Envio") == "1" else redirect(destino)
    if passo_anulado(s):
        flash(f"Este controle está marcado como \"município não possui {MODULO_AGUA}\". "
              "Não é possível anexar nessa aba.", "erro")
        return voltar
    arquivos = [f for f in request.files.getlist("arquivos") if f and f.filename]
    observacao = request.form.get("observacao", "").strip()
    if not arquivos:
        flash("Escolha pelo menos um arquivo.", "erro")
        return voltar
    if not observacao:
        flash("Escreva uma observação sobre o anexo. Ela é obrigatória.", "erro")
        return voltar
    if len(observacao) > TAMANHO_MAX_OBS:
        flash(f"A observação pode ter no máximo {TAMANHO_MAX_OBS} caracteres.", "erro")
        return voltar
    # Confere todos antes de gravar qualquer um: ou entram todos, ou nenhum.
    recusados = []
    for f in arquivos:
        original = os.path.basename(f.filename.replace("\\", "/"))
        motivo = motivo_anexo_recusado(f, original)
        if motivo:
            recusados.append(f"{original} ({motivo})")
    if recusados:
        flash("Nenhum arquivo foi anexado. Recusado(s) por segurança: " + "; ".join(recusados) +
              ". Programas, scripts, atalhos e páginas web não são aceitos. Se precisar enviar, "
              "compacte em .zip.", "erro")
        return voltar
    pasta = os.path.join(ANEXOS_DIR, str(s["processo_id"]))
    os.makedirs(pasta, exist_ok=True)
    for f in arquivos:
        original = os.path.basename(f.filename.replace("\\", "/"))
        ext = os.path.splitext(secure_filename(original) or "")[1][:10]
        nome_disco = f"{uuid.uuid4().hex}{ext}"
        caminho = os.path.join(pasta, nome_disco)
        f.save(caminho)
        db().execute(
            "INSERT INTO anexos (passo_id, nome_original, arquivo, tamanho, enviado_por, enviado_em, observacao)"
            " VALUES (?,?,?,?,?,?,?)",
            (sid, original, f"{s['processo_id']}/{nome_disco}", os.path.getsize(caminho), session["uid"], agora(),
             observacao))
        registrar(s["processo_id"], "Anexou arquivo", f"{titulo_passo(s)}: {original}", sid, observacao)
    db().commit()
    return voltar


# Tipos de anexo recusados: programas, scripts, atalhos e páginas que rodariam código no navegador.
# Usa lista de bloqueio (e não de permissão) porque os arquivos do SIA 7 para gráfica/bancos têm
# extensões variadas (.txt, .rem, .ret, .dat, sem extensão...).
EXTENSOES_BLOQUEADAS = {
    "exe", "com", "scr", "pif", "cpl", "msi", "msp", "mst", "dll", "sys", "drv", "ocx",
    "bat", "cmd", "ps1", "psm1", "psd1", "ps1xml", "vbs", "vbe", "js", "jse", "wsf", "wsh", "wsc",
    "hta", "html", "htm", "xhtml", "shtml", "mht", "mhtml", "svg", "xht",
    "lnk", "url", "scf", "inf", "reg", "jar", "appx", "msix", "application", "gadget",
    "iso", "img", "vhd", "vhdx", "chm", "py", "pyw", "sh",
}
# Assinaturas de programas executáveis (detecta .exe renomeado para .pdf, por exemplo).
ASSINATURAS_EXECUTAVEL = (b"MZ", b"\x7fELF", b"\xca\xfe\xba\xbe")
# Tipos que podem ser abertos dentro do navegador ("abrir"); o resto sempre é baixado.
ABRIR_NO_NAVEGADOR = {
    "pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "webp": "image/webp", "txt": "text/plain; charset=utf-8",
}


def extensao(nome):
    return os.path.splitext(nome)[1].lower().lstrip(".")


def motivo_anexo_recusado(f, original):
    """Devolve o motivo se o arquivo não pode ser anexado, senão None."""
    partes = [p.lower() for p in original.split(".")[1:]]
    if partes and partes[-1] in EXTENSOES_BLOQUEADAS:
        return f"arquivos .{partes[-1]} não são aceitos"
    inicio = f.stream.read(4)
    f.stream.seek(0)
    if inicio.startswith(ASSINATURAS_EXECUTAVEL):
        return "o arquivo é um programa executável"
    return None


def nome_seguro(texto, limite=80):
    """Nome de pasta/arquivo aceito pelo Windows (sem < > : " / \\ | ? * e sem espaço/ponto no fim)."""
    texto = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", texto).strip().rstrip(".")
    return (texto[:limite].strip() or "sem nome")


@app.route("/backup", methods=["GET", "POST"])
@admin_obrigatorio
def tela_backup():
    if request.method == "POST":
        try:
            caminho = backup.fazer()
            flash(f"Backup gerado: {os.path.basename(caminho)}", "ok")
        except Exception as e:
            flash(f"Não foi possível gerar o backup: {e}", "erro")
        return redirect(url_for("tela_backup"))
    return render_template("backup.html", backups=backup.listar(), destino=os.path.abspath(BACKUP_DIR),
                           dias=BACKUP_DIAS, ultimo_erro=backup.ultimo_erro, tem_hoje=backup.tem_backup_hoje())


@app.route("/backup/<nome>")
@admin_obrigatorio
def baixar_backup(nome):
    caminho = backup.caminho(nome)
    if not caminho:
        abort(404)
    return send_file(caminho, mimetype="application/zip", as_attachment=True, download_name=nome)


@app.route("/processos/<int:pid>/anexos.zip")
@login_obrigatorio
def baixar_anexos_zip(pid):
    p = carregar_processo(pid)
    anexos = db().execute("""
        SELECT a.*, s.ordem, s.item, s.fase, COALESCE(s.modulo, 'Geral') AS modulo, u.nome AS enviado_por_nome
        FROM anexos a JOIN passos s ON s.id = a.passo_id
        LEFT JOIN usuarios u ON u.id = a.enviado_por
        WHERE s.processo_id=? ORDER BY s.ordem, a.enviado_em, a.id""", (pid,)).fetchall()
    if not anexos:
        flash("Este controle ainda não tem anexos.", "erro")
        return redirect(url_for("processo", pid=pid))

    # Estrutura: "<n> - <Aba>/<ordem> - <passo>/<arquivo>", com índice na raiz.
    ordem_abas = {m: i for i, m in enumerate(MODULOS, start=1)}
    usados = set()
    indice = [f"Anexos – {p['municipio']} – exercício {p['exercicio']}",
              f"Gerado em {databr(agora())}", ""]
    faltando = 0
    tmp = tempfile.TemporaryFile()
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for a in anexos:
            aba = f"{ordem_abas.get(a['modulo'], 9)} - {nome_seguro(a['modulo'])}"
            passo = f"{a['ordem']:02d} - {nome_seguro(a['item'], 60)}"
            base, ext = os.path.splitext(nome_seguro(a["nome_original"], 100))
            caminho_zip, n = f"{aba}/{passo}/{base}{ext}", 2
            while caminho_zip.lower() in usados:  # mesmo nome no mesmo passo
                caminho_zip, n = f"{aba}/{passo}/{base} ({n}){ext}", n + 1
            usados.add(caminho_zip.lower())

            no_disco = os.path.join(ANEXOS_DIR, *a["arquivo"].split("/", 1))
            if os.path.exists(no_disco):
                zf.write(no_disco, caminho_zip)
                situacao = ""
            else:
                faltando += 1
                situacao = "   ARQUIVO NÃO ENCONTRADO NO SERVIDOR\n"
            indice.append(f"{caminho_zip}\n"
                          f"   Passo: {titulo_passo(a)} ({a['fase']})\n"
                          f"   Enviado por {a['enviado_por_nome'] or '—'} em {databr(a['enviado_em'])}"
                          f" · {tamanho(a['tamanho'])}\n"
                          f"   Observação do anexo: {a['observacao'] or '—'}\n{situacao}")
        zf.writestr("00 - Índice dos anexos.txt", "\n".join(indice).replace("\n", "\r\n").encode("utf-8-sig"))

    registrar(pid, "Baixou todos os anexos (.zip)",
              f"{len(anexos)} anexo(s)" + (f"; {faltando} não encontrado(s) no servidor" if faltando else ""))
    db().commit()
    tmp.seek(0)
    resposta = send_file(tmp, mimetype="application/zip", as_attachment=True,
                         download_name=nome_seguro(f"Anexos - {p['municipio']} {p['exercicio']}") + ".zip")
    resposta.call_on_close(tmp.close)
    return resposta


@app.route("/anexos/<int:aid>")
@login_obrigatorio
def baixar_anexo(aid):
    a = db().execute("SELECT * FROM anexos WHERE id=?", (aid,)).fetchone()
    if not a:
        abort(404)
    pasta, nome = a["arquivo"].split("/", 1)
    # Só PDF, imagem e texto abrem no navegador, com o tipo fixado pelo servidor. Qualquer outro
    # (ex.: um .html antigo) é sempre baixado, para não rodar código dentro do site.
    tipo = ABRIR_NO_NAVEGADOR.get(extensao(a["nome_original"]))
    abrir = request.args.get("abrir") == "1" and tipo is not None
    resposta = send_from_directory(os.path.join(ANEXOS_DIR, pasta), nome, as_attachment=not abrir,
                                   download_name=a["nome_original"],
                                   mimetype=tipo if abrir else "application/octet-stream")
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    return resposta


@app.route("/anexos/<int:aid>/excluir", methods=["POST"])
@login_obrigatorio
def excluir_anexo(aid):
    a = db().execute("""SELECT a.*, s.processo_id, s.ordem, s.item, s.modulo FROM anexos a
                        JOIN passos s ON s.id = a.passo_id WHERE a.id=?""", (aid,)).fetchone()
    if not a:
        abort(404)
    u = db().execute("SELECT admin FROM usuarios WHERE id=?", (session["uid"],)).fetchone()
    if a["enviado_por"] != session["uid"] and not u["admin"]:
        flash("Só quem enviou o arquivo ou um administrador pode excluí-lo.", "erro")
        return redirect(url_for("processo", pid=a["processo_id"]) + f"#passo-{a['passo_id']}")
    try:
        os.remove(os.path.join(ANEXOS_DIR, *a["arquivo"].split("/", 1)))
    except FileNotFoundError:
        pass
    db().execute("DELETE FROM anexos WHERE id=?", (aid,))
    registrar(a["processo_id"], "Excluiu anexo", f"{titulo_passo(a)}: {a['nome_original']}", a["passo_id"],
              a["observacao"])
    db().commit()
    return redirect(url_for("processo", pid=a["processo_id"]) + f"#passo-{a['passo_id']}")


@app.route("/processos/<int:pid>/historico")
@login_obrigatorio
def historico(pid):
    p = carregar_processo(pid)
    itens = db().execute("""
        SELECT h.*, u.nome AS usuario FROM historico h
        LEFT JOIN usuarios u ON u.id = h.usuario_id
        WHERE h.processo_id=? ORDER BY h.em DESC, h.id DESC""", (pid,)).fetchall()
    return render_template("historico.html", p=p, itens=itens)


@app.route("/processos/<int:pid>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir_processo(pid):
    p = carregar_processo(pid)
    if request.form.get("confirmacao", "").strip().lower() != p["municipio"].lower():
        flash("Para excluir, digite o nome do município exatamente como aparece.", "erro")
        return redirect(url_for("processo", pid=pid))
    pasta = os.path.join(ANEXOS_DIR, str(pid))
    if os.path.isdir(pasta):
        for nome in os.listdir(pasta):
            os.remove(os.path.join(pasta, nome))
        os.rmdir(pasta)
    db().execute("DELETE FROM processos WHERE id=?", (pid,))
    db().commit()
    flash(f"Controle de {p['municipio']} {p['exercicio']} excluído.", "ok")
    return redirect(url_for("inicio"))


@app.errorhandler(413)
def muito_grande(_e):
    return render_template("erro.html", msg=f"Arquivo maior que o limite de {TAMANHO_MAX_MB} MB."), 413


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
def erro(e):
    msgs = {403: "Você não tem permissão para isso.", 404: "Página não encontrada."}
    return render_template("erro.html", msg=msgs.get(e.code, e.description)), e.code


iniciar_banco()

if __name__ == "__main__":
    porta = int(os.environ.get("CONTROLE_PORTA", "8585"))
    try:
        try:
            from waitress import serve
        except ImportError:
            serve = None
        print(f"Controle do Exercício rodando em http://0.0.0.0:{porta}  (Ctrl+C para parar)")
        print(f"Backup automático diário em: {os.path.abspath(BACKUP_DIR)} (guarda {BACKUP_DIAS} dias)")
        backup.iniciar_agendador()
        if serve:
            serve(app, host="0.0.0.0", port=porta, threads=8)
        else:
            app.run(host="0.0.0.0", port=porta)
    except OSError as e:
        print(f"\nNão foi possível usar a porta {porta}: ela já está em uso por outro programa ({e}).")
        print("Troque o número em CONTROLE_PORTA no iniciar.bat e rode de novo.")
        input("Pressione Enter para sair...")
