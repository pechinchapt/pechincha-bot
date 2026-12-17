"""Alertas personalizados: cada pessoa diz ao bot o que procura (e o preço máximo) e recebe
uma mensagem privada quando sai uma promoção que encaixa."""
from __future__ import annotations

import logging
import re
import unicodedata

from . import db
from .config import agora, config

log = logging.getLogger("ofertas.alertas")

MAX_ALERTAS = 10          # por pessoa
MAX_ENVIOS_DIA = 15       # mensagens por pessoa por dia
_LIXO = {"procuro", "quero", "queria", "avisa", "avisa-me", "avisame", "alerta", "alertas", "me", "um", "uma",
         "uns", "umas", "de", "da", "do", "das", "dos", "o", "a", "os", "as", "para", "por", "com", "ate", "até",
         "max", "maximo", "máximo", "euros", "euro", "eur", "€", "barato", "barata", "promocao", "promoção", "se",
         "houver", "aparecer", "quando", "e", "em", "algum", "alguma", "boa", "bom"}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _tabela():
    with db._conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS alertas (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
                  "nome TEXT, termo TEXT, preco_max REAL, criado TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS alertas_env (user_id INTEGER, uid TEXT, dia TEXT, "
                  "PRIMARY KEY (user_id, uid))")


def interpretar(texto: str) -> tuple[str, float | None]:
    """'procuro air fryer até 60€' -> ('air fryer', 60.0)"""
    t = texto.replace(",", ".")
    preco = None
    m = re.search(r"(\d+(?:\.\d{1,2})?)\s*(?:€|eur|euros?)", t, re.I) or \
        re.search(r"(?:at[ée]|max(?:imo)?|<)\s*(\d+(?:\.\d{1,2})?)", t, re.I)
    if m:
        preco = float(m.group(1))
        t = t[:m.start()] + " " + t[m.end():]
    pal = [p for p in re.findall(r"[\wÀ-ÿ\-]+", t) if _norm(p) not in {_norm(x) for x in _LIXO} and not p.isdigit()]
    return " ".join(pal).strip(), preco


def criar(user_id: int, nome: str, texto: str) -> str:
    _tabela()
    termo, preco = interpretar(texto)
    if len(termo) < 2:
        return ("Diz-me o que procuras, por exemplo:\n• <b>air fryer até 60€</b>\n• <b>lego</b>\n"
                "• <b>auriculares bluetooth até 30€</b>")
    with db._conn() as c:
        n = c.execute("SELECT COUNT(*) FROM alertas WHERE user_id=?", (user_id,)).fetchone()[0]
        if n >= MAX_ALERTAS:
            return f"Já tens {MAX_ALERTAS} alertas. Apaga um com /apagar antes de criar outro."
        c.execute("INSERT INTO alertas (user_id, nome, termo, preco_max, criado) VALUES (?,?,?,?,?)",
                  (user_id, nome, termo, preco, agora().isoformat(timespec="minutes")))
    lim = f" até <b>{preco:.2f} €</b>".replace(".", ",") if preco else ""
    return (f"🔔 Alerta criado: <b>{termo}</b>{lim}.\nAviso-te aqui assim que aparecer uma promoção.\n\n"
            "Ver os teus alertas: /alertas · Apagar: /apagar")


def listar(user_id: int) -> str:
    _tabela()
    with db._conn() as c:
        rows = c.execute("SELECT termo, preco_max FROM alertas WHERE user_id=? ORDER BY id", (user_id,)).fetchall()
    if not rows:
        return "Ainda não tens alertas. Escreve o que procuras, por exemplo: <b>air fryer até 60€</b>"
    linhas = [f"{i}. {t}" + (f" (até {p:.2f} €)".replace(".", ",") if p else "") for i, (t, p) in enumerate(rows, 1)]
    return "🔔 Os teus alertas:\n" + "\n".join(linhas) + "\n\nPara apagar: /apagar 1 (o número da lista)"


def apagar(user_id: int, arg: str) -> str:
    _tabela()
    with db._conn() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM alertas WHERE user_id=? ORDER BY id", (user_id,))]
        if not ids:
            return "Não tens alertas."
        if arg.strip().lower() in ("tudo", "todos"):
            c.execute("DELETE FROM alertas WHERE user_id=?", (user_id,))
            return "🗑 Apaguei todos os teus alertas."
        try:
            i = int(arg.strip()) - 1
            c.execute("DELETE FROM alertas WHERE id=?", (ids[i],))
        except (ValueError, IndexError):
            return "Diz o número do alerta, por exemplo /apagar 1 (vê a lista em /alertas), ou /apagar tudo."
    return "🗑 Alerta apagado."


def total() -> dict:
    _tabela()
    with db._conn() as c:
        a = c.execute("SELECT COUNT(*), COUNT(DISTINCT user_id) FROM alertas").fetchone()
        e = c.execute("SELECT COUNT(*) FROM alertas_env WHERE dia=?", (agora().date().isoformat(),)).fetchone()[0]
    return {"alertas": a[0], "pessoas": a[1], "enviados_hoje": e}


async def notificar(bot, o) -> int:
    """Envia a promoção a quem tem um alerta que encaixa. Devolve quantas mensagens enviou."""
    _tabela()
    titulo = _norm(o.titulo)
    uid = f"{o.plataforma}:{o.id_produto}"
    hoje = agora().date().isoformat()
    with db._conn() as c:
        rows = c.execute("SELECT user_id, termo, preco_max FROM alertas").fetchall()
    enviados = 0
    for user_id, termo, pmax in rows:
        palavras = [_norm(p) for p in termo.split() if len(p) > 1]
        if not palavras or not all(re.search(r"\b" + re.escape(p), titulo) for p in palavras):
            continue
        if pmax and (not o.preco or o.preco > pmax):
            continue
        with db._conn() as c:
            if c.execute("SELECT 1 FROM alertas_env WHERE user_id=? AND uid=?", (user_id, uid)).fetchone():
                continue
            if c.execute("SELECT COUNT(*) FROM alertas_env WHERE user_id=? AND dia=?", (user_id, hoje)).fetchone()[0] >= MAX_ENVIOS_DIA:
                continue
            c.execute("INSERT OR IGNORE INTO alertas_env VALUES (?,?,?)", (user_id, uid, hoje))
        preco = f"{o.preco:.2f} €".replace(".", ",") if o.preco else ""
        desc = f" (-{o.desconto}%)" if getattr(o, "desconto", None) else ""
        txt = (f"🔔 <b>Encontrei o que procuravas: {termo}</b>\n\n{o.titulo}\n💶 <b>{preco}</b>{desc}\n\n"
               f"👉 {o.url_afiliado}\n\n<i>Alertas: /alertas · Mais promoções: {config.link_canal}</i>")
        try:
            await bot.send_message(user_id, txt, parse_mode="HTML", disable_web_page_preview=False)
            enviados += 1
        except Exception as e:
            log.info("alerta para %s falhou: %s", user_id, e)
    return enviados
