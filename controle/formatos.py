"""Formatos brasileiros de data, moeda e tamanho de arquivo (também usados como filtros nas páginas)."""
from datetime import datetime

from . import app


@app.template_filter("databr")
def databr(valor):
    if not valor:
        return ""
    try:
        return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return valor


@app.template_filter("moeda")
def moeda(v):
    """1234567.8 -> "1.234.567,80" (formato brasileiro)."""
    if v is None:
        return ""
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_moeda(texto):
    """Lê valor digitado: "965.436,18", "965436,18", "R$ 1.212.309,23" ou "965436.18". Vazio -> None."""
    t = (texto or "").replace("R$", "").replace(" ", "").strip()
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    valor = float(t)
    if valor != valor or valor in (float("inf"), float("-inf")):  # NaN ou infinito
        raise ValueError(texto)
    return round(valor, 2)


def diferenca_saldo(p):
    """Saldo inicial - saldo anterior, ou None se faltar um dos dois."""
    if p["saldo_anterior"] is None or p["saldo_inicial"] is None:
        return None
    return round(p["saldo_inicial"] - p["saldo_anterior"], 2)


def saldo_pendente(p):
    """Há diferença no saldo da Dívida Ativa sem justificativa?"""
    dif = diferenca_saldo(p)
    return dif is not None and abs(dif) >= 0.01 and not (p["saldo_justificativa"] or "").strip()


app.jinja_env.globals.update(diferenca_saldo=diferenca_saldo, saldo_pendente=saldo_pendente)


@app.template_filter("tamanho")
def tamanho(n):
    for un in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {un}" if un == "B" else f"{n:.1f} {un}"
        n /= 1024
    return f"{n:.1f} TB"
