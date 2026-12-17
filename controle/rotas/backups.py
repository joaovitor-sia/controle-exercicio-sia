"""Tela de backup (administradores): gerar agora, listar e baixar."""
import os

from flask import abort, flash, redirect, render_template, request, send_file, url_for

from .. import app
from ..config import BACKUP_DIAS, BACKUP_DIR, backup
from ..seguranca import admin_obrigatorio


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
