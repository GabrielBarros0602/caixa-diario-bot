"""Regras do caixa diário: valores, lançamentos, resumos e exportação.

Este módulo não conhece o Telegram. Toda a lógica fica aqui para poder ser testada
sem internet; o arquivo bot.py só traduz comandos em chamadas para cá.

Valores são guardados em centavos (inteiros) para nunca haver erro de arredondamento.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
VALOR_MAXIMO_CENTAVOS = 100_000_000  # R$ 1.000.000,00
TIPOS = ("venda", "despesa")
MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]


class ErroDeEntrada(ValueError):
    """Erro causado por algo que a pessoa digitou; a mensagem pode ser mostrada a ela."""


# --------------------------------------------------------------------------
# Valores
# --------------------------------------------------------------------------
def parse_valor(texto: str) -> int:
    """Converte '35', '35,50', 'R$ 1.234,50' ou '1234.5' em centavos."""
    limpo = re.sub(r"(?i)r\$|\s", "", texto)
    if not re.fullmatch(r"[\d.,]+", limpo):
        raise ErroDeEntrada(f"Não entendi o valor “{texto}”. Exemplo: 35,50")

    if "," in limpo and "." in limpo:
        if limpo.rfind(",") < limpo.rfind("."):  # 1,234.50
            limpo = limpo.replace(",", "")
        else:  # 1.234,50
            limpo = limpo.replace(".", "").replace(",", ".")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", limpo):  # 1.234 -> milhar
        limpo = limpo.replace(".", "")

    try:
        valor = Decimal(limpo)
    except InvalidOperation:
        raise ErroDeEntrada(f"Não entendi o valor “{texto}”. Exemplo: 35,50") from None
    if valor != valor.quantize(Decimal("0.01")):
        raise ErroDeEntrada("Use no máximo duas casas decimais (centavos).")
    centavos = int(valor * 100)
    if centavos <= 0:
        raise ErroDeEntrada("O valor precisa ser maior que zero.")
    if centavos > VALOR_MAXIMO_CENTAVOS:
        raise ErroDeEntrada("Valor muito alto. Confira se digitou certo (limite: R$ 1.000.000,00).")
    return centavos


def formatar_brl(centavos: int) -> str:
    sinal = "-" if centavos < 0 else ""
    reais, resto = divmod(abs(centavos), 100)
    return f"{sinal}R$ {reais:,}".replace(",", ".") + f",{resto:02d}"


def interpretar_lancamento(args: list[str]) -> tuple[int, str]:
    """['35,50', 'pão', 'de', 'queijo'] -> (3550, 'pão de queijo')."""
    if not args:
        raise ErroDeEntrada("Informe o valor. Exemplo: /venda 35,50 pão de queijo")
    valor = parse_valor(args[0])
    descricao = " ".join(args[1:]).strip()[:80] or "sem descrição"
    return valor, descricao
