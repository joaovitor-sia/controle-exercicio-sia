"""Cadastro de usuários (administradores)."""
from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from .. import app
from ..banco import agora, db
from ..seguranca import admin_obrigatorio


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
