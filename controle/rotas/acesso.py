"""Ícone, primeiro acesso, login, sair e troca da própria senha."""
import secrets

from flask import flash, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import app
from ..banco import agora, db
from ..seguranca import login_obrigatorio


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
