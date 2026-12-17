"""
Inicia o Controle do Exercício (SIA 7 e SIA 8).

    python app.py

É o que o iniciar.bat roda (e, por ele, a tarefa agendada "Controle do Exercicio (SIA 7)").
O site em si fica no pacote controle/.
"""
import os

from controle import app
from controle.config import BACKUP_DIAS, BACKUP_DIR, backup

if __name__ == "__main__":
    porta = int(os.environ.get("CONTROLE_PORTA", "8585"))
    try:
        try:
            from waitress import serve
        except ImportError:
            serve = None
        print(f"Controle do Exercício rodando em http://0.0.0.0:{porta}  (Ctrl+C para parar)")
        print(f"Backup automático diário em: {os.path.abspath(BACKUP_DIR)} (guarda {BACKUP_DIAS} dias)")
        backup.iniciar_agendador()
        if serve:
            serve(app, host="0.0.0.0", port=porta, threads=8)
        else:
            app.run(host="0.0.0.0", port=porta)
    except OSError as e:
        print(f"\nNão foi possível usar a porta {porta}: ela já está em uso por outro programa ({e}).")
        print("Troque o número em CONTROLE_PORTA no iniciar.bat e rode de novo.")
        input("Pressione Enter para sair...")
