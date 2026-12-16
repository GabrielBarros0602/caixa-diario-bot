# Caixa diário no Telegram

Bot de Telegram para pequenos negócios anotarem vendas e despesas do dia direto pelo celular, sem planilha aberta e sem aplicativo novo. No fim do mês, um comando entrega o Excel pronto.

## Como o dono do negócio usa

```
/venda 35,50 pão de queijo     registra uma venda
/despesa 45,90 embalagens      registra uma despesa
/hoje                          lançamentos e saldo de hoje
/mes                           resumo do mês
/desfazer                      apaga o último lançamento
/exportar                      planilha Excel do mês
```

O valor aceita os jeitos comuns de digitar: `35`, `35,50`, `35.50`, `R$ 1.234,50`. A descrição é opcional.

## O que tem por dentro

- **Valores em centavos (inteiros):** nada de erro de arredondamento. Três vendas de R$ 0,10 somam R$ 0,30, não R$ 0,3000000004.
- **Validação do que a pessoa digita:** valor zerado, negativo, com letras ou com mais de duas casas decimais volta com uma mensagem explicando o exemplo certo, sem gravar nada.
- **Acesso restrito:** com `ALLOWED_IDS` preenchido, só os ids listados usam o bot; os demais recebem "Este bot é privado".
- **Dados separados por pessoa:** cada usuário vê, desfaz e exporta somente os próprios lançamentos.
- **Fuso de São Paulo:** "hoje" e "mês" seguem o horário do Brasil, mesmo se o servidor estiver em outro país.
- **Excel organizado:** aba Resumo (vendas, despesas, saldo) e aba Lançamentos (data, hora, tipo, descrição, valor).
- **Segredos fora do código:** o token fica no arquivo `.env`, que o `.gitignore` já exclui do repositório. O log não registra o token.

## Como rodar

1. No Telegram, converse com o [@BotFather](https://t.me/BotFather), use `/newbot` e copie o token.
2. Para descobrir o seu id, converse com o `@userinfobot`.
3. No computador:

```bash
pip install -r requirements.txt
cp .env.example .env        # no Windows: copy .env.example .env
# edite o .env: TELEGRAM_TOKEN e ALLOWED_IDS
python bot.py
```

O bot responde enquanto o programa estiver rodando. Para deixar no ar o dia todo, ele pode ficar em um servidor barato (VPS) ou em um serviço de hospedagem de Python.

## Organização do código

| Arquivo | Papel |
|---|---|
| `caixa.py` | Regras: valores, banco SQLite, resumos, textos das respostas e Excel. Não conhece o Telegram. |
| `bot.py` | Camada fina: recebe o comando, chama o `caixa.py` e responde. |
| `tests/test_caixa.py` | 40 testes, sem internet e sem token. |

Separar as regras do Telegram é o que permite testar tudo sem depender do serviço, e também trocar o canal depois (WhatsApp, por exemplo) reaproveitando a lógica.

## Testes

```bash
pytest
```

Cobrem leitura de valores em vários formatos, valores inválidos, soma sem erro de centavos, isolamento entre usuários, virada de mês e de ano, resumos do dia e do mês, planilha exportada e os comandos do bot com mensagens simuladas.

## Tecnologias

Python, python-telegram-bot (assíncrono), SQLite, openpyxl, pytest.

## Desenvolvimento

```powershell
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy
pytest --cov --cov-fail-under=85
```

A integração contínua roda os mesmos comandos a cada push. As decisões de arquitetura estão
registradas em [`docs/adr/`](docs/adr/README.md), as convenções de commit e de branch em
[`CONTRIBUTING.md`](CONTRIBUTING.md) e os próximos passos em [`docs/backlog.md`](docs/backlog.md).
A cobertura mínima exigida pelo CI é 85%.

## English

A Telegram bot for a small shop's daily cash. `/venda 35,50 pão de queijo` records a sale, `/despesa 12 gelo` an expense, `/hoje` and `/mes` show the balance, `/desfazer` removes the last entry and `/exportar` sends the month as an Excel file. Amounts are stored as integer cents, each person sees only their own entries, and access can be limited with `ALLOWED_IDS`. The token goes in a `.env` file that is never committed.
