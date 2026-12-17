# Controle do Exercício – SIA 7 e SIA 8

[![Testes](https://github.com/joaovitor-sia/controle-exercicio-sia/actions/workflows/testes.yml/badge.svg)](https://github.com/joaovitor-sia/controle-exercicio-sia/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-1f5fae)
![Uso interno](https://img.shields.io/badge/uso-interno-6b7280)

Site da rede interna para acompanhar a **abertura e o fechamento do exercício** de cada município, incluindo a inscrição em Dívida Ativa. Cobre os sistemas **SIA 7 e SIA 8**: cada passo registra quem fez e quando, com anexos, anotações e histórico completo.

> **Uso interno.** Este repositório é privado e não tem licença de uso aberta. O código pertence ao setor; não publique nem copie para fora da organização.

📘 [Manual do usuário](docs/MANUAL_DO_USUARIO.md) · 🗒️ [Histórico de versões](CHANGELOG.md) · 🐞 [Abrir um pedido](../../issues/new/choose)

## Funcionalidades

**Controles e checklist**
- Um controle por **município + exercício** (ex.: Bastos 2026), com o checklist do sistema escolhido: **SIA 7** (45 passos) ou **SIA 8** (44 passos).
- Passos em **abas por módulo**: Geral, Imobiliário, Mobiliário, Água e Esgoto e Diversos. Dentro de cada aba, os passos ficam nas fases **Pré-Abertura**, **Abertura** e **Fechamento**, que termina sempre no livro da Dívida Ativa.
- Cada passo marcado registra **quem fez e quando**. Desmarcar exige motivo, e passo de relatório sem anexo exige justificativa.
- **Fechar o exercício anterior** pede confirmações e lista o que ainda está pendente.
- **Município sem Água e Esgoto:** a aba é anulada e sai do progresso.
- **Dados do controle:** cliente/contato, exceções, erros e **conferência do saldo da Dívida Ativa**, com cálculo da diferença e pedido de justificativa.

**Tela inicial**
- Situação de cada controle, sistema, andamento por fase e última movimentação.
- Filtros instantâneos: município (sem precisar de acento), exercício, sistema e situação.
- Colunas ordenáveis.
- Criação de controle numa janela que avisa de controles já existentes e de nomes parecidos.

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

## Estrutura do projeto

```
controle-exercicio-sia/
├── app.py                  o site (rotas, banco, segurança)
├── passos.py               checklists do SIA 7 e do SIA 8
├── backup.py               backup automático diário
├── templates/  static/     páginas, CSS e ícone
├── iniciar.bat             inicia o site (usado pela tarefa agendada)
├── scripts/
│   ├── instalar_servico.ps1    inicia sozinho com o Windows
│   ├── remover_servico.ps1     desfaz a inicialização automática
│   └── gerar_manual_pdf.py     gera o PDF do manual
├── docs/                   manual do usuário (.md e .pdf)
├── tests/                  testes automáticos (pytest)
├── .github/                testes no GitHub Actions e modelos de pedidos
├── requirements.txt        dependências (versões fixas)
└── requirements-dev.txt    + ferramentas de teste
```

Ficam **só no servidor**, fora do Git: `dados\`, `backup_dados\`, `logs\`, `.venv\` e as pastas de documentação de referência do SIA 7 e do SIA 8.

## Instalação (Windows, num servidor ou micro da rede)

1. Instale o **Python 3.10 ou mais novo** (python.org). Na instalação, marque **"Add python.exe to PATH"**.
2. Baixe o projeto (veja [Instalar numa máquina nova](#instalar-numa-máquina-nova-a-partir-do-github)) ou copie esta pasta para o servidor, por exemplo `C:\ControleExercicio`.
3. Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala o necessário, o que leva cerca de 1 minuto.
4. No próprio servidor, abra `http://localhost:8585`. Na primeira vez aparece a tela **Primeiro acesso**, onde você cria o administrador.
5. Nos outros micros, acesse `http://IP-DO-SERVIDOR:8585`. Para descobrir o IP, rode `ipconfig` no servidor.

Se os outros micros não conseguirem acessar, libere a porta no firewall do servidor (prompt como administrador):

```
netsh advfirewall firewall add rule name="Controle Exercicio" dir=in action=allow protocol=TCP localport=8585
```

### Deixar rodando sempre (inicia com o Windows)

1. Rode o `iniciar.bat` uma vez com dois cliques, para criar o ambiente Python. Depois **feche a janela**.
2. Abra o **PowerShell como administrador** e rode:
   ```
   powershell -ExecutionPolicy Bypass -File "C:\Joao\DAWeb\controle-exercicio\scripts\instalar_servico.ps1"
   ```

O script cria a tarefa **"Controle do Exercicio (SIA 7)"** no Agendador de Tarefas. O nome foi mantido para não exigir reinstalação. A tarefa funciona assim:
- inicia o app 30 s depois de o computador ligar, **mesmo sem ninguém fazer login**;
- roda com a conta de sistema do Windows, sem janela aberta;
- se o app cair, é reiniciado a cada 1 minuto;
- as mensagens vão para `logs\servico.log`.

Para **parar ou desfazer**, rode, também como administrador:
```
powershell -ExecutionPolicy Bypass -File "C:\Joao\DAWeb\controle-exercicio\scripts\remover_servico.ps1"
```

Para **reiniciar** o app depois de uma atualização do código, rode, como administrador:
```
Stop-ScheduledTask "Controle do Exercicio (SIA 7)"; Start-ScheduledTask "Controle do Exercicio (SIA 7)"
```
Se a porta continuar ocupada, rode o `scripts\remover_servico.ps1` e depois o `scripts\instalar_servico.ps1`.

### Linux (opcional)

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

## Versões e atualização pelo GitHub

O código fica no repositório **privado** https://github.com/joaovitor-sia/controle-exercicio-sia (ramo `main`). Só quem foi convidado em *Settings → Collaborators* tem acesso. Como os dados nunca entram no Git, atualizar o código **não mexe nos dados**.

Cada versão publicada recebe uma **tag** (`v1.0.0`, `v1.1.0`…) e fica descrita no [CHANGELOG](CHANGELOG.md) e em *Releases* no GitHub.

### Atualizar o servidor com a última versão
No servidor, no PowerShell, dentro da pasta do site:
```
cd C:\Joao\DAWeb\controle-exercicio
git pull
```
Depois **reinicie o app** (comando acima, como administrador) e peça um **Ctrl+F5** a cada pessoa.
Se a versão nova trouxer pacotes novos no `requirements.txt`, antes de reiniciar rode:
```
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Para voltar a uma versão anterior: `git checkout v1.0.0`. Para voltar à mais recente: `git checkout main`. Depois de cada troca, reinicie o app.

### Publicar uma alteração feita no servidor
1. Rode os testes (veja abaixo). Todos precisam passar.
2. Registre a mudança no `CHANGELOG.md`, na seção **Não lançado**.
3. Publique:
   ```
   git status
   git add -A
   git commit -m "Descreva o que mudou (ex.: corrige o caminho do passo 12 no SIA 8)"
   git push
   ```
Confira no `git status` se só aparecem arquivos de código e documentação. Dados nunca devem aparecer: se aparecerem, pare e verifique o `.gitignore`.

### Login no GitHub
O primeiro `git push` numa máquina pede o login do GitHub e depois fica salvo no Windows. Se a janela do navegador não concluir, use o login por código:
```
git -c credential.gitHubAuthModes=device -c credential.guiPrompt=false push
```
O terminal mostra um código de 8 letras. Digite esse código em https://github.com/login/device e autorize.

### Instalar numa máquina nova a partir do GitHub
```
git clone https://github.com/joaovitor-sia/controle-exercicio-sia.git C:\ControleExercicio
```
Depois siga a **Instalação** acima, a partir do passo 3. O banco começa vazio: para levar os dados, copie a pasta `dados\` do servidor antigo, com o app parado, ou restaure um backup.

## Testes automáticos

Os testes ficam em `tests/` e usam um **banco vazio e temporário**, criado e apagado a cada execução. Eles nunca tocam a pasta `dados\` real. Para rodar no servidor:
```
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```
O primeiro comando só é necessário uma vez. A cada envio ao GitHub, os mesmos testes rodam sozinhos no **GitHub Actions**: o resultado aparece como ✔ ou ✖ ao lado da versão e no selo do topo deste README.

## Manual do usuário

O manual fica em [`docs/MANUAL_DO_USUARIO.md`](docs/MANUAL_DO_USUARIO.md). Depois de editá-lo, gere o PDF de novo, que fica em `docs/`:
```
.venv\Scripts\python.exe scripts\gerar_manual_pdf.py
```

## Configurações (variáveis de ambiente, opcionais)

| Variável | Padrão | Para que serve |
|---|---|---|
| `CONTROLE_PORTA` | 8585 | Porta do servidor (definida no `iniciar.bat`; a 8080 fica para o JBoss) |
| `CONTROLE_DADOS` | pasta `dados` ao lado do app | Onde ficam o banco e os anexos |
| `CONTROLE_TAMANHO_MAX_MB` | 100 | Tamanho máximo por envio de anexos |
| `CONTROLE_BACKUP` | pasta `backups` ao lado do app | Onde ficam os backups automáticos (de preferência outro disco ou pasta de rede) |
| `CONTROLE_BACKUP_DIAS` | 30 | Quantos dias de backup guardar |
| `CONTROLE_EDITAR_PASSOS` | 0 | `1` mostra aos administradores a edição do caminho/orientação e do link do manual dos passos |

## Onde ficam os dados e o backup

Tudo fica na pasta **`dados`**:
- `controle.db` – banco SQLite (usuários, controles, passos, histórico)
- `anexos\` – arquivos anexados, um subdiretório por controle
- `sugestoes\` – imagens enviadas nas sugestões, um subdiretório por sugestão
- `chave_secreta.txt` – chave das sessões de login (não compartilhe)

**Backup automático:** enquanto o app estiver rodando, ele gera um backup por dia, um `.zip` com o banco, os anexos e a chave. Os backups vão para a pasta `backups` ou para a pasta definida em `CONTROLE_BACKUP`, e ficam guardados por `CONTROLE_BACKUP_DIAS` dias. O banco é copiado de forma consistente mesmo com o app em uso. Administradores acompanham, geram e baixam os backups no menu **Backup**.

Como o backup padrão fica no mesmo disco, o ideal é apontar `CONTROLE_BACKUP` para outro disco ou uma pasta de rede no `iniciar.bat`.

**Restaurar:** pare o app, renomeie a pasta `dados` atual (para guardar), extraia a pasta `dados` do `.zip` escolhido no lugar dela e inicie o app de novo.

Os anexos podem ter dados de contribuintes. Por isso, deixe a pasta acessível só ao servidor e use o app apenas na rede interna, sem expor a porta para a internet.

## Usuários e permissões

- **Usuário:** cria controles, marca e desmarca passos, anexa arquivos, escreve anotações e exclui os próprios anexos.
- **Administrador:** tudo isso, mais cadastrar, desativar e redefinir senha de usuários, excluir anexos de qualquer pessoa e excluir um controle inteiro.
- Usuários não são apagados, só **desativados**. Assim o histórico continua mostrando quem fez cada passo.

## Alterar os passos

Os passos ficam em **`passos.py`**, numa lista por sistema: **`PASSOS`** (SIA 7) e **`PASSOS_SIA8`** (SIA 8). A lista usada vem do sistema escolhido ao criar o controle; controles criados antes dessa opção são do SIA 7. Cada linha tem: fase, módulo (aba), item, onde no sistema, observação e se gera relatório (`True`/`False`). As alterações valem só para os controles criados **depois** da mudança.

**Pelo site, sem mexer no código** (recurso **desligado por enquanto**, até haver documentação atualizada): para ligar, troque `set CONTROLE_EDITAR_PASSOS=0` para `1` no `iniciar.bat` e reinicie a tarefa. Isso mostra, para administradores, os blocos "Caminho e orientação do passo" e "Link do manual" na página do controle. Com o recurso ligado, o administrador pode corrigir o caminho ("onde") e a orientação de qualquer passo, em *Anexos e anotação → Caminho e orientação do passo*. A correção fica na tabela `modelo_passos` do banco, por sistema. Ela vale para os próximos controles e, se marcado, também para os passos ainda não feitos dos controles em andamento. Ela tem prioridade sobre o texto de `passos.py`. O nome, a ordem, a fase e o módulo dos passos continuam só no código.

O administrador também pode **trocar o sistema** de um controle ainda não iniciado (sem passo feito, anexo ou anotação): o checklist é refeito com o modelo do outro sistema.

Os links de manual (📘) também são separados por sistema: um link cadastrado num controle do SIA 8 aparece só nos controles do SIA 8.

Regras conferidas ao iniciar o app (ele não sobe se forem quebradas) e também pelos testes:
- os passos ficam agrupados na ordem das fases: Pré-Abertura, Abertura, Fechamento;
- o módulo de cada passo é um destes: Geral, Imobiliário, Mobiliário, Água e Esgoto, Diversos;
- o último passo do Fechamento é sempre o livro da Dívida Ativa.

A ordem da lista é a ordem de execução: por isso, dentro de uma aba, os números dos passos aparecem salteados. Os passos ainda sem caminho documentado têm o menu "A definir: menu do SIA 7" ou "A definir: menu do SIA 8" (no site, com aviso laranja). No SIA 8, isso vale para Água e Esgoto, gráfica, fechar o exercício anterior e todo o Fechamento. Complete com o caminho certo quando a documentação existir.

O passo **"Fechar o exercício anterior"** fica na fase Abertura, na aba Geral.

### Município sem Água e Esgoto

Na aba **Água e Esgoto** de cada controle há o botão **"Município não possui Água e Esgoto"**. Ao marcar:
- a aba fica como *não se aplica*, com os passos riscados, sem marcar nem anexar;
- os passos dela saem do progresso (no controle e na lista inicial) e das pendências do fechamento;
- basta concluir os outros módulos.

A marcação fica no histórico e pode ser desfeita. Um controle novo herda a marcação do controle anterior do mesmo município. Ao marcá-lo, o app lista o que está pendente, inclusive o Fechamento do controle do mesmo município no ano anterior.
