from pathlib import Path

from openpyxl import Workbook

LINHAS = [
    ("destinatario", "assunto", "mensagem", "categoria", "urgencia"),
    ("suporte@exemplo.com.br", "Relatório mensal não abre - Transportes Aurora", "O relatório de março retorna erro ao abrir.", "Relatórios", "alta"),
    ("suporte@exemplo.com.br", "Novo usuário - Logística Serra Azul", "Solicito a criação de um usuário para o setor fiscal.", "Acessos", "baixa"),
    ("suporte@exemplo.com.br", "Painel sem dados - Frota Boa Viagem", "O painel de consumo está vazio desde ontem.", "Painéis", "urgente"),
    ("suporte@exemplo.com.br", "Dúvida sobre exportação - Rota Norte", "Como exportar os eventos em CSV?", "Dúvidas", "media"),
]


def gerar(destino: Path) -> None:
    pasta = Workbook()
    aba = pasta.active
    aba.title = "chamados"
    for linha in LINHAS:
        aba.append(linha)
    pasta.save(destino)


if __name__ == "__main__":
    gerar(Path(__file__).with_name("chamados.xlsx"))
