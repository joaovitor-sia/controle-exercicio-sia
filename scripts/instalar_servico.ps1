#Requires -RunAsAdministrator
<#
  Instala o Controle do Exercício para iniciar sozinho quando o Windows ligar,
  mesmo sem ninguém fazer login, e para ser reiniciado automaticamente se cair.

  Como usar: clique com o botão direito no PowerShell > "Executar como administrador" e rode
      powershell -ExecutionPolicy Bypass -File "C:\Joao\DAWeb\controle-exercicio\scripts\instalar_servico.ps1"

  Para desfazer: scripts\remover_servico.ps1 (também como administrador).
#>
$ErrorActionPreference = 'Stop'
# Este script fica em scripts\; a pasta do app (iniciar.bat, .venv, logs) é a de cima.
$pasta = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$bat   = Join-Path $pasta 'iniciar.bat'
$logs  = Join-Path $pasta 'logs'
$log   = Join-Path $logs 'servico.log'
$nome  = 'Controle do Exercicio (SIA 7)'

if (-not (Test-Path $bat)) { throw "Não encontrei $bat" }
if (-not (Test-Path (Join-Path $pasta '.venv\Scripts\python.exe'))) {
    throw "O ambiente Python (.venv) ainda não existe. Rode o iniciar.bat uma vez com dois cliques antes de instalar."
}
New-Item -ItemType Directory -Force $logs | Out-Null

# O app já está aberto numa janela? Precisa fechar antes, senão a porta fica ocupada.
$emUso = Get-NetTCPConnection -LocalPort 8585 -State Listen -ErrorAction SilentlyContinue
if ($emUso) {
    $proc = Get-Process -Id $emUso[0].OwningProcess -ErrorAction SilentlyContinue
    Write-Host ""
    Write-Host "ATENÇÃO: a porta 8585 está em uso por '$($proc.ProcessName)' (PID $($proc.Id))." -ForegroundColor Yellow
    Write-Host "Feche a janela do iniciar.bat que está aberta e rode este script de novo." -ForegroundColor Yellow
    exit 1
}

# Ação: roda o iniciar.bat na pasta do app e grava a saída em logs\servico.log
$acao = New-ScheduledTaskAction -Execute 'cmd.exe' `
    -Argument "/c `"`"$bat`" >> `"$log`" 2>&1`"" -WorkingDirectory $pasta

# Quando: ao ligar o computador (30 s depois, para dar tempo da rede subir)
$gatilho = New-ScheduledTaskTrigger -AtStartup
$gatilho.Delay = 'PT30S'

# Como: sem limite de tempo, reinicia a cada 1 minuto se cair, nunca abre duas cópias
$config = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew

# Quem: conta de sistema do Windows (roda sem login e sem pedir senha)
$conta = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest

Register-ScheduledTask -TaskName $nome -Action $acao -Trigger $gatilho -Settings $config -Principal $conta `
    -Description 'Controle do Exercício (SIA 7) na porta 8585. Instalado por scripts\instalar_servico.ps1.' -Force | Out-Null

Start-ScheduledTask -TaskName $nome
Write-Host "Tarefa '$nome' instalada e iniciada. Conferindo..." -ForegroundColor Green

# Espera o app subir (até 30 s)
$ok = $false
foreach ($i in 1..30) {
    Start-Sleep -Seconds 1
    if (Get-NetTCPConnection -LocalPort 8585 -State Listen -ErrorAction SilentlyContinue) { $ok = $true; break }
}
if ($ok) {
    Write-Host "OK: o app está rodando em http://localhost:8585 e vai iniciar sozinho sempre que o computador ligar." -ForegroundColor Green
} else {
    Write-Host "O app não respondeu em 30 s. Veja o log: $log" -ForegroundColor Yellow
}
