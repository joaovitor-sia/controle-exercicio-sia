@echo off
REM Inicia o Controle do Exercicio (SIA 7) na rede.
REM Na primeira execucao cria o ambiente Python e instala as dependencias.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Criando ambiente Python...
    python -m venv .venv || goto erro
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erro
)

REM Porta do app (a 8080 fica livre para o JBoss). Para trocar, altere o numero abaixo.
set CONTROLE_PORTA=8585

REM Backup automatico diario: pasta onde ficam os .zip.
REM Recomendado no futuro: outro disco ou pasta de rede (ex.: \\SERVIDOR\Backups\ControleExercicio).
set CONTROLE_BACKUP=C:\Joao\DAWeb\controle-exercicio\backup_dados
set CONTROLE_BACKUP_DIAS=30

REM Edicao do caminho/orientacao e do link do manual dos passos (administradores).
REM Desligada (0) ate haver documentacao atualizada. Para ligar, troque para 1 e reinicie o servico.
set CONTROLE_EDITAR_PASSOS=0

REM Mostra/grava as mensagens na hora (importante quando roda como servico, com log em logs\servico.log)
set PYTHONUNBUFFERED=1
echo.
echo [%date% %time%] Iniciando o Controle do Exercicio...
".venv\Scripts\python.exe" app.py
goto fim

:erro
echo.
echo Nao foi possivel preparar o ambiente. Verifique se o Python 3.10+ esta instalado
echo e marcado "Add python.exe to PATH" na instalacao.
pause

:fim
