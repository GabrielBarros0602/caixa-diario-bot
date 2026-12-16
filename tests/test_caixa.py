import pytest

from caixa import (
    ErroDeEntrada,
    formatar_brl,
    interpretar_lancamento,
    parse_valor,
)


@pytest.mark.parametrize(
    "texto, centavos",
    [
        ("35", 3500),
        ("35,50", 3550),
        ("35.50", 3550),
        ("12,5", 1250),
        ("R$ 35,50", 3550),
        ("r$35", 3500),
        ("1.234,50", 123450),
        ("1,234.50", 123450),
        ("1.234", 123400),
        ("0,01", 1),
        ("999999,99", 99999999),
    ],
)
def test_parse_valor_aceita_formatos_comuns(texto, centavos):
    assert parse_valor(texto) == centavos


@pytest.mark.parametrize("texto", ["abc", "", "0", "0,00", "-5", "1,234", "12,345", "1.000.001,00", "5,5,5"])
def test_parse_valor_rejeita_entradas_invalidas(texto):
    with pytest.raises(ErroDeEntrada):
        parse_valor(texto)


def test_formatar_brl():
    assert formatar_brl(3550) == "R$ 35,50"
    assert formatar_brl(123450) == "R$ 1.234,50"
    assert formatar_brl(5) == "R$ 0,05"
    assert formatar_brl(-2500) == "-R$ 25,00"
    assert formatar_brl(100000000) == "R$ 1.000.000,00"


def test_interpretar_lancamento():
    assert interpretar_lancamento(["35,50", "pão", "de", "queijo"]) == (3550, "pão de queijo")
    assert interpretar_lancamento(["10"]) == (1000, "sem descrição")
    assert len(interpretar_lancamento(["10", "x" * 200])[1]) == 80
    with pytest.raises(ErroDeEntrada):
        interpretar_lancamento([])
