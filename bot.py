"""Bot de Telegram do caixa diário.

Configuração por variáveis de ambiente (ou arquivo .env):
    TELEGRAM_TOKEN   token criado no @BotFather (obrigatório)
    ALLOWED_IDS      ids de Telegram autorizados, separados por vírgula (recomendado)
    DB_PATH          caminho do banco SQLite (padrão: dados/caixa.db)
"""

from __future__ import annotations

import logging
import os
import tempfile
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from telegram import Message, Update
from telegram.ext import Application, ApplicationBuilder, CommandHandler, ContextTypes

from caixa import (
    MESES,
    Caixa,
    ErroDeEntrada,
    exportar_xlsx,
    interpretar_lancamento,
    texto_confirmacao,
    texto_hoje,
    texto_mes,
    texto_remocao,
)

log = logging.getLogger("caixa-bot")

AJUDA = (
    "Caixa diário. Comandos:\n\n"
    "/venda 35,50 pão de queijo: registra uma venda\n"
    "/despesa 12 gelo: registra uma despesa\n"
    "/hoje: lançamentos e saldo de hoje\n"
    "/mes: resumo do mês\n"
    "/desfazer: apaga o último lançamento\n"
    "/exportar: planilha Excel do mês"
)


def ids_autorizados(texto: str | None) -> set[int]:
    """'123, 456' -> {123, 456}. Texto vazio -> conjunto vazio (sem restrição)."""
    if not texto:
        return set()
    try:
        return {int(parte) for parte in texto.split(",") if parte.strip()}
    except ValueError:
        raise SystemExit("ALLOWED_IDS inválido: use apenas números separados por vírgula.") from None


def somente_autorizados(funcao):
    """Ignora quem não está em ALLOWED_IDS (quando a lista foi definida)."""

    @wraps(funcao)
    async def envolvida(update: Update, context: ContextTypes.DEFAULT_TYPE):
        permitidos: set[int] = context.application.bot_data.get("permitidos", set())
        usuario = update.effective_user
        if permitidos and (usuario is None or usuario.id not in permitidos):
            log.warning("Acesso negado ao id %s", usuario.id if usuario else None)
            if update.message:
                await update.message.reply_text("Este bot é privado.")
            return
        if update.message is None or usuario is None:
            return  # atualização sem remetente ou sem mensagem (ex.: post de canal): nada a responder
        await funcao(update, context)

    return envolvida


def _mensagem(update: Update) -> Message:
    """A mensagem do comando. O decorador `somente_autorizados` já descartou updates sem ela."""
    if update.message is None:  # pragma: no cover
        raise RuntimeError("update sem mensagem")
    return update.message


def _usuario_id(update: Update) -> int:
    if update.effective_user is None:  # pragma: no cover
        raise RuntimeError("update sem usuário")
    return update.effective_user.id


def _caixa(context: ContextTypes.DEFAULT_TYPE) -> Caixa:
    return context.application.bot_data["caixa"]


async def _registrar(update: Update, context: ContextTypes.DEFAULT_TYPE, tipo: str) -> None:
    try:
        centavos, descricao = interpretar_lancamento(context.args or [])
    except ErroDeEntrada as erro:
        await _mensagem(update).reply_text(str(erro))
        return
    lancamento = _caixa(context).registrar(_usuario_id(update), tipo, centavos, descricao)
    await _mensagem(update).reply_text(texto_confirmacao(lancamento))


@somente_autorizados
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _mensagem(update).reply_text(AJUDA)


@somente_autorizados
async def cmd_venda(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _registrar(update, context, "venda")


@somente_autorizados
async def cmd_despesa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _registrar(update, context, "despesa")


@somente_autorizados
async def cmd_hoje(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _mensagem(update).reply_text(texto_hoje(_caixa(context), _usuario_id(update)))


@somente_autorizados
async def cmd_mes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _mensagem(update).reply_text(texto_mes(_caixa(context), _usuario_id(update)))


@somente_autorizados
async def cmd_desfazer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    removido = _caixa(context).desfazer(_usuario_id(update))
    if removido is None:
        await _mensagem(update).reply_text("Não há lançamentos para desfazer.")
        return
    await _mensagem(update).reply_text(texto_remocao(removido))


@somente_autorizados
async def cmd_exportar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    caixa = _caixa(context)
    usuario = _usuario_id(update)
    lancamentos = caixa.lancamentos_do_mes(usuario)
    if not lancamentos:
        await _mensagem(update).reply_text("Nenhum lançamento neste mês para exportar.")
        return
    hoje = caixa.hoje()
    titulo = f"{MESES[hoje.month - 1]} de {hoje.year}"
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = exportar_xlsx(lancamentos, Path(pasta) / f"caixa-{hoje:%Y-%m}.xlsx", titulo)
        with arquivo.open("rb") as conteudo:
            await _mensagem(update).reply_document(conteudo, filename=arquivo.name, caption=f"Caixa de {titulo}")


async def erro_geral(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.exception("Erro não tratado", exc_info=context.error)
    if isinstance(update, Update) and update.message:
        await update.message.reply_text("Algo deu errado do meu lado. Tente de novo em instantes.")


def montar_aplicacao(token: str, caixa: Caixa, permitidos: set[int]) -> Application:
    app = ApplicationBuilder().token(token).build()
    app.bot_data["caixa"] = caixa
    app.bot_data["permitidos"] = permitidos
    for nome, funcao in [
        ("start", cmd_start),
        ("ajuda", cmd_start),
        ("venda", cmd_venda),
        ("despesa", cmd_despesa),
        ("hoje", cmd_hoje),
        ("mes", cmd_mes),
        ("desfazer", cmd_desfazer),
        ("exportar", cmd_exportar),
    ]:
        app.add_handler(CommandHandler(nome, funcao))
    app.add_error_handler(erro_geral)
    return app


def main() -> None:
    load_dotenv()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # não registrar a URL (contém o token)

    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        raise SystemExit("Defina TELEGRAM_TOKEN no arquivo .env (veja .env.example).")
    permitidos = ids_autorizados(os.getenv("ALLOWED_IDS"))
    if not permitidos:
        log.warning(
            "ALLOWED_IDS vazio: qualquer pessoa que achar o bot poderá usá-lo (cada uma vê só os próprios dados)."
        )

    caixa = Caixa(os.getenv("DB_PATH", "dados/caixa.db"))
    montar_aplicacao(token, caixa, permitidos).run_polling()


if __name__ == "__main__":
    main()
