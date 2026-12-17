# Histórico de versões

Todas as mudanças relevantes do Controle do Exercício ficam registradas aqui.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o
[Versionamento Semântico](https://semver.org/lang/pt-BR/):
- **MAIOR**: muda algo que exige ação de quem usa ou administra (ex.: reinstalar a tarefa);
- **MENOR**: funcionalidade nova;
- **CORREÇÃO**: conserto de erro.

## [Não lançado]

### Corrigido
- Testes no GitHub Actions: o workflow ainda importava o antigo `passos.py` e falhava antes de rodar os testes. As regras dos checklists continuam conferidas pelos próprios testes.

## [1.1.0] - 2026-12-17

Organização do projeto e da documentação. Nada muda para quem usa o site.

### Organização do código
- O `app.py` (cerca de 1.500 linhas) foi dividido no pacote `controle/`: configuração, banco, regras do checklist, segurança, formatos e rotas por assunto. `passos.py` virou `controle/checklists.py`, e `backup.py`, `templates/` e `static/` foram para dentro do pacote.
- O comportamento não mudou: as páginas geradas antes e depois são idênticas (conferido com dados de demonstração e numa cópia dos dados reais), e todos os testes passam.
- O `app.py` continua na raiz, só como ponto de entrada; o `iniciar.bat` e a tarefa agendada não mudam.
- **Ao atualizar o servidor:** depois do `git pull`, reinicie a tarefa agendada.

### Documentação
- README de vitrine, com capturas de tela, tabela de guias e início rápido.
- Guias separados em `docs/`: Instalação e configuração, Administração, e Desenvolvimento e GitHub.
- `scripts/criar_dados_demo.py`: cria dados fictícios para demonstração e capturas de tela, sem tocar nos dados reais.

## [1.0.0] - 2026-12-17

Primeira versão publicada no GitHub.

### Controles e checklist
- Um controle por **município + exercício**, com checklist por **sistema** (**SIA 7**: 45 passos; **SIA 8**: 44 passos), em abas por módulo e fases (Pré-Abertura, Abertura e Fechamento, terminando no livro da Dívida Ativa).
- Escolha do sistema **obrigatória** ao criar. Um administrador pode trocar o sistema enquanto o controle não foi iniciado.
- Passos do SIA 8 ainda sem documentação aparecem como **"A definir"**.
- Município sem Água e Esgoto: a aba fica anulada e não conta no progresso. A marcação passa para o controle do ano seguinte.
- Fechar o exercício anterior exige confirmações e lista as pendências.
- Desmarcar um passo exige motivo. Passo de relatório sem anexo exige justificativa.
- Anotações múltiplas por passo, com autor e data.
- Dados do controle: cliente, exceções, erros e conferência do saldo da Dívida Ativa.

### Tela inicial
- Situação de cada controle, sistema, andamento por fase e última movimentação.
- Filtro instantâneo por município (sem acento), exercício, sistema e situação.
- Colunas ordenáveis.
- Criação de controle numa janela, com aviso de controles existentes e de nomes parecidos.

### Anexos e segurança
- Anexos por passo, com envio com barra de progresso e download de todos em `.zip` com índice.
- Bloqueio de programas, scripts e arquivos disfarçados. Só tipos seguros abrem no navegador.
- Login, perfis de administrador e usuário, proteção CSRF e histórico completo de cada controle.

### Administração
- Usuários e senhas, renomear município, página de sugestões com imagens.
- Backup automático diário (banco, anexos e chave), com limpeza dos antigos.
- Inicialização automática pelo Agendador de Tarefas do Windows (`scripts/instalar_servico.ps1`).
- Edição do caminho e da orientação dos passos e links de manual por sistema (desligada por padrão: `CONTROLE_EDITAR_PASSOS`).

### Projeto
- Testes automáticos (`tests/`, pytest), rodados no GitHub Actions a cada envio.
- Manual do usuário em `docs/`, com gerador do PDF em `scripts/gerar_manual_pdf.py`.

[Não lançado]: https://github.com/joaovitor-sia/controle-exercicio-sia/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/joaovitor-sia/controle-exercicio-sia/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/joaovitor-sia/controle-exercicio-sia/releases/tag/v1.0.0
