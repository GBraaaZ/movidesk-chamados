import json

import pytest
import responses
from openpyxl import Workbook

from movidesk_chamados.fluxo import processar
from movidesk_chamados.planilha import PlanilhaInvalida, ler
from movidesk_chamados.servicos import API, Correio, Movidesk, Progresso, Smtp


class ServidorFalso:
    enviados = []

    def __init__(self, servidor, porta, timeout):
        self.passos = []

    def __enter__(self):
        return self

    def __exit__(self, *erro):
        return False

    def starttls(self):
        self.passos.append("tls")

    def login(self, usuario, senha):
        self.passos.append("login")

    def send_message(self, email):
        assert self.passos == ["tls", "login"]
        ServidorFalso.enviados.append(email)


@pytest.fixture
def planilha(tmp_path):
    def criar(*linhas):
        pasta = Workbook()
        pasta.active.append(("Destinatario", "Assunto", "Mensagem", "Categoria", "Urgencia"))
        for linha in linhas:
            pasta.active.append(linha)
        caminho = tmp_path / "chamados.xlsx"
        pasta.save(caminho)
        return caminho

    return criar


@pytest.fixture
def servicos(tmp_path):
    ServidorFalso.enviados = []
    smtp = Smtp("smtp.exemplo.com.br", 587, "robo", "segredo", "robo@exemplo.com.br")
    return Correio(smtp, ServidorFalso), Movidesk("token-de-teste"), Progresso(tmp_path / "progresso.json")


def test_planilha_normaliza_urgencia_e_ignora_linha_vazia(planilha):
    chamados = ler(planilha(("a@exemplo.com.br", "Assunto A", "Texto", "Acessos", "MEDIA"), (None, None, None, None, None)))
    assert [(chamado.linha, chamado.urgencia) for chamado in chamados] == [(2, "Média")]


def test_planilha_recusa_urgencia_desconhecida(planilha):
    with pytest.raises(PlanilhaInvalida, match="Linha 2"):
        ler(planilha(("a@exemplo.com.br", "Assunto A", "Texto", "Acessos", "imediata")))


@responses.activate
def test_envia_email_encontra_o_chamado_e_classifica(planilha, servicos):
    correio, movidesk, progresso = servicos
    responses.get(API, json=[{"id": 4012, "subject": "Painel sem dados - O'Brien"}])
    responses.patch(API, json={})
    chamados = ler(planilha(("suporte@exemplo.com.br", "Painel sem dados - O'Brien", "Vazio desde ontem.", "Painéis", "urgente")))

    resumo = processar(chamados, correio, movidesk, progresso, esperar=lambda segundos: None)

    assert (resumo.enviados, resumo.atualizados, resumo.pendentes) == (1, 1, 0)
    assert ServidorFalso.enviados[0]["Subject"] == "Painel sem dados - O'Brien"
    busca, atualizacao = responses.calls
    assert busca.request.params["$filter"] == "subject eq 'Painel sem dados - O''Brien'"
    assert atualizacao.request.params == {"token": "token-de-teste", "id": "4012"}
    assert json.loads(atualizacao.request.body) == {"category": "Painéis", "urgency": "Urgente"}


@responses.activate
def test_segunda_execucao_nao_repete_o_que_ja_foi_feito(planilha, servicos, tmp_path):
    correio, movidesk, progresso = servicos
    responses.get(API, json=[{"id": 7, "subject": "Assunto A"}])
    responses.patch(API, json={})
    chamados = ler(planilha(("a@exemplo.com.br", "Assunto A", "Texto", "Acessos", "baixa")))
    processar(chamados, correio, movidesk, progresso, esperar=lambda segundos: None)

    resumo = processar(chamados, correio, movidesk, Progresso(tmp_path / "progresso.json"), esperar=lambda segundos: None)

    assert (resumo.enviados, resumo.atualizados, resumo.ignorados) == (0, 0, 1)
    assert len(ServidorFalso.enviados) == 1 and len(responses.calls) == 2


@responses.activate
def test_chamado_ainda_nao_criado_fica_pendente_e_e_retomado_sem_novo_email(planilha, servicos):
    correio, movidesk, progresso = servicos
    responses.get(API, json=[])
    responses.get(API, json=[])
    responses.get(API, json=[{"id": 99, "subject": "Assunto A"}])
    responses.patch(API, json={})
    chamados = ler(planilha(("a@exemplo.com.br", "Assunto A", "Texto", "Acessos", "alta")))
    esperas = []

    primeira = processar(chamados, correio, movidesk, progresso, tentativas=2, intervalo=10, esperar=esperas.append)
    segunda = processar(chamados, correio, movidesk, progresso, tentativas=2, intervalo=10, esperar=esperas.append)

    assert (primeira.enviados, primeira.pendentes, esperas) == (1, 1, [10])
    assert (segunda.enviados, segunda.atualizados) == (0, 1)
    assert len(ServidorFalso.enviados) == 1
