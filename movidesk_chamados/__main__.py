import argparse
import os
from pathlib import Path

from .fluxo import processar
from .planilha import PlanilhaInvalida, ler
from .servicos import Correio, Movidesk, Progresso, Smtp

VARIAVEIS = ("MOVIDESK_TOKEN", "SMTP_SERVIDOR", "SMTP_PORTA", "SMTP_USUARIO", "SMTP_SENHA", "SMTP_REMETENTE")


def principal() -> int:
    argumentos = argparse.ArgumentParser(prog="movidesk_chamados", description="Abre chamados por e-mail e classifica pela API do Movidesk.")
    argumentos.add_argument("planilha", type=Path)
    argumentos.add_argument("--progresso", type=Path, default=Path("progresso.json"))
    argumentos.add_argument("--simular", action="store_true", help="mostra o que seria feito, sem enviar nada")
    opcoes = argumentos.parse_args()
    try:
        chamados = ler(opcoes.planilha)
    except PlanilhaInvalida as erro:
        print(erro)
        return 2
    if opcoes.simular:
        for chamado in chamados:
            print(f"linha {chamado.linha}: {chamado.destinatario} | {chamado.assunto} | {chamado.categoria} | {chamado.urgencia}")
        print(f"{len(chamados)} chamados seriam processados")
        return 0
    ausentes = [nome for nome in VARIAVEIS if not os.environ.get(nome)]
    if ausentes:
        print("Variáveis de ambiente ausentes: " + ", ".join(ausentes))
        return 2
    smtp = Smtp(
        os.environ["SMTP_SERVIDOR"],
        int(os.environ["SMTP_PORTA"]),
        os.environ["SMTP_USUARIO"],
        os.environ["SMTP_SENHA"],
        os.environ["SMTP_REMETENTE"],
    )
    resumo = processar(chamados, Correio(smtp), Movidesk(os.environ["MOVIDESK_TOKEN"]), Progresso(opcoes.progresso))
    print(f"enviados {resumo.enviados} | atualizados {resumo.atualizados} | pendentes {resumo.pendentes} | já feitos {resumo.ignorados}")
    return 1 if resumo.pendentes else 0


if __name__ == "__main__":
    raise SystemExit(principal())
