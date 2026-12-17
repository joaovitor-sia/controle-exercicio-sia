# Manual do usuário – Controle do Exercício (SIA 7 e SIA 8)

Este manual explica como usar o site **Controle do Exercício** no dia a dia: como criar o controle de um município e como preencher cada etapa até o fechamento, que termina com o livro da Dívida Ativa.

---

## 1. Acesso ao site

- **Endereço:** `http://192.168.1.128:8585`. Funciona em qualquer micro da rede interna, pelo navegador (Chrome ou Edge).
- **Login:** use o usuário e a senha que o administrador cadastrou para você. No primeiro acesso, troque a senha em **Minha senha**, no menu de cima.
- **Menu de cima:**

| Menu | Para que serve |
|---|---|
| **Municípios** | Lista de controles (tela inicial) |
| **Sugestões** | Enviar ideias de melhoria para o site |
| **Usuários** e **Backup** | Só para administradores |
| **Minha senha** | Trocar a sua senha |
| **Sair** | Encerrar a sessão (faça isso em micros compartilhados) |

> Cada ação que você faz no site fica registrada com o **seu nome, a data e a hora**. Por isso, não use o login de outra pessoa.

---

## 2. Tela inicial: lista de controles

A tela **Municípios** mostra todos os controles, um por **município + exercício** (ex.: *Bastos 2026*).

Para cada controle, aparecem:
- o **município**, com o **cliente/contato** logo abaixo, quando informado;
- o **exercício**;
- o **sistema** do município: **SIA 7** (etiqueta azul) ou **SIA 8** (etiqueta verde);
- a **situação**: *Não iniciado*, *Em Pré-Abertura*, *Em Abertura*, *Em Fechamento* ou *Concluído*. Ela indica a primeira fase que ainda tem passos pendentes;
- o andamento de cada fase: **Pré-Abertura**, **Abertura** e **Fechamento** (ex.: `5/22` = 5 de 22 passos feitos);
- a barra de **progresso total** e a **última movimentação**.

A etiqueta vermelha **⚠ saldo DA** indica que a conferência do saldo da Dívida Ativa tem diferença **sem justificativa** (veja a seção 5).

Para encontrar um controle, use o quadro **Filtrar**:
- **Município:** a lista filtra **enquanto você digita**, sem precisar de acento (ex.: "pompeia" encontra "Pompéia"). A tecla Esc limpa o campo.
- **Exercício**, **Sistema** (SIA 7 ou SIA 8) e **Situação:** escolha na lista.

Para **ordenar**, clique no título de uma coluna (ex.: *Situação* ou *Total*); clicando de novo, a ordem se inverte. Clique na linha de um controle para abri-lo.

Dentro do controle, as **abas** e **fases** concluídas ficam **verdes**, com ✔.

---

## 3. Como gerar um novo controle

> Antes de criar, **procure** o controle no filtro da tela inicial: ele pode já existir.

1. Na tela **Municípios**, clique no botão **+ Novo controle**, no canto superior direito. Abre uma janela.
2. Em **Município**, digite o nome. Se o município já existe no site, ele aparece na lista de sugestões: **escolha da lista** para não criar um nome duplicado (ex.: "Bastos" e "Bastoss").
3. Em **Exercício**, informe o ano (vem preenchido com o ano atual).
4. Em **Sistema do município**, escolha **SIA 7** ou **SIA 8**. A escolha é **obrigatória** e define o checklist: cada sistema tem os seus menus e passos. Se o município já tem controle, a janela lembra o sistema do último (ex.: *Último controle de Bastos (2026): SIA 7*), mas não escolhe por você.
5. Confira os avisos da janela:
   - **o município já tem controle nesse ano:** o botão de criar fica travado e aparece o link para **abrir o controle existente**;
   - **o município tem controles em outros anos:** aparecem links para abri-los, para você conferir se não é um deles;
   - **o nome é novo, mas parecido com um que já existe:** a janela pergunta *"Você quis dizer…"*. Clique no nome certo para usá-lo.
6. Clique em **Criar controle**.

O site cria o checklist completo do sistema escolhido, dividido em abas e fases, e abre o controle: **45 passos no SIA 7** e **44 no SIA 8**.

> **Escolheu o sistema errado?** Peça a um administrador para usar **Trocar o sistema do controle**, no fim da página do controle. Isso só é possível **antes de começar**, ou seja, sem nenhum passo feito, anexo ou anotação. O checklist é refeito com os passos do outro sistema; os dados do controle (cliente, exceções, saldo) continuam.

### Diferenças do checklist do SIA 8
- **Abrir o exercício:** Principal → 1.1 Entidade → aba Configurações.
- **Índice e UFM:** Principal → 1.11 Índices de Correção.
- **Reajuste:** uma janela só (Entidade → Reajustar Valores), na aba Geral, em vez de um reajuste por módulo.
- **Vencimentos e descontos:** centralizados em Principal → 1.10 Setores de Vencimento, filtrando o módulo.
- **Cálculo:** **simular → comparar → efetivar**. A simulação não lança nada; os débitos só entram ao efetivar.
- O que a documentação do SIA 8 ainda não cobre (Água e Esgoto, arquivos da gráfica, fechar o exercício anterior e todo o Fechamento) aparece com o aviso laranja **⚠ A definir: menu do SIA 8**. O passo continua valendo; só o caminho no sistema ainda não foi documentado.

### Completar ou corrigir um passo (administradores)
> **No momento, este recurso está desligado** e os blocos não aparecem na tela. Ele será ligado quando houver documentação atualizada dos sistemas (veja o guia de [Administração](ADMINISTRACAO.md#alterar-os-passos), opção `CONTROLE_EDITAR_PASSOS`). O mesmo vale para o bloco **Link do manual**.

Quando ligado: em qualquer passo, abra **Anexos e anotação ▾** e use o bloco **Caminho e orientação do passo**:
1. Preencha **Onde fica no sistema** (ex.: *Principal → 1. Cadastros → 1.1 Entidade → Fechar Exercício*) e ajuste a **Orientação**, se precisar.
2. Deixe marcado **Aplicar também nos controles em andamento** para corrigir o mesmo passo nos outros controles daquele sistema. Só os passos **ainda não feitos** mudam.
3. Clique em **Salvar no modelo**.

A correção vale para os **próximos controles** daquele sistema (SIA 7 ou SIA 8) e fica no histórico de cada controle alterado. Num passo "A definir", deixar o caminho vazio mantém o aviso. Para voltar ao texto original, basta digitá-lo de novo.

**O que já vem do controle do ano anterior** do mesmo município, quando existe:
- o **cliente/contato**;
- a marcação **"Município não possui Água e Esgoto"** (seção 9).

Não é possível criar dois controles para o mesmo município e exercício. Se aparecer o aviso *"Esse município já tem controle para esse exercício"*, procure o controle existente na lista.

---

## 4. Conhecendo a tela do controle

De cima para baixo, a tela tem:

1. **Cabeçalho:** município, exercício, a etiqueta do **sistema** (SIA 7 ou SIA 8), quem criou, a barra de progresso geral (ex.: *12 de 45 passos*) e o botão **Histórico**.
2. **Dados do controle:** cliente, exceções, erros e a conferência do saldo da Dívida Ativa (seção 5).
3. **Mostrar só pendentes:** marque para esconder os passos já concluídos.
4. **Abas por módulo:** cada aba mostra quantos passos já foram feitos (ex.: *Mobiliário 3/8*).

| Aba | O que tem |
|---|---|
| **Geral** | Passos comuns: decreto e índice, abrir o exercício, índice de correção, UFM/URM, confirmação do cliente, fechar o exercício anterior e todo o Fechamento (bancos, devedores, parcelamentos, backup, livro) |
| **Imobiliário** | Zoneamento, reajuste, vencimentos, descontos, projeção, comparativo, efetivação do IPTU e arquivo da gráfica |
| **Mobiliário** | Reajuste, vencimentos (com ISS Fixo e alvarás), descontos, projeção, comparativo, efetivação, gráfica e guias do ISSWeb |
| **Água e Esgoto** | Tarifas, vencimentos, descontos, conferência e arquivo da gráfica |
| **Diversos** | Vencimentos, descontos e reajuste das receitas diversas |

5. **Fases dentro de cada aba:** os passos ficam separados em **Pré-Abertura**, **Abertura** e **Fechamento**. Uma fase sem passos naquela aba não aparece.
6. **Anexos deste controle:** no fim da página, o botão para baixar todos os anexos em .zip (seção 8).

### Barra fixa e "Próximo pendente"
Ao rolar a página, a barra com as abas fica presa no topo, junto com o município e o progresso. O botão **Próximo pendente: nº N ▸** leva direto ao próximo passo a fazer, na ordem do processo, mesmo que ele esteja em outra aba. O passo fica destacado por alguns segundos.

Os avisos do site, como "dados salvos" ou "arquivo recusado", aparecem no **canto inferior direito** da tela. Os de sucesso somem sozinhos; os de erro ficam até você fechar no **×**.

### O número do passo
O número mostra a **ordem de execução no processo inteiro**, não a posição dentro da aba. Por isso, numa aba os números pulam (ex.: Mobiliário tem os passos 12, 13, 14, 15, 16, 25, 27 e 36). **Siga a ordem dos números**, passando de uma aba para outra quando for preciso.

### O que cada passo mostra
- **Título**, com a etiqueta **relatório** quando o passo gera um relatório ou arquivo que deve ser anexado.
- Em azul: **onde fica no sistema** do controle (menu e tela). Em laranja, **⚠ A definir**: o caminho ainda não foi documentado.
- Em cinza: **orientações** do passo.
- **📘 Manual deste passo**, quando um administrador cadastrou o link do manual ou tutorial (abre numa nova aba).
- Quando concluído: **✔ Feito por <nome> em <data e hora>**.
- O botão **Anexos e anotação ▾** abre a área de anexos e da anotação daquele passo.

---

## 5. Dados do controle (preencha logo no início)

O quadro **Dados do controle** fica no topo do controle. Ele vem aberto enquanto estiver vazio ou com alguma pendência; depois, clique no título para abrir ou fechar.

| Campo | O que colocar | Exemplo |
|---|---|---|
| **Cliente / contato** | Quem atende do lado da prefeitura | *Willian (Tributos), (18) 3333-0000* |
| **Exceções do exercício** | O que foge do padrão neste ano | *Usa IGPM; manteve o valor do ano anterior no Imobiliário, Mobiliário e Diversos* |
| **Erros encontrados** | Problemas no sistema durante o processo | *Erro ao gravar o índice do Imobiliário* |

### Conferência do saldo da Dívida Ativa
O saldo inicial da Dívida Ativa precisa **bater com o saldo final do ano anterior**.

1. Em **Saldo anterior**, informe o valor do relatório de consolidação até 31/12 do ano anterior.
2. Em **Saldo inicial**, informe o valor do relatório de saldo inicial da Dívida Ativa.
3. Digite os valores no formato brasileiro: `965.436,18`. O site calcula a **Diferença** enquanto você digita:
   - **verde**: o saldo confere;
   - **vermelho**: há diferença.
4. Se houver diferença, escreva a **Justificativa da diferença** (ex.: *cliente excluiu dívidas depois de gerar o 7.18.7*). Sem justificativa, o controle fica com o alerta **⚠ saldo DA** na tela inicial.
5. Clique em **Salvar dados do controle**.

Toda alteração nesses campos vai para o histórico, com o valor novo e o anterior.

---

## 6. Ordem de preenchimento

Siga as fases na ordem e, dentro delas, a **numeração dos passos**.

### 6.1 Pré-Abertura: antes de abrir o exercício
O objetivo é ter em mãos tudo o que a abertura precisa.
1. **Obter o decreto e o índice de correção** (aba Geral). **Anexe o decreto** e registre o índice na anotação (ex.: *IGPM 4,46, arredondar 2 casas*).
2. **Confirmar com o cliente as exceções do exercício** (aba Geral). Registre também em **Dados do controle → Exceções**.
3. **Verificar a vigência de alterações de zoneamento e características** (aba Imobiliário).

### 6.2 Abertura
1. **Aba Geral:** abrir o novo exercício **sem fechar o anterior**, cadastrar o índice de correção, cadastrar UFM e URM.
2. **Abas Imobiliário, Mobiliário e Água e Esgoto:** reajustar valores e tarifas, conferir vencimentos e descontos, projetar e **anexar os relatórios de comparação**.
3. **Aba Diversos:** conferir vencimentos e descontos.
4. **Aba Geral:** **obter a confirmação do cliente para efetivar** e anexar o e-mail ou a confirmação.
5. **Abas Imobiliário e Mobiliário:** efetivar os cálculos. Depois, exportar os arquivos para a gráfica (se houver), também em Água e Esgoto.
6. **Aba Geral:** **fechar o exercício anterior** (irreversível no sistema; veja a seção 7.4).
7. **Aba Diversos:** **reajustar as receitas diversas**. Isso só pode ser feito **depois** de fechar o exercício anterior.

### 6.3 Fechamento: inscrição em Dívida Ativa
Quase tudo fica na aba **Geral**, mais as guias do ISSWeb na aba **Mobiliário**.
1. Combinar a data de parada com os bancos (anexe o ofício ou e-mail).
2. Gerar a relação de devedores por receita (7.18.7).
3. Cancelar lançamentos indevidos ou prescritos.
4. Conferir e estornar parcelamentos em atraso.
5. Gerar as guias de movimento pendente do ISSWeb (aba Mobiliário).
6. Conferir o extrato bancário com o boletim de arrecadação (7.4.5).
7. Atualizar o SIA, inativar os usuários e fazer o backup da base (registre onde foi salvo).
8. Cadastrar e gerar o livro (inscrição em Dívida Ativa).
9. Gerar e salvar os relatórios de conferência para o **Tributos** e para a **Contabilidade**.
10. **Último passo, sempre:** consultar, imprimir e salvar o **livro da Dívida Ativa**.

---

## 7. Marcar e desmarcar passos

Clique no **quadrado à esquerda** do passo para marcá-lo como feito. O site registra quem fez e quando, e a tela volta na mesma aba.

### 7.1 Passos com a etiqueta "relatório"
O ideal é **anexar o relatório antes de marcar o passo**. Se você marcar sem nenhum anexo, o site pede uma **justificativa** (ex.: *município não usa gráfica*). Ela fica registrada no histórico.

### 7.2 Desmarcar um passo
Clique de novo no quadrado. O site pede o **motivo** (ex.: *marquei errado*), que fica no histórico. Sem motivo, o passo não é desmarcado.

### 7.3 Anotações do passo
São registros livres sobre o andamento do passo: onde o backup foi salvo, nº do ofício, o que o servidor informou.
1. Abra **Anexos e anotação ▾**.
2. Escreva no campo **Nova anotação**.
3. Clique em **Adicionar anotação**.

A anotação aparece na lista acima do campo, com **quem escreveu e quando**, e o campo volta em branco para a próxima. As anteriores **não são substituídas**: cada passo pode ter várias anotações, e o título do passo mostra quantas são (ex.: *2 anotações*).

Para corrigir uma anotação, exclua-a (só quem escreveu ou um administrador) e adicione a versão certa. O texto excluído continua guardado no histórico.

> A **anotação do passo** é diferente da **observação do anexo** (seção 8). A anotação fala do passo; a observação descreve um arquivo específico.

### 7.4 Fechar o exercício anterior (atenção redobrada)
O fechamento é **irreversível no sistema**. Ao marcar esse passo, o site:
1. pede para confirmar que o exercício **já foi fechado** no sistema;
2. se houver pendências, mostra a lista e pede uma segunda confirmação. A lista inclui:
   - os passos anteriores deste controle ainda não feitos;
   - os passos do **Fechamento do controle do ano anterior** do mesmo município, ainda não feitos (ex.: o livro de 2025 ao fechar no controle de 2026).

Se você confirmar mesmo com pendências, elas ficam registradas no histórico. O certo é **resolver as pendências antes**.

Desmarcar esse passo no site **não reabre** o exercício no sistema; só corrige o controle.

---

## 8. Anexos

### Anexar um arquivo
1. No passo, abra **Anexos e anotação ▾** e clique em **📎 Anexar arquivo**.
2. Na janela que abre:
   - escolha o(s) arquivo(s), até 100 MB por envio;
   - escreva a **Observação do anexo** (obrigatória): o que é o documento, de onde veio, a que se refere. Ex.: *Decreto municipal 45/2025 enviado pelo cliente por e-mail*.
3. Clique em **Anexar**.

> Por segurança, o site **não aceita** programas, scripts, atalhos e páginas web (.exe, .bat, .ps1, .js, .html, .lnk etc.), nem programas disfarçados com outra extensão. PDF, planilhas, documentos, imagens, TXT, arquivos da gráfica e dos bancos e .zip são aceitos. Se um dos arquivos enviados juntos for recusado, nenhum deles é anexado: retire o arquivo recusado e envie de novo.

Se enviar vários arquivos de uma vez, todos recebem a mesma observação.

### Ver, baixar e excluir
- Clique no nome do arquivo para **baixar**, ou em **abrir** para ver no navegador (só PDF, imagens e TXT; os outros tipos são sempre baixados).
- **Excluir:** só quem enviou ou um administrador. A exclusão fica no histórico, com a observação original.

### Baixar todos os anexos (.zip)
No fim da página do controle, clique em **⬇ Baixar todos os anexos (.zip)**. O arquivo vem:
- com pastas por **aba** e por **passo**;
- com o arquivo **"00 - Índice dos anexos.txt"**, que lista cada arquivo com o passo, quem enviou, a data e a observação.

Use-o para arquivar o processo ou enviar ao cliente.

---

## 9. Município sem Água e Esgoto

Se o município **não tem o serviço de Água e Esgoto** no sistema:
1. Abra a aba **Água e Esgoto**.
2. Clique em **Município não possui Água e Esgoto** e confirme.

A partir daí:
- a aba aparece como *não se aplica*, com os passos riscados;
- esses passos **saem do progresso** e das **pendências do fechamento**, e basta concluir os outros módulos;
- a marcação passa automaticamente para os controles dos próximos anos do município.

Para desfazer, use o botão **Desfazer: o município possui Água e Esgoto** na mesma aba. As duas ações ficam no histórico.

---

## 10. Histórico do controle

O botão **Histórico**, no topo do controle, lista tudo o que aconteceu, do mais recente para o mais antigo:
- **quando**, **quem**, a **ação** e o **detalhe** (o passo envolvido; clique para ir até ele);
- a **observação**: motivo de desmarcar, justificativa, texto da anotação, observação do anexo, pendências do fechamento, valores do saldo etc.

Use **Imprimir** para guardar uma cópia em papel ou PDF.

---

## 11. Sugestões de melhoria

Viu algo que pode melhorar no site? Use o menu **Sugestões**:
1. Preencha o **Título** e a **Descrição** (o que melhorar, onde fica no site e como ajudaria).
2. Se quiser, adicione até 5 **imagens**: pelo botão **🖼 Adicionar imagens** ou **colando um print com Ctrl+V** na descrição. Para tirar o print, use Win+Shift+S.
3. Clique em **Enviar sugestão**.

A sugestão começa como **Nova**. O administrador muda a situação (**Em análise**, **Planejada**, **Feita** ou **Recusada**) e pode responder; a resposta aparece embaixo da sua sugestão. Enquanto ela estiver como *Nova*, você mesmo pode excluí-la.

---

## 12. Dúvidas frequentes

**Marquei um passo errado. E agora?**
Clique de novo no quadrado e informe o motivo. O passo volta a ficar pendente, e a correção fica no histórico.

**Anexei o arquivo errado.**
Exclua o anexo (se foi você que enviou) e anexe o certo com a observação correta.

**Apareceu "Formulário expirado. Volte e tente de novo."**
A sessão foi renovada. Volte, atualize a página (F5) e repita a ação.

**Digitei o nome do município errado ao criar o controle.**
Peça a um administrador para corrigir em **Renomear o município**, no fim da página do controle. A correção vale para todos os exercícios do município e fica no histórico. Se o município certo já existir com outro controle, o nome não pode ser repetido: nesse caso o administrador exclui o controle errado (enquanto estiver vazio) e você cria de novo, escolhendo o nome da lista.

**O site não abre.**
Confira se você está na rede interna e se o endereço é `http://192.168.1.128:8585`. Se mesmo assim não abrir, avise o responsável pelo servidor.

**Os dados estão seguros?**
Sim. O site faz **backup automático todos os dias**. Mesmo assim, como os anexos podem ter dados de contribuintes, use o site apenas na rede interna e não compartilhe seu login.
