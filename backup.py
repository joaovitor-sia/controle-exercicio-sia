"""
Backup automático da pasta de dados (banco + anexos + imagens das sugestões + chave das sessões).

- Uma vez por dia, enquanto o app estiver rodando, gera um .zip com data e hora no nome.
- O banco é copiado com a API de backup do SQLite: a cópia sai consistente mesmo com o app em uso.
- Mantém só os backups dos últimos N dias (o mais recente nunca é apagado).
"""
import logging
import os
import sqlite3
import threading
import time
import zipfile
from datetime import datetime, timedelta

PREFIXO = "backup-controle-"
log = logging.getLogger("backup")


class Backup:
    def __init__(self, dados_dir, db_path, anexos_dir, destino, manter_dias=30, intervalo_min=30):
        self.dados_dir = dados_dir
        self.db_path = db_path
        self.anexos_dir = anexos_dir
        self.destino = destino
        self.manter_dias = max(1, int(manter_dias))
        self.intervalo = max(1, int(intervalo_min)) * 60
        self._lock = threading.Lock()
        self.ultimo_erro = None      # (quando, mensagem)
        self.ultimo_ok = None        # (quando, caminho)
        self._agendador = None

    # ------------------------------------------------------------ consulta
    def listar(self):
        """Backups existentes, do mais novo para o mais antigo: [(nome, tamanho, datetime)]."""
        if not os.path.isdir(self.destino):
            return []
        itens = []
        for nome in os.listdir(self.destino):
            if nome.startswith(PREFIXO) and nome.endswith(".zip"):
                caminho = os.path.join(self.destino, nome)
                itens.append((nome, os.path.getsize(caminho), self._data_do_nome(nome) or
                              datetime.fromtimestamp(os.path.getmtime(caminho))))
        return sorted(itens, key=lambda x: x[2], reverse=True)

    def caminho(self, nome):
        """Caminho de um backup pelo nome, só se for um backup desta pasta (evita ../)."""
        if os.path.basename(nome) != nome or not nome.startswith(PREFIXO) or not nome.endswith(".zip"):
            return None
        c = os.path.join(self.destino, nome)
        return c if os.path.isfile(c) else None

    def tem_backup_hoje(self):
        hoje = datetime.now().strftime("%Y-%m-%d")
        return any(n.startswith(PREFIXO + hoje) for n, _, _ in self.listar())

    @staticmethod
    def _data_do_nome(nome):
        try:
            return datetime.strptime(nome[len(PREFIXO):-4], "%Y-%m-%d_%H%M%S")
        except ValueError:
            return None

    # ------------------------------------------------------------ execução
    def fazer(self):
        """Gera um backup agora. Devolve o caminho do .zip. Levanta exceção se falhar."""
        with self._lock:
            try:
                os.makedirs(self.destino, exist_ok=True)
                agora = datetime.now()
                final = os.path.join(self.destino, f"{PREFIXO}{agora:%Y-%m-%d_%H%M%S}.zip")
                parcial = final + ".parcial"
                copia_db = final + ".db.tmp"

                # 1) cópia consistente do banco
                origem = sqlite3.connect(self.db_path)
                dest = sqlite3.connect(copia_db)
                try:
                    origem.backup(dest)
                finally:
                    dest.close()
                    origem.close()

                # 2) zip: banco (a cópia consistente) + todo o resto da pasta de dados
                #    (anexos, imagens das sugestões, chave das sessões...).
                nome_db = os.path.basename(self.db_path)
                destino_abs = os.path.abspath(self.destino)
                with zipfile.ZipFile(parcial, "w", zipfile.ZIP_DEFLATED) as zf:
                    zf.write(copia_db, f"dados/{nome_db}")
                    for raiz, pastas, arquivos in os.walk(self.dados_dir):
                        # não entra na pasta de backups, caso ela fique dentro da pasta de dados
                        pastas[:] = [p for p in pastas if os.path.abspath(os.path.join(raiz, p)) != destino_abs]
                        for arq in arquivos:
                            caminho = os.path.join(raiz, arq)
                            rel = os.path.relpath(caminho, self.dados_dir).replace(os.sep, "/")
                            if rel == nome_db or rel.startswith(nome_db + "-"):  # banco e -journal/-wal
                                continue
                            zf.write(caminho, f"dados/{rel}")
                    zf.writestr("LEIA-ME.txt", (
                        "Backup do Controle do Exercício (SIA)\r\n"
                        f"Gerado em {agora:%d/%m/%Y %H:%M:%S}\r\n\r\n"
                        "Para restaurar: pare o app, renomeie a pasta 'dados' atual (para guardar),\r\n"
                        "extraia a pasta 'dados' deste arquivo no lugar dela e inicie o app de novo.\r\n"
                    ).encode("utf-8-sig"))
                os.replace(parcial, final)
                os.remove(copia_db)
                self.limpar()
                self.ultimo_ok = (agora, final)
                self.ultimo_erro = None
                log.info("Backup gerado: %s", final)
                return final
            except Exception as e:  # registra para a tela de backup e repassa
                self.ultimo_erro = (datetime.now(), str(e))
                log.exception("Falha no backup")
                for resto in (locals().get("parcial"), locals().get("copia_db")):
                    if resto and os.path.exists(resto):
                        try:
                            os.remove(resto)
                        except OSError:
                            pass
                raise

    def limpar(self):
        """Apaga backups mais velhos que manter_dias, mantendo sempre o mais recente."""
        limite = datetime.now() - timedelta(days=self.manter_dias)
        for i, (nome, _tam, data) in enumerate(self.listar()):
            if i > 0 and data < limite:
                try:
                    os.remove(os.path.join(self.destino, nome))
                except OSError:
                    log.warning("Não foi possível apagar o backup antigo %s", nome)

    # ------------------------------------------------------------ agendamento
    def iniciar_agendador(self):
        """Confere a cada intervalo se já há backup do dia; se não houver, faz."""
        if self._agendador:
            return

        def laco():
            while True:
                try:
                    if not self.tem_backup_hoje():
                        self.fazer()
                except Exception:
                    pass  # já registrado em ultimo_erro; tenta de novo no próximo intervalo
                time.sleep(self.intervalo)

        self._agendador = threading.Thread(target=laco, name="backup-diario", daemon=True)
        self._agendador.start()
