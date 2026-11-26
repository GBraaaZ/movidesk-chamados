# movidesk-chamados

Abre chamados no Movidesk a partir de uma planilha e já deixa cada um classificado.

Para cada linha da planilha, o programa:

1. envia o e-mail para a caixa de suporte, que é o que cria o chamado no Movidesk;
2. procura o chamado criado pelo assunto, pela API;
3. grava a categoria e a urgência do chamado com um `PATCH`.

Cada etapa concluída fica registrada em `progresso.json`. Se a execução parar no meio,
rodar de novo continua de onde parou, sem mandar e-mail repetido.

## Como usar

```bash
python -m venv .venv
.venv\Scripts\activate          # no Linux e no macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Ver o que seria feito, sem enviar nada:

```bash
python -m movidesk_chamados exemplos/chamados.xlsx --simular
```

Para executar de verdade, informe as variáveis de ambiente listadas em `.env.example` e rode:

```bash
python -m movidesk_chamados exemplos/chamados.xlsx
```

O código de saída é `0` quando tudo foi concluído, `1` quando algum chamado ainda não
apareceu na API e `2` quando a planilha ou a configuração estão incompletas.

## Planilha

| Coluna | Conteúdo |
| --- | --- |
| `destinatario` | caixa de e-mail que abre chamados |
| `assunto` | vira o assunto do chamado e é a chave da busca |
| `mensagem` | corpo do e-mail |
| `categoria` | categoria gravada no chamado |
| `urgencia` | `baixa`, `media`, `alta` ou `urgente` |

A planilha de exemplo é gerada por `python exemplos/gerar_planilha.py`. Os dados são fictícios.

## Testes

```bash
python -m pytest
```

Os testes não acessam a rede: a API do Movidesk é simulada com `responses` e o servidor
de e-mail é substituído por um objeto falso.

## Limites

- A busca do chamado é pelo assunto exato. Dois chamados com o mesmo assunto são
  indistinguíveis; o programa usa o mais recente.
- Entre o envio do e-mail e a criação do chamado há um atraso. O programa tenta 5 vezes,
  com 10 segundos de intervalo, e deixa o que não apareceu como pendente para a próxima execução.
- O fluxo real, com um token e uma caixa de e-mail de verdade, não é coberto pelos testes.
