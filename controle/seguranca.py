"""Segurança: CSRF, primeiro acesso, login obrigatório e conferência dos arquivos enviados."""
import os
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import abort, redirect, request, session, url_for

from . import app
from .banco import db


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


# ---------------------------------------------------------------- anexos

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


# ---------------------------------------------------------------- imagens das sugestões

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


# ---------------------------------------------------------------- links

def url_valida(url):
    try:
        u = urlparse(url)
    except ValueError:
        return False
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in url)
