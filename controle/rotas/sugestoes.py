"""Sugestões de melhoria da equipe, com imagens."""
import os
import shutil
import uuid

from flask import abort, flash, redirect, render_template, request, send_from_directory, session, url_for

from .. import app
from ..banco import agora, db
from ..config import SUGESTOES_DIR
from ..seguranca import TIPOS_IMAGEM, admin_obrigatorio, login_obrigatorio, validar_imagem

SITUACOES_SUGESTAO = ["Nova", "Em análise", "Planejada", "Feita", "Recusada"]
MAX_IMAGENS_SUGESTAO = 5
MAX_MB_IMAGEM = 10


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
