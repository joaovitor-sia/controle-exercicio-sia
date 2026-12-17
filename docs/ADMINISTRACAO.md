# Administração: dados, backup, usuários e passos

[← Voltar ao README](../README.md)

## Onde ficam os dados

Tudo fica na pasta **`dados`**, que nunca vai para o GitHub:
- `controle.db` – banco SQLite (usuários, controles, passos, histórico)
- `anexos\` – arquivos anexados, um subdiretório por controle
- `sugestoes\` – imagens enviadas nas sugestões, um subdiretório por sugestão
- `chave_secreta.txt` – chave das sessões de login (não compartilhe)

Os anexos podem ter dados de contribuintes. Por isso, deixe a pasta acessível só ao servidor e use o app apenas na rede interna, sem expor a porta para a internet.

## Backup

**Backup automático:** enquanto o app estiver rodando, ele gera um backup por dia, um `.zip` com o banco, os anexos e a chave. Os backups vão para a pasta `backups` ou para a pasta definida em `CONTROLE_BACKUP`, e ficam guardados por `CONTROLE_BACKUP_DIAS` dias. O banco é copiado de forma consistente mesmo com o app em uso. Administradores acompanham, geram e baixam os backups no menu **Backup**.

Como o backup padrão fica no mesmo disco, o ideal é apontar `CONTROLE_BACKUP` para outro disco ou uma pasta de rede no `iniciar.bat`.

**Restaurar:** pare o app, renomeie a pasta `dados` atual (para guardar), extraia a pasta `dados` do `.zip` escolhido no lugar dela e inicie o app de novo.

## Usuários e permissões

- **Usuário:** cria controles, marca e desmarca passos, anexa arquivos, escreve anotações e exclui os próprios anexos.
- **Administrador:** tudo isso, mais cadastrar, desativar e redefinir senha de usuários, renomear município, trocar o sistema de um controle não iniciado, excluir anexos de qualquer pessoa e excluir um controle inteiro.
- Usuários não são apagados, só **desativados**. Assim o histórico continua mostrando quem fez cada passo.

## Alterar os passos

Os passos ficam em **`controle/checklists.py`**, numa lista por sistema: **`PASSOS`** (SIA 7) e **`PASSOS_SIA8`** (SIA 8). A lista usada vem do sistema escolhido ao criar o controle; controles criados antes dessa opção são do SIA 7. Cada linha tem: fase, módulo (aba), item, onde no sistema, observação e se gera relatório (`True`/`False`). As alterações valem só para os controles criados **depois** da mudança.

**Pelo site, sem mexer no código** (recurso **desligado por enquanto**, até haver documentação atualizada): para ligar, troque `set CONTROLE_EDITAR_PASSOS=0` para `1` no `iniciar.bat` e reinicie a tarefa. Isso mostra, para administradores, os blocos "Caminho e orientação do passo" e "Link do manual" na página do controle. Com o recurso ligado, o administrador pode corrigir o caminho ("onde") e a orientação de qualquer passo, em *Anexos e anotação → Caminho e orientação do passo*. A correção fica na tabela `modelo_passos` do banco, por sistema. Ela vale para os próximos controles e, se marcado, também para os passos ainda não feitos dos controles em andamento. Ela tem prioridade sobre o texto de `controle/checklists.py`. O nome, a ordem, a fase e o módulo dos passos continuam só no código.

O administrador também pode **trocar o sistema** de um controle ainda não iniciado (sem passo feito, anexo ou anotação): o checklist é refeito com o modelo do outro sistema.

Os links de manual (📘) também são separados por sistema: um link cadastrado num controle do SIA 8 aparece só nos controles do SIA 8.

Regras conferidas ao iniciar o app (ele não sobe se forem quebradas) e também pelos testes:
- os passos ficam agrupados na ordem das fases: Pré-Abertura, Abertura, Fechamento;
- o módulo de cada passo é um destes: Geral, Imobiliário, Mobiliário, Água e Esgoto, Diversos;
- o último passo do Fechamento é sempre o livro da Dívida Ativa.

A ordem da lista é a ordem de execução: por isso, dentro de uma aba, os números dos passos aparecem salteados. Os passos ainda sem caminho documentado têm o menu "A definir: menu do SIA 7" ou "A definir: menu do SIA 8" (no site, com aviso laranja). No SIA 8, isso vale para Água e Esgoto, gráfica, fechar o exercício anterior e todo o Fechamento. Complete com o caminho certo quando a documentação existir.

O passo **"Fechar o exercício anterior"** fica na fase Abertura, na aba Geral.

## Município sem Água e Esgoto

Na aba **Água e Esgoto** de cada controle há o botão **"Município não possui Água e Esgoto"**. Ao marcar:
- a aba fica como *não se aplica*, com os passos riscados, sem marcar nem anexar;
- os passos dela saem do progresso (no controle e na lista inicial) e das pendências do fechamento;
- basta concluir os outros módulos.

A marcação fica no histórico e pode ser desfeita. Um controle novo herda a marcação do controle anterior do mesmo município. Ao marcá-lo, o app lista o que está pendente, inclusive o Fechamento do controle do mesmo município no ano anterior.
