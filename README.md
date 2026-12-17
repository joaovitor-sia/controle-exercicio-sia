# Controle do Exercício – SIA 7 e SIA 8

[![Testes](https://github.com/joaovitor-sia/controle-exercicio-sia/actions/workflows/testes.yml/badge.svg)](https://github.com/joaovitor-sia/controle-exercicio-sia/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-1f5fae)
![Uso interno](https://img.shields.io/badge/uso-interno-6b7280)

Site da rede interna para acompanhar a **abertura e o fechamento do exercício** de cada município, incluindo a inscrição em Dívida Ativa. Cobre os sistemas **SIA 7 e SIA 8**: cada passo registra quem fez e quando, com anexos, anotações e histórico completo.

> **Uso interno.** Este repositório é privado e não tem licença de uso aberta. O código pertence ao setor; não publique nem copie para fora da organização.

![Tela inicial com os controles de 2026](docs/imagens/tela-inicial.png)

<sub>Capturas feitas com [dados fictícios de demonstração](docs/DESENVOLVIMENTO.md#dados-de-demonstração).</sub>

## Funcionalidades

**Controles e checklist**
- Um controle por **município + exercício** (ex.: Bastos 2026), com o checklist do sistema escolhido: **SIA 7** (45 passos) ou **SIA 8** (44 passos).
- Passos em **abas por módulo**: Geral, Imobiliário, Mobiliário, Água e Esgoto e Diversos. Dentro de cada aba, os passos ficam nas fases **Pré-Abertura**, **Abertura** e **Fechamento**, que termina sempre no livro da Dívida Ativa.
- Cada passo marcado registra **quem fez e quando**. Desmarcar exige motivo, e passo de relatório sem anexo exige justificativa.
- **Fechar o exercício anterior** pede confirmações e lista o que ainda está pendente.
- **Município sem Água e Esgoto:** a aba é anulada e sai do progresso.
- **Dados do controle:** cliente/contato, exceções, erros e **conferência do saldo da Dívida Ativa**, com cálculo da diferença e pedido de justificativa.

![Página de um controle: abas por módulo, fases e passos com anexos](docs/imagens/controle.png)

**Tela inicial**
- Situação de cada controle, sistema, andamento por fase e última movimentação.
- Filtros instantâneos: município (sem precisar de acento), exercício, sistema e situação.
- Colunas ordenáveis.
- Criação de controle numa janela que avisa de controles já existentes e de nomes parecidos, e exige a escolha do sistema.

![Janela de novo controle, avisando dos controles que já existem](docs/imagens/novo-controle.png)

**Anexos, anotações e histórico**
- Anexos por passo, com barra de progresso, e download de todos em `.zip`, com índice.
- **Várias anotações por passo**, cada uma com autor e data.
- **Histórico completo** de cada controle, com opção de imprimir.
- Bloqueio de **anexos perigosos** (programas, scripts, atalhos e páginas web), inclusive disfarçados com outra extensão.

**Administração**
- Usuários com login e senha, em dois perfis: usuário e administrador.
- Renomear município, trocar o sistema de um controle ainda não iniciado e excluir controle.
- Página de **Sugestões** da equipe, com imagens.
- **Backup automático diário** e inicialização automática com o Windows.

## Início rápido

1. Instale o **Python 3.10+** marcando "Add python.exe to PATH".
2. Dê dois cliques em **`iniciar.bat`**.
3. Abra `http://localhost:8585` e crie o administrador na tela **Primeiro acesso**.

Os detalhes, inclusive como deixar o site iniciando sozinho com o Windows, estão em [Instalação e configuração](docs/INSTALACAO.md).

## Documentação

| Guia | Para quem | O que tem |
|---|---|---|
| 📘 [Manual do usuário](docs/MANUAL_DO_USUARIO.md) ([PDF](docs/Manual%20do%20Usuario%20-%20Controle%20do%20Exercicio.pdf)) | Toda a equipe | Como criar um controle e preencher cada etapa |
| ⚙️ [Instalação e configuração](docs/INSTALACAO.md) | Quem cuida do servidor | Instalação, tarefa agendada, reiniciar, variáveis |
| 🗄️ [Administração](docs/ADMINISTRACAO.md) | Administradores | Dados e backup, usuários, alterar os passos, Água e Esgoto |
| 🛠️ [Desenvolvimento e GitHub](docs/DESENVOLVIMENTO.md) | Quem altera o código | Estrutura, versões, atualizar e publicar, testes, dados de demonstração |
| 🗒️ [Histórico de versões](CHANGELOG.md) | Todos | O que mudou em cada versão |

Encontrou um problema ou tem uma ideia? [Abra um pedido](../../issues/new/choose) ou use a página **Sugestões** do próprio site.
