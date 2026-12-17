# Modelos de passos do exercício, um por sistema (SIA 7 e SIA 8).
# SIA 7: baseado no repositório Suporte-SIA (Aplicações/SIA 7/Abertura e Fechamento do Exercício
# e Fluxo da Dívida Ativa/1 Inscrição de Dívida Ativa) e nos checklists dos cards
# "Dívida Ativa e Abertura Exercício" de 2025 no Trello (quadro Suporte).
# SIA 8: baseado na pasta "Abertura do Exercício SIA 8". O que ela ainda não documenta
# (Água e Esgoto, gráfica, fechar o exercício e todo o Fechamento) fica "A definir: menu do SIA 8".
#
# Campos: (fase, módulo, item, onde no sistema, observação, gera relatório/arquivo?)
# Alterar esta lista afeta apenas os controles criados DEPOIS da alteração.
#
# - Fase: Pré-Abertura, Abertura ou Fechamento (seções dentro de cada aba).
# - Módulo: a aba onde o passo aparece. "Geral" reúne os passos comuns a todos os módulos.
# - A ORDEM da lista é a ordem de execução (o número do passo). Por isso os passos de cada
#   aba aparecem com números salteados: o número mostra em que ponto do processo inteiro ele entra.
#
# Regras (conferidas no fim deste arquivo; o app não inicia se forem quebradas):
# - as fases ficam agrupadas na ordem Pré-Abertura → Abertura → Fechamento;
# - o último passo é sempre o livro da Dívida Ativa (Fechamento, aba Geral);
# - "Fechar o exercício anterior" fica na Abertura, depois das efetivações e antes do
#   reajuste das Receitas Diversas.

FASES = [
    ("Pré-Abertura", "Pré-requisitos: ter o decreto e o índice em mãos antes de abrir o exercício."),
    ("Abertura", "Abre o exercício (sem fechar o anterior), reajusta, projeta ou simula e efetiva os cálculos."),
    ("Fechamento", "Conferências antes da inscrição e inscrição em Dívida Ativa. Termina sempre no livro."),
]

MODULOS = ["Geral", "Imobiliário", "Mobiliário", "Água e Esgoto", "Diversos"]

# Nome do passo que fecha o exercício anterior no SIA 7 (irreversível). O app pede confirmação
# extra nele e confere as pendências do Fechamento do controle do ano anterior.
PASSO_FECHAR_EXERCICIO = "Fechar o exercício anterior"

ULTIMO_PASSO_FECHAMENTO = "Consultar, imprimir e salvar o livro da Dívida Ativa"

A_DEFINIR = "A definir: menu do SIA 7"

G, IMO, MOB, AGU, DIV = MODULOS

# Aba que pode ser anulada no controle quando o município não possui Água e Esgoto.
MODULO_AGUA = AGU
PRE, ABE, FEC = (f for f, _ in FASES)

VENCIMENTOS = ("Tipo (imposto ou taxa), número de parcelas, vencimentos, parcela única e "
               "mensagem do ano novo.")
DESCONTOS = "Todos os descontos, parcela e percentual."

PASSOS = [
    # ================================================================== Pré-Abertura
    (PRE, G, "Obter o decreto e o índice de correção do novo exercício", "—",
     "Anexe o decreto. Registre na anotação o índice usado (ex.: IGPM 4,46, arredondar 2 casas). "
     "Sem índice e com ISSWeb: criar o exercício do Mobiliário com índice zerado para não travar as notas.", True),
    (PRE, G, "Confirmar com o cliente as exceções do exercício", "Contato com o cliente",
     "Ex.: manter o mesmo valor do ano anterior no Imobiliário, Mobiliário ou Receitas Diversas; "
     "reajustar receita por receita. Registre na anotação o que foi combinado.", False),
    (PRE, IMO, "Verificar vigência de alterações de zoneamento e características",
     "Imobiliário → 1. Tabelas Gerais → Características",
     "Vigência antes do novo exercício: ajustar antes do índice. Só no novo exercício: ajustar depois.", False),

    # ================================================================== Abertura
    # ---- Geral: abre o exercício e cadastra índice e UFM
    (ABE, G, "Abrir o novo exercício sem fechar o anterior",
     "Principal → 2.1 Empresa → aba Ano → Abre Exercício",
     "Não fechar o ano anterior neste momento. Ele é fechado no fim da Abertura.", False),
    (ABE, G, "Cadastrar o índice de correção (data e valor)", "Reajustar Valores → Índices de Correção",
     "Usar o índice do decreto da Pré-Abertura. Prioritário: evita guias e parcelamentos com valor defasado.",
     False),
    (ABE, G, "Cadastrar ano e valor da UFM e URM", "Reajustar Valores → UFM",
     "Mesmo cálculo do índice. Registre o valor na anotação.", False),

    # ---- Imobiliário
    (ABE, IMO, "Reajustar valores imobiliários", "Reajustar Valores → Valores Imobiliários",
     "Ano base, novo ano e % do índice (0% se o cliente manteve o valor). Conferir as opções de ITBI e de "
     "valor mínimo/máximo; código de cobrança geralmente desmarcado.", False),
    (ABE, IMO, "Conferir setor de vencimentos", "Imobiliário → Setor de Vencimentos", VENCIMENTOS, False),
    (ABE, IMO, "Conferir descontos", "Imobiliário → Descontos", DESCONTOS, False),
    (ABE, IMO, "Projetar o IPTU", "Imobiliário → 3.1 Calcular I.P.T.U → Projeta",
     "Cálculo Total com o ano do exercício; conferir se trouxe o índice cadastrado. "
     "Se o decreto trouxer o m², conferir depois.", False),
    (ABE, IMO, "Comparar lançamentos do Imobiliário", "Imobiliário → 5.18 Comparativo dos Lançamentos",
     "Ano anterior e atual; ordem Diferença em %.", True),

    # ---- Mobiliário
    (ABE, MOB, "Reajustar valores mobiliários", "Reajustar Valores → Valores Mobiliários",
     "Ano base, novo ano e % do índice. Aplica só onde o tipo de valor é Valor Real.", False),
    (ABE, MOB, "Conferir setor de vencimentos", "Mobiliário → Setor de Vencimentos",
     VENCIMENTOS + " Conferir também ISS Fixo e alvarás.", False),
    (ABE, MOB, "Conferir descontos", "Mobiliário → Descontos", DESCONTOS, False),
    (ABE, MOB, "Projetar o Mobiliário", "Mobiliário → 4.1 Cálculo Anual",
     "Setor de vencimento, ano do exercício e receita principal; desmarcar \"Calcular e Efetivar\" "
     "e clicar em Calcular.", False),
    (ABE, MOB, "Comparar lançamentos do Mobiliário", "Mobiliário → 5.3 Compara Lançamentos do Mobiliário",
     "Ordem Diferença em %, por receita principal.", True),

    # ---- Água e Esgoto (passos básicos; completar os menus do SIA 7)
    (ABE, AGU, "Reajustar tarifas de água e esgoto", A_DEFINIR,
     "Ano base, novo ano e % do índice ou tabela de tarifas do decreto.", False),
    (ABE, AGU, "Conferir setor de vencimentos", A_DEFINIR, VENCIMENTOS, False),
    (ABE, AGU, "Conferir descontos", A_DEFINIR, DESCONTOS, False),
    (ABE, AGU, "Conferir as tarifas e os lançamentos de água e esgoto", A_DEFINIR,
     "Gerar relatório para o cliente conferir os valores antes da emissão.", True),

    # ---- Diversos (o que não depende do fechamento do exercício anterior)
    (ABE, DIV, "Conferir setor de vencimentos", "Receitas Diversas → Setor de Vencimentos", VENCIMENTOS, False),
    (ABE, DIV, "Conferir descontos", "Receitas Diversas → Descontos", DESCONTOS, False),

    # ---- Geral: confirmação do cliente antes de efetivar
    (ABE, G, "Obter a confirmação do cliente para efetivar", "Contato com o cliente",
     "O cliente confere os relatórios de comparação (Imobiliário, Mobiliário, Água e Esgoto) e confirma "
     "os valores. Anexe o e-mail ou a confirmação.", True),

    # ---- Efetivações e arquivos para a gráfica
    (ABE, IMO, "Efetivar o IPTU", "Imobiliário → 3.9 Efetivar Cálculo Anual",
     "Ano do exercício, operação Efetivar Projeção e tipo de cálculo. Se ainda no ano corrente, "
     "bloquear a emissão de guias no Portal de Serviços.", False),
    (ABE, MOB, "Efetivar o Mobiliário", "Mobiliário → 4.11 Efetiva Cálculo do Mobiliário",
     "Ano do exercício, só a receita a efetivar e operação Efetivar Projeção.", False),
    (ABE, IMO, "Exportar arquivo para a gráfica (se houver)", "Imobiliário → 8.1", "", True),
    (ABE, MOB, "Exportar arquivo para a gráfica (se houver)", "Mobiliário → 7.1", "", True),
    (ABE, AGU, "Exportar arquivo para a gráfica (se houver)", "Água → 10.1", "", True),

    # ---- Geral: fecha o exercício anterior; depois, Receitas Diversas
    (ABE, G, PASSO_FECHAR_EXERCICIO, "Principal → 2.1 Empresa → aba Ano → Fechar Exercício",
     "IRREVERSÍVEL: não é possível reabrir. Só depois da inscrição em Dívida Ativa e do livro do "
     "exercício anterior (Fechamento do controle do ano anterior).", False),
    (ABE, DIV, "Reajustar valores de receitas diversas", "Reajustar Valores → Valores Diversos",
     "Só depois de fechar o exercício anterior. Índice acumulado de 12 meses; ver se é para todas as "
     "receitas ou receita por receita. Confirmar antes com o servidor.", False),

    # ================================================================== Fechamento
    (FEC, G, "Combinar a data de parada com os bancos", "Ofício ou e-mail aos bancos",
     "Parar o recebimento em rede bancária. Recebendo até 31/12, volta a partir de 10/01. "
     "Anexe o e-mail/ofício.", True),
    (FEC, G, "Verificar as receitas e gerar a relação de devedores por receita",
     "Financeiro → 7.18.7 Relação dos Devedores por Receita",
     "Ref.: último dia do ano; 1 – Aberto do Exercício; não listar projetados. Se o cliente excluir "
     "dívidas depois de gerar, registre na anotação.", True),
    (FEC, G, "Cancelar lançamentos indevidos ou prescritos", "Financeiro → 2.3 Cancelamento do Lançamento",
     "Só com legislação autorizando ou lançamento indevido (ver manual).", False),
    (FEC, G, "Conferir parcelamentos com 3 ou mais parcelas vencidas",
     "Financeiro → 7.22.1 Relação dos Parcelamentos",
     "Critério do termo de confissão ou REFIS. Se o cliente não faz estorno, registre na anotação.", True),
    (FEC, G, "Estornar parcelamentos em atraso", "Financeiro → 2.5.1 Estorno de Parcelamento",
     "Só os que o cliente decidiu estornar para lançar em Dívida Ativa.", False),
    (FEC, MOB, "Gerar guias de movimento pendente (ISSWeb)",
     "Mobiliário → 3.5.2 Geração de Guias dos Movimentos Pendentes",
     "Últimos 5 anos; Prestador e Tomador, Mobiliário e Diversos. Se a prefeitura não usa o ISSWeb, "
     "registre na anotação.", False),
    (FEC, G, "Conferir extrato bancário x boletim de arrecadação", "Financeiro → 7.4.5 Boletim de Arrecadação",
     "Todos os arquivos de retorno processados. Com divergência e o servidor querendo prosseguir, "
     "anexe o e-mail autorizando.", True),
    (FEC, G, "Atualizar o SIA", "Atualizador do SIA", "", False),
    (FEC, G, "Inativar os usuários", "—",
     "Nenhum usuário pode estar conectado fazendo lançamentos.", False),
    (FEC, G, "Fazer backup da base", "backup_fiorilli.exe ou IBExpert",
     "Gera o siadados.fbk. Registre aqui onde o backup foi salvo; se não fez, explique.", False),
    (FEC, G, "Cadastrar o livro do ano", "Financeiro → 6.2.1 Cadastro de Livros",
     "Ver antes no 6.2.3 se já existe.", False),
    (FEC, G, "Gerar o livro (inscrição em Dívida Ativa)", "Financeiro → 6.2.2 Geração de Livros",
     "Módulo 99 TODOS; data = último dia do ano; não considerar projetados. Todos os arquivos de retorno "
     "ou baixas manuais com data contábil dentro do exercício.", True),
    (FEC, G, "Gerar e salvar os relatórios de conferência para o Tributos",
     "Relatórios de Conferência da Dívida Ativa",
     "Conferir se o saldo inicial da Dívida Ativa bate com o saldo final do ano anterior.", True),
    (FEC, G, "Gerar e salvar os relatórios de conferência para a Contabilidade",
     "Relatórios de Conferência da Dívida Ativa",
     "Conferir os relatórios tributários com os contábeis.", True),
    (FEC, G, ULTIMO_PASSO_FECHAMENTO, "Financeiro → 6.2.3 Consulta Livros",
     "Último passo: conferir se a impressão ficou correta e salvar uma cópia.", True),
]

# ================================================================== SIA 8
# Fonte: "Abertura do Exercício SIA 8/README.md". No SIA 8 o reajuste é feito numa janela só
# (Entidade → Reajustar Valores), os vencimentos/descontos ficam centralizados no 1.10 e o
# cálculo é simulado → comparado → efetivado (nada é lançado antes de efetivar).
A_DEFINIR_8 = "A definir: menu do SIA 8"
VENC_8 = "Principal → 1. Cadastros → 1.10 Setores de Vencimento (filtrar o módulo {})"
REAJUSTAR_8 = "Principal → 1. Cadastros → 1.1 Entidade → aba Configurações → Reajustar Valores"

PASSOS_SIA8 = [
    # ================================================================== Pré-Abertura
    (PRE, G, "Obter o decreto e o índice de correção do novo exercício", "—",
     "Anexe o decreto. Registre na anotação o índice usado (ex.: IGPM 4,46, arredondar 2 casas). "
     "Sem índice e com ISSWeb: criar o exercício do Mobiliário com índice zerado (ano base e novo ano) "
     "para não travar as notas.", True),
    (PRE, G, "Confirmar com o cliente as exceções do exercício", "Contato com o cliente",
     "Ex.: manter o mesmo valor do ano anterior no Imobiliário, Mobiliário ou Receitas Diversas; "
     "reajustar receita por receita. Registre na anotação o que foi combinado.", False),
    (PRE, IMO, "Verificar vigência de alterações de zoneamento e características", A_DEFINIR_8,
     "Vigência antes do novo exercício: ajustar antes do índice. Só no novo exercício: ajustar depois.", False),

    # ================================================================== Abertura
    # ---- Geral: abre o exercício, índice, UFM e reajuste (janela única)
    (ABE, G, "Abrir o novo exercício sem fechar o anterior",
     "Principal → 1. Cadastros → 1.1 Entidade → aba Configurações → Alterar → Abrir Exercício",
     "Informe o ano e clique em Salvar. Não fechar o ano anterior: só depois da conferência dos relatórios "
     "tributários com os contábeis da Dívida Ativa.", False),
    (ABE, G, "Cadastrar o índice de correção (data e valor)", "Principal → 1. Cadastros → 1.11 Índices de Correção",
     "Selecionar o índice e Alterar (outro tipo de índice: Incluir). No desdobramento, Incluir o valor. "
     "Anual: valor anterior + novo %. Mensal: (valor anterior + novo %) / 100.", False),
    (ABE, G, "Cadastrar o valor da UFM", "Principal → 1. Cadastros → 1.11 Índices de Correção",
     "Mesmo procedimento do índice de correção. Registre o valor na anotação.", False),
    (ABE, G, "Reajustar valores das tabelas", REAJUSTAR_8,
     "Percentual do decreto, exercício de referência (o anterior), novo exercício, arredondamento e as tabelas "
     "a reajustar. Avaliar as opções automáticas: importar/copiar fichas contábeis de receitas (SCPI), "
     "contabilização das receitas e plano de contas comentado. Receitas Diversas só depois do fechamento "
     "do ano anterior (aba Diversos).", False),

    # ---- Imobiliário
    (ABE, IMO, "Conferir setor de vencimentos", VENC_8.format("Imobiliário"),
     "Receitas principais, número de parcelas, parcela única, vencimentos e mensagem da parcela.", False),
    (ABE, IMO, "Conferir descontos", VENC_8.format("Imobiliário") + " → Descontos", DESCONTOS, False),
    (ABE, IMO, "Simular o cálculo do IPTU", "Imobiliário → 2.3 Simular Valor em Lote → Gerar Simulação (F2)",
     "Anote o código da simulação. Dá para imprimir cada cadastro e valores. Nada é lançado até efetivar.", False),
    (ABE, IMO, "Comparar lançamentos do Imobiliário", "Imobiliário → 2.4 Comparar Lançamento",
     "Exercício x Simulação, com o exercício e o código da simulação (F2). Conferir a diferença em % e os "
     "valores de cada ano.", True),

    # ---- Mobiliário
    (ABE, MOB, "Conferir setor de vencimentos", VENC_8.format("Mobiliário"),
     "Receitas principais, número de parcelas, parcela única, vencimentos e mensagem da parcela.", False),
    (ABE, MOB, "Conferir descontos", VENC_8.format("Mobiliário") + " → Descontos", DESCONTOS, False),
    (ABE, MOB, "Simular o cálculo do Mobiliário", "Mobiliário → 4.3 Simular Valor em Lote → Gerar Simulação (F2)",
     "Anote o código da simulação. Dá para imprimir cada cadastro e valores. Nada é lançado até efetivar.", False),
    (ABE, MOB, "Comparar lançamentos do Mobiliário", "Mobiliário → 4.4 Comparar Lançamento",
     "Exercício x Simulação, com o exercício e o código da simulação (F2). Conferir a diferença em % e os "
     "valores de cada ano.", True),

    # ---- Água e Esgoto (sem documentação do SIA 8 ainda)
    (ABE, AGU, "Reajustar tarifas de água e esgoto", A_DEFINIR_8,
     "Ano base, novo ano e % do índice ou tabela de tarifas do decreto.", False),
    (ABE, AGU, "Conferir setor de vencimentos", A_DEFINIR_8, VENCIMENTOS, False),
    (ABE, AGU, "Conferir descontos", A_DEFINIR_8, DESCONTOS, False),
    (ABE, AGU, "Conferir as tarifas e os lançamentos de água e esgoto", A_DEFINIR_8,
     "Gerar relatório para o cliente conferir os valores antes da emissão.", True),

    # ---- Diversos (o que não depende do fechamento do exercício anterior)
    (ABE, DIV, "Conferir setor de vencimentos", VENC_8.format("Receitas Diversas"), VENCIMENTOS, False),
    (ABE, DIV, "Conferir descontos", VENC_8.format("Receitas Diversas") + " → Descontos", DESCONTOS, False),

    # ---- Geral: confirmação do cliente antes de efetivar
    (ABE, G, "Obter a confirmação do cliente para efetivar", "Contato com o cliente",
     "O cliente confere os relatórios de comparação (Imobiliário, Mobiliário, Água e Esgoto) e confirma "
     "os valores. Anexe o e-mail ou a confirmação.", True),

    # ---- Efetivações e arquivos para a gráfica
    (ABE, IMO, "Efetivar o IPTU",
     "Imobiliário → 2.3 Simular Valor em Lote → Consultar Simulação → Efetivar Cálculo",
     "Selecione a simulação conferida e clique em Efetivar Cálculo: o sistema lança os débitos.", False),
    (ABE, MOB, "Efetivar o Mobiliário", "Mobiliário → 4.1 Cálculo Mobiliário → Calcular (F2)",
     "Filtre os cadastros a calcular e clique em Calcular: o sistema lança os débitos.", False),
    (ABE, IMO, "Exportar arquivo para a gráfica (se houver)", A_DEFINIR_8, "", True),
    (ABE, MOB, "Exportar arquivo para a gráfica (se houver)", A_DEFINIR_8, "", True),
    (ABE, AGU, "Exportar arquivo para a gráfica (se houver)", A_DEFINIR_8, "", True),

    # ---- Geral: fecha o exercício anterior; depois, Receitas Diversas
    (ABE, G, PASSO_FECHAR_EXERCICIO, A_DEFINIR_8,
     "Só depois da inscrição em Dívida Ativa e do livro do exercício anterior (Fechamento do controle do "
     "ano anterior) e da conferência dos relatórios tributários com os contábeis.", False),
    (ABE, DIV, "Reajustar valores de receitas diversas", REAJUSTAR_8 + " (Receitas Diversas)",
     "Só depois de fechar o exercício anterior (o fechamento já atualiza os valores). Perguntar antes ao "
     "servidor se os serviços seguem o índice. Decreto para cada receita: criar em Principal → 2.1 Tabela "
     "de Cálculos.", False),

    # ================================================================== Fechamento (sem documentação do SIA 8 ainda)
    (FEC, G, "Combinar a data de parada com os bancos", "Ofício ou e-mail aos bancos",
     "Parar o recebimento em rede bancária. Recebendo até 31/12, volta a partir de 10/01. "
     "Anexe o e-mail/ofício.", True),
    (FEC, G, "Verificar as receitas e gerar a relação de devedores por receita", A_DEFINIR_8,
     "Ref.: último dia do ano; aberto do exercício; não listar projetados. Se o cliente excluir "
     "dívidas depois de gerar, registre na anotação.", True),
    (FEC, G, "Cancelar lançamentos indevidos ou prescritos", A_DEFINIR_8,
     "Só com legislação autorizando ou lançamento indevido.", False),
    (FEC, G, "Conferir parcelamentos com 3 ou mais parcelas vencidas", A_DEFINIR_8,
     "Critério do termo de confissão ou REFIS. Se o cliente não faz estorno, registre na anotação.", True),
    (FEC, G, "Estornar parcelamentos em atraso", A_DEFINIR_8,
     "Só os que o cliente decidiu estornar para lançar em Dívida Ativa.", False),
    (FEC, MOB, "Gerar guias de movimento pendente (ISSWeb)", A_DEFINIR_8,
     "Últimos 5 anos; Prestador e Tomador, Mobiliário e Diversos. Se a prefeitura não usa o ISSWeb, "
     "registre na anotação.", False),
    (FEC, G, "Conferir extrato bancário x boletim de arrecadação", A_DEFINIR_8,
     "Todos os arquivos de retorno processados. Com divergência e o servidor querendo prosseguir, "
     "anexe o e-mail autorizando.", True),
    (FEC, G, "Atualizar o SIA", A_DEFINIR_8, "", False),
    (FEC, G, "Inativar os usuários", "—",
     "Nenhum usuário pode estar conectado fazendo lançamentos.", False),
    (FEC, G, "Fazer backup da base", A_DEFINIR_8,
     "Registre aqui onde o backup foi salvo; se não fez, explique.", False),
    (FEC, G, "Cadastrar o livro do ano", A_DEFINIR_8, "Ver antes se já existe.", False),
    (FEC, G, "Gerar o livro (inscrição em Dívida Ativa)", A_DEFINIR_8,
     "Todos os módulos; data = último dia do ano; não considerar projetados. Todos os arquivos de retorno "
     "ou baixas manuais com data contábil dentro do exercício.", True),
    (FEC, G, "Gerar e salvar os relatórios de conferência para o Tributos", A_DEFINIR_8,
     "Conferir se o saldo inicial da Dívida Ativa bate com o saldo final do ano anterior.", True),
    (FEC, G, "Gerar e salvar os relatórios de conferência para a Contabilidade", A_DEFINIR_8,
     "Conferir os relatórios tributários com os contábeis.", True),
    (FEC, G, ULTIMO_PASSO_FECHAMENTO, A_DEFINIR_8,
     "Último passo: conferir se a impressão ficou correta e salvar uma cópia.", True),
]

# Sistemas disponíveis na criação de um controle. Controles antigos (sem sistema) são do SIA 7.
SISTEMAS = ["SIA 7", "SIA 8"]
SISTEMA_PADRAO = "SIA 7"
PASSOS_POR_SISTEMA = {"SIA 7": PASSOS, "SIA 8": PASSOS_SIA8}

# ------------------------------------------------------------------ conferências do modelo
_fases = [f for f, _ in FASES]
for _sis, _lista in PASSOS_POR_SISTEMA.items():
    assert all(p[0] in _fases for p in _lista), f"Fase desconhecida em {_sis}."
    assert all(p[1] in MODULOS for p in _lista), f"Módulo desconhecido em {_sis}."
    assert [p[0] for p in _lista] == sorted((p[0] for p in _lista), key=_fases.index), \
        f"{_sis}: os passos precisam estar agrupados na ordem das fases: " + ", ".join(_fases)
    assert _lista[-1][0] == FEC and _lista[-1][2] == ULTIMO_PASSO_FECHAMENTO, \
        f"{_sis}: o último passo do Fechamento deve ser o livro da Dívida Ativa."
    assert len({(p[1], p[2]) for p in _lista}) == len(_lista), f"{_sis}: passo repetido no mesmo módulo."
    assert any(p[2] == PASSO_FECHAR_EXERCICIO for p in _lista), f"{_sis}: falta o passo de fechar o exercício."
assert set(SISTEMAS) == set(PASSOS_POR_SISTEMA) and SISTEMA_PADRAO in SISTEMAS
