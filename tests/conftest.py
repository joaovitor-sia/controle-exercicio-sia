"""Configuração dos testes.

Os testes NUNCA usam a pasta dados/ real: cada execução cria uma pasta temporária vazia
(banco novo, sem anexos) e a apaga no fim. Por isso rodam igual no servidor e no GitHub Actions.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
import uuid

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TMP = tempfile.mkdtemp(prefix="controle-testes-")
DADOS = os.path.join(_TMP, "dados")
BACKUPS = os.path.join(_TMP, "backups")

# As variáveis precisam estar definidas ANTES de importar o app (ele lê a configuração ao carregar).
os.environ["CONTROLE_DADOS"] = DADOS
os.environ["CONTROLE_BACKUP"] = BACKUPS
os.environ["CONTROLE_BACKUP_DIAS"] = "3"
os.environ.pop("CONTROLE_EDITAR_PASSOS", None)
sys.path.insert(0, RAIZ)

import app as m  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

m.app.config["TESTING"] = True


def _criar_usuarios():
    con = sqlite3.connect(m.DB_PATH)
    ids = {}
    for login, nome, admin in [("admin_teste", "Admin Teste", 1), ("ana", "Ana", 0), ("bruno", "Bruno", 0)]:
        cur = con.execute("INSERT INTO usuarios (login, nome, senha_hash, admin, criado_em) VALUES (?,?,?,?,?)",
                          (login, nome, generate_password_hash("senha-teste-123"), admin, m.agora()))
        ids[login] = cur.lastrowid
    con.commit()
    con.close()
    return ids


USUARIOS = _criar_usuarios()


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TMP, ignore_errors=True)


# ---------------------------------------------------------------- fixtures

@pytest.fixture(scope="session")
def app_mod():
    """O módulo do app (acesso a funções como pendencias_fechamento, backup, etc.)."""
    return m


@pytest.fixture
def db():
    """Conexão direta ao banco de teste, para conferir o que o app gravou."""
    con = sqlite3.connect(m.DB_PATH, isolation_level=None)
    con.row_factory = sqlite3.Row
    yield con
    con.close()


def cliente(uid):
    c = m.app.test_client()
    with c.session_transaction() as s:
        s["uid"] = uid
        s["csrf"] = "t"
    return c


@pytest.fixture
def admin_id():
    return USUARIOS["admin_teste"]


@pytest.fixture
def ca():
    """Cliente logado como administrador."""
    return cliente(USUARIOS["admin_teste"])


@pytest.fixture
def cu():
    """Cliente logado como usuário comum (Ana)."""
    return cliente(USUARIOS["ana"])


@pytest.fixture
def cu2():
    """Outro usuário comum (Bruno)."""
    return cliente(USUARIOS["bruno"])


@pytest.fixture
def anonimo():
    return m.app.test_client()


def nome_unico(prefixo="Mun"):
    """Nome de município que não colide com o de outros testes."""
    return f"{prefixo} {uuid.uuid4().hex[:8]}"


@pytest.fixture
def novo_controle(ca, db):
    """Cria um controle e devolve o id: novo_controle(nome=None, ano=2030, sistema="SIA 7")."""
    def criar(nome=None, ano=2030, sistema="SIA 7", c=None):
        nome = nome or nome_unico()
        (c or ca).post("/processos/novo", data={"csrf": "t", "municipio": nome, "exercicio": ano, "sistema": sistema})
        r = db.execute("SELECT p.id FROM processos p JOIN municipios m ON m.id = p.municipio_id "
                       "WHERE m.nome = ? AND p.exercicio = ?", (nome, ano)).fetchone()
        assert r, f"controle {nome} {ano} não foi criado"
        return r[0]
    return criar


@pytest.fixture
def passo(db):
    """passo(pid, "condição SQL") -> primeira linha de passos do controle que atende à condição."""
    def buscar(pid, cond="1=1", args=()):
        return db.execute(f"SELECT * FROM passos WHERE processo_id=? AND {cond} ORDER BY ordem LIMIT 1",
                          (pid, *args)).fetchone()
    return buscar
