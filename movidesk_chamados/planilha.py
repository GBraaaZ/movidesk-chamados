from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook

COLUNAS = ("destinatario", "assunto", "mensagem", "categoria", "urgencia")
URGENCIAS = {"baixa": "Baixa", "media": "Média", "média": "Média", "alta": "Alta", "urgente": "Urgente"}


class PlanilhaInvalida(ValueError):
    pass


@dataclass(frozen=True)
class Chamado:
    linha: int
    destinatario: str
    assunto: str
    mensagem: str
    categoria: str
    urgencia: str

    @property
    def chave(self) -> str:
        return f"{self.destinatario}|{self.assunto}"


def ler(caminho: Path) -> list[Chamado]:
    linhas = load_workbook(caminho, read_only=True, data_only=True).active.iter_rows(values_only=True)
    cabecalho = [str(celula or "").strip().lower() for celula in next(linhas, ())]
    ausentes = [coluna for coluna in COLUNAS if coluna not in cabecalho]
    if ausentes:
        raise PlanilhaInvalida("Colunas ausentes: " + ", ".join(ausentes))
    chamados = []
    for numero, valores in enumerate(linhas, start=2):
        registro = {coluna: str(valores[cabecalho.index(coluna)] or "").strip() for coluna in COLUNAS}
        if not any(registro.values()):
            continue
        urgencia = URGENCIAS.get(registro["urgencia"].lower())
        if not registro["destinatario"] or not registro["assunto"] or urgencia is None:
            raise PlanilhaInvalida(f"Linha {numero}: destinatário, assunto ou urgência inválidos")
        chamados.append(
            Chamado(numero, registro["destinatario"], registro["assunto"], registro["mensagem"], registro["categoria"], urgencia)
        )
    return chamados
