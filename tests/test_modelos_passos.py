"""Regras dos checklists em controle/checklists.py (SIA 7 e SIA 8)."""
import pytest

from controle import checklists as P

FASES = [f for f, _ in P.FASES]


@pytest.mark.parametrize("sistema", P.SISTEMAS)
def test_fases_agrupadas_e_modulos_validos(sistema):
    lista = P.PASSOS_POR_SISTEMA[sistema]
    assert all(p[0] in FASES for p in lista)
    assert all(p[1] in P.MODULOS for p in lista)
    assert [p[0] for p in lista] == sorted((p[0] for p in lista), key=FASES.index)


@pytest.mark.parametrize("sistema", P.SISTEMAS)
def test_ultimo_passo_e_o_livro(sistema):
    ultimo = P.PASSOS_POR_SISTEMA[sistema][-1]
    assert ultimo[0] == "Fechamento" and ultimo[2] == P.ULTIMO_PASSO_FECHAMENTO


@pytest.mark.parametrize("sistema", P.SISTEMAS)
def test_sem_passo_repetido_e_com_fechar_exercicio(sistema):
    lista = P.PASSOS_POR_SISTEMA[sistema]
    assert len({(p[1], p[2]) for p in lista}) == len(lista)
    assert sum(p[2] == P.PASSO_FECHAR_EXERCICIO for p in lista) == 1


def test_fechar_exercicio_fica_na_abertura_antes_do_reajuste_de_diversos():
    for sistema, lista in P.PASSOS_POR_SISTEMA.items():
        itens = [p[2] for p in lista]
        i = itens.index(P.PASSO_FECHAR_EXERCICIO)
        assert lista[i][0] == "Abertura", sistema
        assert i < itens.index("Reajustar valores de receitas diversas"), sistema


def test_sia8_usa_caminhos_do_sia8():
    lista = P.PASSOS_SIA8
    caminhos = " ".join(p[3] for p in lista)
    assert "1.1 Entidade" in caminhos and "2.3 Simular Valor em Lote" in caminhos
    assert "2.1 Empresa" not in caminhos
    assert not any(p[3].startswith("Financeiro") for p in lista)
    assert any(p[3] == P.A_DEFINIR_8 for p in lista)


def test_pasta_de_dados_padrao_continua_na_raiz_do_projeto():
    """Sem CONTROLE_DADOS, os dados ficam em <projeto>/dados (onde sempre estiveram), e não dentro do pacote."""
    import os
    from controle import config
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert config.BASE_DIR == raiz
    assert os.path.isfile(os.path.join(config.BASE_DIR, "iniciar.bat"))


def test_quantidade_de_passos():
    assert len(P.PASSOS) == 45
    assert len(P.PASSOS_SIA8) == 44
