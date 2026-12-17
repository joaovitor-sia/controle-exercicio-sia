#Requires -RunAsAdministrator
<#
  Para o Controle do Exercício e remove a inicialização automática criada por instalar_servico.ps1.
  Não apaga nada da pasta do app (dados, backups e logs continuam).

  Como usar (PowerShell como administrador):
      powershell -ExecutionPolicy Bypass -File "C:\Joao\DAWeb\controle-exercicio\scripts\remover_servico.ps1"
#>
$ErrorActionPreference = 'Stop'
# Este script fica em scripts\; a pasta do app é a de cima.
$pasta = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$nome  = 'Controle do Exercicio (SIA 7)'

$tarefa = Get-ScheduledTask -TaskName $nome -ErrorAction SilentlyContinue
if (-not $tarefa) { Write-Host "A tarefa '$nome' não está instalada."; exit 0 }

Stop-ScheduledTask -TaskName $nome -ErrorAction SilentlyContinue

# Encerrar a tarefa pode não fechar o Python que ela abriu: encerra o processo que escuta na porta 8585
# (e o python.exe do .venv que o iniciou, se for o caso).
Start-Sleep -Seconds 2
foreach ($c in @(Get-NetTCPConnection -LocalPort 8585 -State Listen -ErrorAction SilentlyContinue)) {
    $p = Get-CimInstance Win32_Process -Filter "ProcessId = $($c.OwningProcess)"
    if ($p -and $p.Name -eq 'python.exe') {
        $pai = Get-CimInstance Win32_Process -Filter "ProcessId = $($p.ParentProcessId)" -ErrorAction SilentlyContinue
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        Write-Host "App encerrado (PID $($p.ProcessId))."
        if ($pai -and $pai.Name -eq 'python.exe') { Stop-Process -Id $pai.ProcessId -Force -ErrorAction SilentlyContinue }
    } elseif ($p) {
        Write-Host "A porta 8585 está com outro programa ($($p.Name)); não encerrei." -ForegroundColor Yellow
    }
}

Unregister-ScheduledTask -TaskName $nome -Confirm:$false
Write-Host "Inicialização automática removida. Para usar de novo manualmente, dê dois cliques no iniciar.bat." -ForegroundColor Green
