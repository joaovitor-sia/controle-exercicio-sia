"""
Controle de Abertura e Fechamento do Exercício (SIA 7 e SIA 8)
App simples para a rede interna: municípios x exercícios, checklist dos passos,
anexos de relatórios e histórico de quem fez o quê e quando.

Organização do pacote:
    config.py       variáveis CONTROLE_*, pastas de dados e o backup automático
    banco.py        esquema, migrações, conexão e histórico
    regras.py       regras do checklist (criar passos, pendências do fechamento, Água e Esgoto)
    seguranca.py    login, CSRF e conferência de anexos e imagens enviados
    formatos.py     datas, moeda e tamanhos (filtros das páginas)
    checklists.py   passos do SIA 7 e do SIA 8
    backup.py       backup automático diário
    rotas/          páginas do site, por assunto
"""
import os
import secrets

from flask import Flask

from . import config

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.TAMANHO_MAX_MB * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["EDITAR_PASSOS"] = config.EDITAR_PASSOS

if not os.path.exists(config.CHAVE_PATH):
    with open(config.CHAVE_PATH, "w") as f:
        f.write(secrets.token_hex(32))
with open(config.CHAVE_PATH) as f:
    app.secret_key = f.read().strip()

# Os módulos abaixo registram no app as rotas, filtros e verificações (precisam do "app" já criado).
from . import banco, formatos, seguranca  # noqa: E402,F401
from .rotas import acesso, anexos, backups, controles, erros, passos, sugestoes, usuarios  # noqa: E402,F401

banco.iniciar_banco()
