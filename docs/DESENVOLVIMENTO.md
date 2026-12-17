# Desenvolvimento, versões e GitHub

[← Voltar ao README](../README.md)

## Estrutura do projeto

```
controle-exercicio-sia/
├── app.py                  ponto de entrada: inicia o servidor (python app.py)
├── iniciar.bat             roda o app.py (usado pela tarefa agendada; fica na raiz)
├── controle/               o site
│   ├── __init__.py             cria o app e carrega as partes abaixo
│   ├── config.py               variáveis CONTROLE_*, pastas de dados, backup automático
│   ├── banco.py                esquema, migrações de bancos antigos, conexão, histórico
│   ├── regras.py               regras do checklist (criar passos, pendências, Água e Esgoto)
│   ├── seguranca.py            login, CSRF, bloqueio de anexos e imagens perigosos
│   ├── formatos.py             datas, moeda e tamanhos (filtros das páginas)
│   ├── checklists.py           passos do SIA 7 e do SIA 8
│   ├── backup.py               backup diário (.zip) e limpeza dos antigos
│   ├── rotas/                  páginas, por assunto
│   │   ├── acesso.py               login, sair, primeiro acesso, minha senha
│   │   ├── controles.py            tela inicial, criar e abrir controle, dados, sistema, município
│   │   ├── passos.py               marcar, anotações, caminho/orientação, link do manual
│   │   ├── anexos.py               enviar, abrir, excluir, baixar tudo em .zip
│   │   ├── usuarios.py · sugestoes.py · backups.py · erros.py
│   ├── templates/              páginas HTML
│   └── static/                 CSS e ícone
├── scripts/
│   ├── instalar_servico.ps1    inicia sozinho com o Windows
│   ├── remover_servico.ps1     desfaz a inicialização automática
│   ├── gerar_manual_pdf.py     gera o PDF do manual
│   └── criar_dados_demo.py     cria dados fictícios para demonstração
├── docs/                   manual do usuário, guias e capturas de tela
├── tests/                  testes automáticos (pytest)
├── .github/                testes no GitHub Actions e modelos de pedidos
├── requirements.txt        dependências (versões fixas)
└── requirements-dev.txt    + ferramentas de teste
```

Ficam **só no servidor**, fora do Git (definido no `.gitignore`): `dados\`, `backup_dados\`, `logs\`, `.venv\` e as pastas de documentação de referência "Abertura e Fechamento do Exercício SIA 7" e "Abertura do Exercício SIA 8". Por isso, atualizar o código **nunca mexe nos dados**.

### Onde mexer
| Quero… | Arquivo |
|---|---|
| Mudar o nome, a ordem ou o caminho de um passo | `controle/checklists.py` |
| Mudar o texto ou o visual de uma página | `controle/templates/` e `controle/static/style.css` |
| Mudar o que acontece ao marcar um passo | `controle/rotas/passos.py` |
| Mudar a tela inicial ou a criação de controles | `controle/rotas/controles.py` |
| Aceitar ou recusar um tipo de anexo | `controle/seguranca.py` |
| Acrescentar uma coluna no banco | `controle/banco.py` (`SCHEMA` e `COLUNAS_NOVAS`, para bancos antigos) |
| Nova opção no `iniciar.bat` | `controle/config.py` |

Depois de qualquer mudança no código, rode os testes e reinicie a tarefa agendada. Mudanças só em `templates/` ou `static/` também pedem reinício (e Ctrl+F5 de cada pessoa, no caso do CSS).

## Versões

O código fica no repositório **privado** https://github.com/joaovitor-sia/controle-exercicio-sia (ramo `main`). Só quem foi convidado em *Settings → Collaborators* tem acesso.

Cada versão publicada recebe uma **tag** (`v1.0.0`, `v1.1.0`…) e fica descrita no [CHANGELOG](../CHANGELOG.md) e em *Releases* no GitHub. O número segue o versionamento semântico: correção (1.0.**1**), funcionalidade nova (1.**1**.0) ou mudança que exige ação de quem administra (**2**.0.0).

### Atualizar o servidor com a última versão
No servidor, no PowerShell, dentro da pasta do site:
```
cd C:\Joao\DAWeb\controle-exercicio
git pull
```
Depois **reinicie o app** (veja [Instalação](INSTALACAO.md#deixar-rodando-sempre-inicia-com-o-windows)) e peça um **Ctrl+F5** a cada pessoa.
Se a versão nova trouxer pacotes novos no `requirements.txt`, antes de reiniciar rode:
```
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Para voltar a uma versão anterior: `git checkout v1.0.0`. Para voltar à mais recente: `git checkout main`. Depois de cada troca, reinicie o app.

### Publicar uma alteração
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

Para lançar uma versão: mova o que está em **Não lançado** para uma seção com o número e a data, faça o commit e crie a tag (`git tag -a v1.1.0 -m "Versão 1.1.0"` e `git push --follow-tags`). Depois crie a *Release* no GitHub a partir da tag.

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
Depois siga a [Instalação](INSTALACAO.md) a partir do passo 3. O banco começa vazio: para levar os dados, copie a pasta `dados\` do servidor antigo, com o app parado, ou restaure um backup.

## Testes automáticos

Os testes ficam em `tests/` e usam um **banco vazio e temporário**, criado e apagado a cada execução. Eles nunca tocam a pasta `dados\` real. Para rodar:
```
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```
O primeiro comando só é necessário uma vez. A cada envio ao GitHub, os mesmos testes rodam sozinhos no **GitHub Actions**: o resultado aparece como ✔ ou ✖ ao lado da versão e no selo do README.

## Dados de demonstração

Para experimentar uma mudança ou mostrar o site sem usar dados reais, crie uma pasta só com municípios e pessoas fictícios e abra o site nela, numa porta separada:
```
.venv\Scripts\python.exe scripts\criar_dados_demo.py C:\Temp\demo-controle
set CONTROLE_DADOS=C:\Temp\demo-controle
set CONTROLE_BACKUP=C:\Temp\demo-controle\backups
set CONTROLE_PORTA=8686
.venv\Scripts\python.exe app.py
```
(Os `set` são do Prompt de Comando; no PowerShell use `$env:CONTROLE_DADOS = "C:\Temp\demo-controle"` etc.) Abra `http://localhost:8686` e entre com o usuário `demo`; a senha é a do parâmetro `--senha` do script (veja o início do arquivo). O script se recusa a usar a pasta `dados\` real ou uma pasta que já tenha banco. As capturas de tela de `docs/imagens/` foram feitas com esses dados.

## Manual do usuário

O manual fica em [`MANUAL_DO_USUARIO.md`](MANUAL_DO_USUARIO.md). Depois de editá-lo, gere o PDF de novo, que fica em `docs/`:
```
.venv\Scripts\python.exe scripts\gerar_manual_pdf.py
```
