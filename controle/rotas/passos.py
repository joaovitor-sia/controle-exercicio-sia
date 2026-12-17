"""Passos do checklist: marcar e desmarcar, anotações, caminho/orientação no modelo e link do manual."""
from flask import abort, flash, redirect, request, session, url_for

from .. import app
from ..banco import agora, carregar_passo, carregar_processo, db, registrar, titulo_passo
from ..checklists import MODULO_AGUA, SISTEMA_PADRAO
from ..config import TAMANHO_MAX_OBS
from ..formatos import databr
from ..regras import ITENS_FECHAR, padrao_passo, passo_anulado, pendencias_fechamento, sistema_de
from ..seguranca import admin_obrigatorio, login_obrigatorio, url_valida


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
