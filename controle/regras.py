"""Regras do checklist: criar os passos de um controle, Água e Esgoto e pendências do fechamento."""
from .banco import db, titulo_passo
from .checklists import MODULO_AGUA, PASSO_FECHAR_EXERCICIO, PASSOS_POR_SISTEMA, SISTEMA_PADRAO

# Nome antigo do passo de fechamento (controles criados antes da divisão em três módulos).
PASSO_FECHAR_ANTIGO = "Fechar o exercício"
ITENS_FECHAR = (PASSO_FECHAR_EXERCICIO, PASSO_FECHAR_ANTIGO)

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


def sistema_de(p):
    return p["sistema"] or SISTEMA_PADRAO


def padrao_passo(sistema, modulo, item):
    """(onde, observação) do passo no modelo do código (checklists.py), ou None se não estiver no modelo."""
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
