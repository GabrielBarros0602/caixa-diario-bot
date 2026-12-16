"""Regras do caixa diário: valores, lançamentos, resumos e exportação.

Este módulo não conhece o Telegram. Toda a lógica fica aqui para poder ser testada
sem internet; o arquivo bot.py só traduz comandos em chamadas para cá.

Valores são guardados em centavos (inteiros) para nunca haver erro de arredondamento.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.worksheet import Worksheet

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


# --------------------------------------------------------------------------
# Resumos
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Lancamento:
    id: int
    tipo: str
    centavos: int
    descricao: str
    criado_em: datetime


@dataclass(frozen=True)
class Resumo:
    vendas: int
    despesas: int
    qtd_vendas: int
    qtd_despesas: int

    @property
    def saldo(self) -> int:
        return self.vendas - self.despesas


# --------------------------------------------------------------------------
# Banco
# --------------------------------------------------------------------------
class Caixa:
    def __init__(self, caminho: str | Path, relogio: Callable[[], datetime] | None = None):
        self.relogio = relogio or (lambda: datetime.now(FUSO))
        if str(caminho) != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self.conexao = sqlite3.connect(caminho)
        self.conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS lancamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                tipo TEXT NOT NULL CHECK (tipo IN ('venda', 'despesa')),
                centavos INTEGER NOT NULL CHECK (centavos > 0),
                descricao TEXT NOT NULL,
                dia TEXT NOT NULL,          -- AAAA-MM-DD
                criado_em TEXT NOT NULL     -- ISO 8601
            )
            """
        )
        self.conexao.execute("CREATE INDEX IF NOT EXISTS idx_usuario_dia ON lancamentos (usuario_id, dia)")
        self.conexao.commit()

    def fechar(self) -> None:
        self.conexao.close()

    def hoje(self) -> date:
        return self.relogio().date()

    # -- escrita ----------------------------------------------------------
    def registrar(self, usuario_id: int, tipo: str, centavos: int, descricao: str) -> Lancamento:
        if tipo not in TIPOS:
            raise ValueError(f"Tipo inválido: {tipo}")
        agora = self.relogio()
        with self.conexao:
            novo_id = self.conexao.execute(
                "INSERT INTO lancamentos (usuario_id, tipo, centavos, descricao, dia, criado_em) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (usuario_id, tipo, centavos, descricao, agora.date().isoformat(), agora.isoformat(timespec="seconds")),
            ).lastrowid
        if novo_id is None:  # pragma: no cover - o SQLite sempre devolve o id após um INSERT
            raise RuntimeError("o SQLite não devolveu o id do lançamento")
        return Lancamento(novo_id, tipo, centavos, descricao, agora)

    def desfazer(self, usuario_id: int) -> Lancamento | None:
        """Remove o último lançamento DESTA pessoa e devolve o que foi removido."""
        linha = self.conexao.execute(
            "SELECT id, tipo, centavos, descricao, criado_em FROM lancamentos "
            "WHERE usuario_id = ? ORDER BY id DESC LIMIT 1",
            (usuario_id,),
        ).fetchone()
        if linha is None:
            return None
        with self.conexao:
            self.conexao.execute("DELETE FROM lancamentos WHERE id = ? AND usuario_id = ?", (linha[0], usuario_id))
        return self._para_lancamento(linha)

    # -- leitura ----------------------------------------------------------
    @staticmethod
    def _para_lancamento(linha) -> Lancamento:
        return Lancamento(linha[0], linha[1], linha[2], linha[3], datetime.fromisoformat(linha[4]))

    def _listar(self, usuario_id: int, inicio: str, fim: str) -> list[Lancamento]:
        linhas = self.conexao.execute(
            "SELECT id, tipo, centavos, descricao, criado_em FROM lancamentos "
            "WHERE usuario_id = ? AND dia >= ? AND dia < ? ORDER BY id",
            (usuario_id, inicio, fim),
        )
        return [self._para_lancamento(lanc) for lanc in linhas]

    @staticmethod
    def _limites_mes(ano: int, mes: int) -> tuple[str, str]:
        proximo = date(ano + (mes == 12), mes % 12 + 1, 1)
        return date(ano, mes, 1).isoformat(), proximo.isoformat()

    def lancamentos_do_dia(self, usuario_id: int, dia: date | None = None) -> list[Lancamento]:
        dia = dia or self.hoje()
        return self._listar(usuario_id, dia.isoformat(), date.fromordinal(dia.toordinal() + 1).isoformat())

    def lancamentos_do_mes(self, usuario_id: int, ano: int | None = None, mes: int | None = None) -> list[Lancamento]:
        hoje = self.hoje()
        return self._listar(usuario_id, *self._limites_mes(ano or hoje.year, mes or hoje.month))

    @staticmethod
    def resumir(lancamentos: list[Lancamento]) -> Resumo:
        vendas = [lanc for lanc in lancamentos if lanc.tipo == "venda"]
        despesas = [lanc for lanc in lancamentos if lanc.tipo == "despesa"]
        return Resumo(
            vendas=sum(lanc.centavos for lanc in vendas),
            despesas=sum(lanc.centavos for lanc in despesas),
            qtd_vendas=len(vendas),
            qtd_despesas=len(despesas),
        )


# --------------------------------------------------------------------------
# Textos das respostas
# --------------------------------------------------------------------------
def texto_confirmacao(lanc: Lancamento) -> str:
    rotulo = "Venda" if lanc.tipo == "venda" else "Despesa"
    return f"{rotulo} registrada: {formatar_brl(lanc.centavos)} ({lanc.descricao})"


def texto_remocao(lanc: Lancamento) -> str:
    rotulo = "venda" if lanc.tipo == "venda" else "despesa"
    return f"Apagado: {rotulo} de {formatar_brl(lanc.centavos)} ({lanc.descricao})"


def texto_resumo(titulo: str, lancamentos: list[Lancamento], detalhar: bool) -> str:
    if not lancamentos:
        return f"{titulo}\nNenhum lançamento ainda."
    r = Caixa.resumir(lancamentos)
    linhas = [titulo, ""]
    if detalhar:
        for lanc in lancamentos:
            sinal = "+" if lanc.tipo == "venda" else "-"
            linhas.append(f"{lanc.criado_em:%H:%M}  {sinal} {formatar_brl(lanc.centavos)}  {lanc.descricao}")
        linhas.append("")
    linhas += [
        f"Vendas: {formatar_brl(r.vendas)} ({r.qtd_vendas})",
        f"Despesas: {formatar_brl(r.despesas)} ({r.qtd_despesas})",
        f"Saldo: {formatar_brl(r.saldo)}",
    ]
    return "\n".join(linhas)


def texto_hoje(caixa: Caixa, usuario_id: int) -> str:
    dia = caixa.hoje()
    return texto_resumo(f"Hoje, {dia:%d/%m/%Y}", caixa.lancamentos_do_dia(usuario_id, dia), detalhar=True)


def texto_mes(caixa: Caixa, usuario_id: int) -> str:
    hoje = caixa.hoje()
    titulo = f"{MESES[hoje.month - 1].capitalize()} de {hoje.year}"
    return texto_resumo(titulo, caixa.lancamentos_do_mes(usuario_id), detalhar=False)


# --------------------------------------------------------------------------
# Exportação
# --------------------------------------------------------------------------
def exportar_xlsx(lancamentos: list[Lancamento], destino: Path, titulo: str) -> Path:
    cor = "1F4E78"
    formato = '"R$" #,##0.00'
    wb = Workbook()

    resumo = cast(Worksheet, wb.active)
    resumo.title = "Resumo"
    r = Caixa.resumir(lancamentos)
    resumo["A1"] = f"Caixa diário: {titulo}"
    resumo["A1"].font = Font(size=16, bold=True, color=cor)
    for linha, (rotulo, valor) in enumerate(
        [("Vendas", r.vendas / 100), ("Despesas", r.despesas / 100), ("Saldo", r.saldo / 100)], start=3
    ):
        resumo.cell(row=linha, column=1, value=rotulo)
        celula = resumo.cell(row=linha, column=2, value=valor)
        celula.number_format = formato
        celula.font = Font(bold=True)
    resumo.column_dimensions["A"].width = 16
    resumo.column_dimensions["B"].width = 18

    aba = wb.create_sheet("Lançamentos")
    aba.append(["Data", "Hora", "Tipo", "Descrição", "Valor"])
    for indice, largura in enumerate([12, 8, 10, 40, 14], start=1):
        celula = aba.cell(row=1, column=indice)
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=cor)
        celula.alignment = Alignment(horizontal="center")
        aba.column_dimensions[get_column_letter(indice)].width = largura
    aba.freeze_panes = "A2"
    for lanc in lancamentos:
        valor = lanc.centavos / 100 * (1 if lanc.tipo == "venda" else -1)
        aba.append(
            [
                lanc.criado_em.date(),
                lanc.criado_em.time().replace(microsecond=0),
                lanc.tipo.capitalize(),
                lanc.descricao,
                valor,
            ]
        )
        linha = aba.max_row
        aba.cell(row=linha, column=1).number_format = "dd/mm/yyyy"
        aba.cell(row=linha, column=2).number_format = "hh:mm"
        aba.cell(row=linha, column=2).alignment = Alignment(horizontal="center")
        aba.cell(row=linha, column=1).alignment = Alignment(horizontal="center")
        aba.cell(row=linha, column=5).number_format = formato

    for pronta in wb.worksheets:  # impressão: paisagem, cabendo na largura
        pronta.page_setup.orientation = "landscape"
        pronta.page_setup.fitToWidth = 1
        pronta.page_setup.fitToHeight = 0
        pronta.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino
