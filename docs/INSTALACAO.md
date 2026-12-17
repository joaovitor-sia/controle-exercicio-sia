# Instalação e configuração

[← Voltar ao README](../README.md)

## Instalação (Windows, num servidor ou micro da rede)

1. Instale o **Python 3.10 ou mais novo** (python.org). Na instalação, marque **"Add python.exe to PATH"**.
2. Baixe o projeto (veja [Instalar numa máquina nova](DESENVOLVIMENTO.md#instalar-numa-máquina-nova-a-partir-do-github)) ou copie a pasta para o servidor, por exemplo `C:\ControleExercicio`.
3. Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala o necessário, o que leva cerca de 1 minuto.
4. No próprio servidor, abra `http://localhost:8585`. Na primeira vez aparece a tela **Primeiro acesso**, onde você cria o administrador.
5. Nos outros micros, acesse `http://IP-DO-SERVIDOR:8585`. Para descobrir o IP, rode `ipconfig` no servidor. Hoje o servidor do setor usa o IP fixo `192.168.1.128`.

Se os outros micros não conseguirem acessar, libere a porta no firewall do servidor (prompt como administrador):

```
netsh advfirewall firewall add rule name="Controle Exercicio" dir=in action=allow protocol=TCP localport=8585
```

## Deixar rodando sempre (inicia com o Windows)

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

## Linux (opcional)

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

## Configurações (variáveis de ambiente, opcionais)

As do servidor ficam definidas no `iniciar.bat`.

| Variável | Padrão | Para que serve |
|---|---|---|
| `CONTROLE_PORTA` | 8585 | Porta do servidor (a 8080 fica para o JBoss) |
| `CONTROLE_DADOS` | pasta `dados` ao lado do app | Onde ficam o banco e os anexos |
| `CONTROLE_TAMANHO_MAX_MB` | 100 | Tamanho máximo por envio de anexos |
| `CONTROLE_BACKUP` | pasta `backups` ao lado do app | Onde ficam os backups automáticos (de preferência outro disco ou pasta de rede) |
| `CONTROLE_BACKUP_DIAS` | 30 | Quantos dias de backup guardar |
| `CONTROLE_EDITAR_PASSOS` | 0 | `1` mostra aos administradores a edição do caminho/orientação e do link do manual dos passos |

Depois de mudar uma variável no `iniciar.bat`, reinicie a tarefa (comando acima).
