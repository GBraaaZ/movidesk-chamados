import json
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path

import requests

API = "https://api.movidesk.com/public/v1/tickets"


@dataclass(frozen=True)
class Smtp:
    servidor: str
    porta: int
    usuario: str
    senha: str
    remetente: str


class Correio:
    def __init__(self, smtp: Smtp, conexao=smtplib.SMTP):
        self.smtp = smtp
        self.conexao = conexao

    def enviar(self, destinatario: str, assunto: str, mensagem: str) -> None:
        email = EmailMessage()
        email["From"] = self.smtp.remetente
        email["To"] = destinatario
        email["Subject"] = assunto
        email.set_content(mensagem)
        with self.conexao(self.smtp.servidor, self.smtp.porta, timeout=30) as servidor:
            servidor.starttls()
            servidor.login(self.smtp.usuario, self.smtp.senha)
            servidor.send_message(email)


class Movidesk:
    def __init__(self, token: str, sessao: requests.Session | None = None):
        self.token = token
        self.sessao = sessao or requests.Session()

    def buscar(self, assunto: str) -> int | None:
        filtro = "subject eq '{}'".format(assunto.replace("'", "''"))
        parametros = {"token": self.token, "$select": "id,subject", "$filter": filtro, "$orderby": "id desc", "$top": 1}
        resposta = self.sessao.get(API, params=parametros, timeout=30)
        resposta.raise_for_status()
        encontrados = resposta.json()
        return encontrados[0]["id"] if encontrados else None

    def atualizar(self, chamado: int, categoria: str, urgencia: str) -> None:
        resposta = self.sessao.patch(
            API,
            params={"token": self.token, "id": chamado},
            json={"category": categoria, "urgency": urgencia},
            timeout=30,
        )
        resposta.raise_for_status()


class Progresso:
    def __init__(self, caminho: Path):
        self.caminho = caminho
        self.dados = json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}

    def etapa(self, chave: str) -> dict:
        return self.dados.setdefault(chave, {"email": False, "chamado": None, "atualizado": False})

    def salvar(self) -> None:
        temporario = self.caminho.with_suffix(".tmp")
        temporario.write_text(json.dumps(self.dados, ensure_ascii=False, indent=2), encoding="utf-8")
        temporario.replace(self.caminho)
