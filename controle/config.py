"""Configuração lida das variáveis de ambiente (definidas no iniciar.bat) e pastas de dados."""
import os

from .backup import Backup

# Pasta do projeto (onde ficam o iniciar.bat e a pasta dados), um nível acima deste pacote.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS_DIR = os.environ.get("CONTROLE_DADOS", os.path.join(BASE_DIR, "dados"))
DB_PATH = os.path.join(DADOS_DIR, "controle.db")
ANEXOS_DIR = os.path.join(DADOS_DIR, "anexos")
CHAVE_PATH = os.path.join(DADOS_DIR, "chave_secreta.txt")
SUGESTOES_DIR = os.path.join(DADOS_DIR, "sugestoes")
TAMANHO_MAX_MB = int(os.environ.get("CONTROLE_TAMANHO_MAX_MB", "100"))
# Backup automático: pasta de destino (de preferência outro disco ou pasta de rede) e dias guardados.
BACKUP_DIR = os.environ.get("CONTROLE_BACKUP", os.path.join(os.path.dirname(DADOS_DIR), "backups"))
BACKUP_DIAS = int(os.environ.get("CONTROLE_BACKUP_DIAS", "30"))
# Blocos de administrador "Caminho e orientação do passo" e "Link do manual" na página do controle.
# Ficam escondidos até haver documentação atualizada; ligue com CONTROLE_EDITAR_PASSOS=1 (iniciar.bat).
# As rotas continuam funcionando, e links de manual já cadastrados continuam aparecendo nos passos.
# O valor fica em app.config["EDITAR_PASSOS"].
EDITAR_PASSOS = os.environ.get("CONTROLE_EDITAR_PASSOS", "0") == "1"

# Tamanho máximo dos textos livres (observação, anotação, motivo, justificativa...).
TAMANHO_MAX_OBS = 2000

os.makedirs(ANEXOS_DIR, exist_ok=True)
os.makedirs(SUGESTOES_DIR, exist_ok=True)

backup = Backup(DADOS_DIR, DB_PATH, ANEXOS_DIR, BACKUP_DIR, BACKUP_DIAS)
