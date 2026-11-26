import time
from dataclasses import dataclass


@dataclass
class Resumo:
    enviados: int = 0
    atualizados: int = 0
    pendentes: int = 0
    ignorados: int = 0


def processar(chamados, correio, movidesk, progresso, tentativas=5, intervalo=10, esperar=time.sleep) -> Resumo:
    resumo = Resumo()
    for chamado in chamados:
        etapa = progresso.etapa(chamado.chave)
        if etapa["atualizado"]:
            resumo.ignorados += 1
            continue
        if not etapa["email"]:
            correio.enviar(chamado.destinatario, chamado.assunto, chamado.mensagem)
            etapa["email"] = True
            progresso.salvar()
            resumo.enviados += 1
        for tentativa in range(tentativas):
            etapa["chamado"] = etapa["chamado"] or movidesk.buscar(chamado.assunto)
            if etapa["chamado"] or tentativa == tentativas - 1:
                break
            esperar(intervalo)
        if not etapa["chamado"]:
            progresso.salvar()
            resumo.pendentes += 1
            continue
        movidesk.atualizar(etapa["chamado"], chamado.categoria, chamado.urgencia)
        etapa["atualizado"] = True
        progresso.salvar()
        resumo.atualizados += 1
    return resumo
