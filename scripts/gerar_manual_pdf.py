"""Gera o PDF do manual do usuário a partir de docs/MANUAL_DO_USUARIO.md.

Uso (na pasta do projeto):
    .venv\\Scripts\\python.exe scripts\\gerar_manual_pdf.py

O Markdown vira um HTML estilizado (capa, sumário, tabelas e notas), e o Microsoft Edge,
sem abrir janela, imprime esse HTML em "docs/Manual do Usuario - Controle do Exercicio.pdf".
Não precisa instalar nada além do Edge, que já vem no Windows.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEM = os.path.join(RAIZ, "docs", "MANUAL_DO_USUARIO.md")
DESTINO = os.path.join(RAIZ, "docs", "Manual do Usuario - Controle do Exercicio.pdf")
ENDERECO = "http://192.168.1.128:8585"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; color: #1f2933; line-height: 1.5; margin: 0; }
.capa { height: 255mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always;
        border-left: 8px solid #1f5fae; padding-left: 14mm; }
.capa .marca { color: #1f5fae; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; font-size: 11pt; }
.capa h1 { font-size: 30pt; margin: 6mm 0 3mm; color: #12355f; line-height: 1.15; }
.capa .sub { font-size: 13pt; color: #52606d; }
.capa .rodape { margin-top: 30mm; font-size: 10pt; color: #7b8794; }
.sumario { page-break-after: always; }
.sumario h2 { border: 0; }
h2 { color: #12355f; font-size: 16pt; border-bottom: 2px solid #1f5fae; padding-bottom: 2mm; margin: 0 0 4mm;
     page-break-after: avoid; }
section { margin-bottom: 9mm; }
h2 + * { page-break-before: avoid; }
h3 { color: #1f5fae; font-size: 12pt; margin: 5mm 0 2mm; page-break-after: avoid; }
p { margin: 0 0 2.5mm; }
ul, ol { margin: 0 0 3mm; padding-left: 6mm; }
li { margin-bottom: 1mm; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 9.5pt; page-break-inside: avoid; }
th { background: #1f5fae; color: #fff; text-align: left; padding: 2mm 3mm; }
td { border-bottom: 1px solid #d9e2ec; padding: 2mm 3mm; vertical-align: top; }
tr:nth-child(even) td { background: #f5f8fc; }
code { font-family: Consolas, monospace; background: #eef2f7; padding: 0 1.2mm; border-radius: 2px; font-size: 9.5pt; }
.nota { background: #fff8e6; border-left: 4px solid #e0a100; padding: 2.5mm 4mm; margin: 3mm 0 4mm;
        border-radius: 0 3px 3px 0; page-break-inside: avoid; }
.faq { margin-bottom: 4mm; page-break-inside: avoid; }
.faq .pergunta { color: #12355f; margin-bottom: 1mm; }
"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)  # links para outros guias: no PDF fica só o texto
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    return t


def markdown_para_html(texto):
    """Conversor simples, suficiente para o manual: títulos, listas (aninhadas), tabelas, notas (>) e parágrafos.
    Devolve (título do documento, corpo HTML)."""
    linhas = texto.splitlines()
    out, titulo, secao_aberta = [], "", False

    def lista(i, base):
        m = re.match(r"(\s*)(\d+\.|-)\s", linhas[i])
        tag = "ol" if m.group(2)[0].isdigit() else "ul"
        inicio = int(m.group(2)[:-1]) if tag == "ol" else 1
        partes = [f'<{tag} start="{inicio}">' if inicio != 1 else f"<{tag}>"]
        while i < len(linhas):
            m = re.match(r"(\s*)(\d+\.|-)\s+(.*)", linhas[i])
            if not m:
                break
            ind = len(m.group(1))
            if ind < base:
                break
            if ind > base:
                sub, i = lista(i, ind)
                partes[-1] = partes[-1].replace("</li>", sub + "</li>")
                continue
            if (tag == "ol") != m.group(2)[0].isdigit():
                break
            partes.append(f"<li>{inline(m.group(3))}</li>")
            i += 1
        partes.append(f"</{tag}>")
        return "".join(partes), i

    i = 0
    while i < len(linhas):
        ln = linhas[i]
        s = ln.strip()
        if not s or s == "---":
            i += 1
        elif s.startswith("# "):
            titulo = s[2:]
            i += 1
        elif s.startswith("## "):
            if secao_aberta:
                out.append("</section>")
            out.append(f"<section><h2>{inline(s[3:])}</h2>")
            secao_aberta = True
            i += 1
        elif s.startswith("### "):
            out.append(f"<h3>{inline(s[4:])}</h3>")
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                rows.append([c.strip() for c in linhas[i].strip().strip("|").split("|")])
                i += 1
            h = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"
            h += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append(h + "</tbody></table>")
        elif s.startswith(">"):
            txt = []
            while i < len(linhas) and linhas[i].strip().startswith(">"):
                txt.append(linhas[i].strip()[1:].strip())
                i += 1
            out.append(f'<div class="nota">{inline(" ".join(txt))}</div>')
        elif re.match(r"(\d+\.|-)\s", s):
            h, i = lista(i, len(ln) - len(ln.lstrip()))
            out.append(h)
        else:
            par = []
            while i < len(linhas) and linhas[i].strip() and not re.match(r"\s*(#|\||>|-\s|\d+\.\s|---)", linhas[i]):
                par.append(linhas[i].strip())
                i += 1
            if len(par) >= 2 and par[0].startswith("**") and par[0].endswith("**"):  # pergunta frequente
                out.append(f'<div class="faq"><p class="pergunta">{inline(par[0])}</p>'
                           f'<p>{inline(" ".join(par[1:]))}</p></div>')
            else:
                out.append(f"<p>{inline(' '.join(par))}</p>")
    if secao_aberta:
        out.append("</section>")
    return titulo, "\n".join(out)


def montar_html(texto):
    titulo, corpo = markdown_para_html(texto)
    sumario = "".join(f"<li>{s}</li>" for s in re.findall(r"<h2>(.*?)</h2>", corpo))
    hoje = date.today()
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{html.escape(titulo)}</title>
<style>{CSS}</style></head><body>
<div class="capa"><div class="marca">Dívida Ativa · SIA 7 e SIA 8</div>
<h1>Manual do usuário<br>Controle do Exercício</h1>
<div class="sub">Como criar o controle de um município e preencher cada etapa,<br>da Pré-Abertura ao livro da Dívida Ativa.</div>
<div class="rodape">Acesso: {ENDERECO} &nbsp;·&nbsp; Versão de {MESES[hoje.month - 1]} de {hoje.year}</div></div>
<div class="sumario"><h2>Sumário</h2><ul style="list-style:none;padding-left:4mm">{sumario}</ul></div>
{corpo}
</body></html>"""


def achar_edge():
    for c in (os.path.join(os.environ.get("ProgramFiles(x86)", ""), r"Microsoft\Edge\Application\msedge.exe"),
              os.path.join(os.environ.get("ProgramFiles", ""), r"Microsoft\Edge\Application\msedge.exe")):
        if os.path.isfile(c):
            return c
    return shutil.which("msedge")


def main():
    with open(ORIGEM, encoding="utf-8") as f:
        doc = montar_html(f.read())
    edge = achar_edge()
    if not edge:
        sys.exit("Microsoft Edge não encontrado: ele é usado para imprimir o PDF.")
    with tempfile.TemporaryDirectory(prefix="manual-") as tmp:
        pagina = os.path.join(tmp, "manual.html")
        with open(pagina, "w", encoding="utf-8") as f:
            f.write(doc)
        subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={os.path.join(tmp, 'perfil')}", f"--print-to-pdf={DESTINO}",
                        "file:///" + pagina.replace("\\", "/")], check=True, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("PDF gerado:", DESTINO)


if __name__ == "__main__":
    main()
