"""Anexos dos passos: enviar, abrir/baixar, excluir e baixar todos em .zip."""
import os
import re
import tempfile
import uuid
import zipfile

from flask import abort, flash, jsonify, redirect, request, send_file, send_from_directory, session, url_for
from werkzeug.utils import secure_filename

from .. import app
from ..banco import agora, carregar_passo, carregar_processo, db, registrar, titulo_passo
from ..checklists import MODULO_AGUA, MODULOS
from ..config import ANEXOS_DIR, TAMANHO_MAX_OBS
from ..formatos import databr, tamanho
from ..regras import passo_anulado
from ..seguranca import ABRIR_NO_NAVEGADOR, extensao, login_obrigatorio, motivo_anexo_recusado


def nome_seguro(texto, limite=80):
    """Nome de pasta/arquivo aceito pelo Windows (sem < > : " / \\ | ? * e sem espaço/ponto no fim)."""
    texto = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", texto).strip().rstrip(".")
    return (texto[:limite].strip() or "sem nome")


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
