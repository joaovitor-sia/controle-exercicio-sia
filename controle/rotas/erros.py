"""Páginas de erro."""
from flask import render_template

from .. import app
from ..config import TAMANHO_MAX_MB


@app.errorhandler(413)
def muito_grande(_e):
    return render_template("erro.html", msg=f"Arquivo maior que o limite de {TAMANHO_MAX_MB} MB."), 413


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
def erro(e):
    msgs = {403: "Você não tem permissão para isso.", 404: "Página não encontrada."}
    return render_template("erro.html", msg=msgs.get(e.code, e.description)), e.code
