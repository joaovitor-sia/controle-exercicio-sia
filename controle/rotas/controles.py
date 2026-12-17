"""Tela inicial e controles: criar, abrir, dados do controle, sistema, município, Água e Esgoto,
histórico e exclusão."""
import os
from datetime import datetime

from flask import abort, current_app, flash, redirect, render_template, request, session, url_for

from .. import app
from ..banco import agora, carregar_processo, db, registrar
from ..checklists import FASES, MODULO_AGUA, MODULOS, SISTEMAS
from ..config import ANEXOS_DIR, TAMANHO_MAX_MB, TAMANHO_MAX_OBS
from ..formatos import diferenca_saldo, ler_moeda, moeda, saldo_pendente
from ..regras import ITENS_FECHAR, controle_iniciado, criar_passos, pendencias_fechamento, sistema_de
from ..seguranca import admin_obrigatorio, login_obrigatorio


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
                           iniciado=controle_iniciado(pid), editar_passos=current_app.config["EDITAR_PASSOS"],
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
