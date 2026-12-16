from datetime import datetime

import pytest
from openpyxl import load_workbook

from caixa import (
    FUSO,
    Caixa,
    ErroDeEntrada,
    exportar_xlsx,
    formatar_brl,
    interpretar_lancamento,
    parse_valor,
    texto_hoje,
    texto_mes,
)


class Relogio:
    """Relógio controlável para os testes."""

    def __init__(self, ano=2026, mes=12, dia=15, hora=10):
        self.atual = datetime(ano, mes, dia, hora, 0, tzinfo=FUSO)

    def __call__(self):
        return self.atual


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def caixa(relogio):
    banco = Caixa(":memory:", relogio)
    yield banco
    banco.fechar()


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


def test_registrar_e_resumir_sem_erro_de_centavos(caixa):
    for _ in range(3):
        caixa.registrar(1, "venda", 10, "bala")  # 3 x R$ 0,10 = R$ 0,30 exatos
    caixa.registrar(1, "despesa", 5, "sacola")
    resumo = Caixa.resumir(caixa.lancamentos_do_dia(1))
    assert (resumo.vendas, resumo.despesas, resumo.saldo) == (30, 5, 25)
    assert (resumo.qtd_vendas, resumo.qtd_despesas) == (3, 1)


def test_cada_pessoa_ve_apenas_os_proprios_dados(caixa):
    caixa.registrar(1, "venda", 5000, "da Ana")
    caixa.registrar(2, "venda", 900, "do Beto")
    assert Caixa.resumir(caixa.lancamentos_do_dia(1)).vendas == 5000
    assert Caixa.resumir(caixa.lancamentos_do_dia(2)).vendas == 900
    assert caixa.desfazer(2).descricao == "do Beto"
    assert len(caixa.lancamentos_do_dia(1)) == 1  # o da Ana continua lá


def test_tipo_invalido_e_recusado(caixa):
    with pytest.raises(ValueError):
        caixa.registrar(1, "doacao", 100, "x")


def test_desfazer_remove_o_ultimo_e_avisa_quando_vazio(caixa):
    assert caixa.desfazer(1) is None
    caixa.registrar(1, "venda", 1000, "primeira")
    caixa.registrar(1, "despesa", 300, "segunda")
    removido = caixa.desfazer(1)
    assert (removido.tipo, removido.centavos, removido.descricao) == ("despesa", 300, "segunda")
    assert [lanc.descricao for lanc in caixa.lancamentos_do_dia(1)] == ["primeira"]


def test_hoje_nao_mistura_dias_e_o_mes_inclui_todos(caixa, relogio):
    relogio.atual = datetime(2026, 12, 1, 9, 0, tzinfo=FUSO)
    caixa.registrar(1, "venda", 1000, "dia 1")
    relogio.atual = datetime(2026, 12, 15, 9, 0, tzinfo=FUSO)
    caixa.registrar(1, "venda", 2000, "dia 15")
    assert [lanc.descricao for lanc in caixa.lancamentos_do_dia(1)] == ["dia 15"]
    assert len(caixa.lancamentos_do_mes(1)) == 2


def test_mes_nao_inclui_meses_vizinhos_nem_quebra_em_dezembro(caixa, relogio):
    relogio.atual = datetime(2026, 11, 30, 23, 59, tzinfo=FUSO)
    caixa.registrar(1, "venda", 100, "novembro")
    relogio.atual = datetime(2026, 12, 31, 23, 59, tzinfo=FUSO)
    caixa.registrar(1, "venda", 200, "dezembro")
    relogio.atual = datetime(2027, 1, 1, 0, 1, tzinfo=FUSO)
    caixa.registrar(1, "venda", 400, "janeiro")
    assert [lanc.descricao for lanc in caixa.lancamentos_do_mes(1, 2026, 12)] == ["dezembro"]
    assert [lanc.descricao for lanc in caixa.lancamentos_do_mes(1)] == ["janeiro"]


def test_textos_de_resumo(caixa):
    assert "Nenhum lançamento" in texto_hoje(caixa, 1)
    caixa.registrar(1, "venda", 3550, "pão de queijo")
    caixa.registrar(1, "despesa", 1200, "gelo")
    hoje = texto_hoje(caixa, 1)
    assert "Hoje, 15/12/2026" in hoje
    assert "+ R$ 35,50  pão de queijo" in hoje
    assert "Saldo: R$ 23,50" in hoje
    mes = texto_mes(caixa, 1)
    assert mes.startswith("Dezembro de 2026")
    assert "Vendas: R$ 35,50 (1)" in mes and "Despesas: R$ 12,00 (1)" in mes


def test_exportar_xlsx(caixa, tmp_path):
    caixa.registrar(1, "venda", 3550, "pão de queijo")
    caixa.registrar(1, "despesa", 1200, "gelo")
    arquivo = exportar_xlsx(caixa.lancamentos_do_mes(1), tmp_path / "caixa.xlsx", "dezembro de 2026")
    wb = load_workbook(arquivo)
    assert wb.sheetnames == ["Resumo", "Lançamentos"]
    assert [wb["Resumo"].cell(row=r, column=2).value for r in (3, 4, 5)] == [35.5, 12.0, 23.5]
    linhas = list(wb["Lançamentos"].iter_rows(min_row=2, values_only=True))
    assert [(lanc[2], lanc[3], lanc[4]) for lanc in linhas] == [
        ("Venda", "pão de queijo", 35.5),
        ("Despesa", "gelo", -12.0),
    ]
