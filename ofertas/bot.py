"""O bot do Telegram. Tudo se controla daqui — também a partir do telemóvel no trabalho.

Manda-lhe (no privado):
  • um post reencaminhado de outro canal (ex.: Descontos Dibbs)
  • um link da Amazon.es / amzn.eu / AliExpress — com o nome e o preço no texto se quiseres
  • vários links de uma vez (um por linha)
e ele gera o teu link de afiliado, a imagem e o texto, e põe na fila para publicar.
"""
import asyncio
import logging
import secrets
from html import escape
from datetime import time as dtime, timedelta

from telegram import (BotCommand, ForceReply, InlineKeyboardButton, InlineKeyboardMarkup,
                      MessageEntity, Update)
from telegram.ext import (Application, CallbackQueryHandler, ChatMemberHandler, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from . import db, leitor, motor, publicador
from .config import TZ, agora, config, dentro_do_horario, verificar
from .models import Oferta
from .sources import aliexpress, amazon
from .utils import extrair_urls, preco_pt

log = logging.getLogger("ofertas.bot")

_pendentes: dict[str, Oferta] = {}       # ofertas à espera de confirmação
_sem_titulo: dict[int, Oferta] = {}      # message_id da pergunta -> oferta
_sem_preco: dict[int, int] = {}          # message_id da resposta -> id na fila

AJUDA = (
    "🤖 <b>Pechincha PT — bot</b>\n\n"
    "Manda-me um post reencaminhado, um link da Amazon.es/AliExpress ou vários links "
    "(um por linha). Eu faço o link de afiliado, a imagem e o texto, e publico.\n\n"
    "<b>Comandos</b>\n"
    "/estado — métricas de hoje e da semana\n"
    "/fila — o que está para sair (e a que horas)\n"
    "/ritmo 4 — minutos entre publicações\n"
    "/pausa e /retomar — parar/voltar a publicar\n"
    "/redes — ligar/desligar Telegram, Facebook, Instagram\n"
    "/top10 — publicar já o Top 10 de hoje (e fixar)\n"
    "/nota texto — guardar uma nota ou tarefa · /notas · /feito 3\n"
    "/diagnostico — se algo não está a sair, começa aqui\n"
    "/limparfila — esvaziar a fila\n"
    "/id — mostra o teu número de utilizador"
)


def _dono(update: Update) -> bool:
    return bool(config.owner_id) and update.effective_user and update.effective_user.id == config.owner_id


def so_dono(fn):
    async def envolvido(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not config.owner_id and update.effective_chat.type == "private":
            # 1.ª pessoa a falar com o bot fica dona (só acontece logo a seguir à instalação)
            from .config import gravar_env
            gravar_env({"TELEGRAM_OWNER_ID": str(update.effective_user.id)})
            await update.effective_message.reply_html(
                "🔐 Ficaste registado como dono deste bot. A partir de agora só tu o controlas.\n\n" + AJUDA)
            return
        if not _dono(update):
            return  # estranhos são ignorados em silêncio
        return await fn(update, ctx)
    return envolvido


# ── comandos ────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not config.owner_id:
        return await cmd_ajuda(update, ctx)
    if not _dono(update):
        await update.message.reply_html(BOAS_VINDAS_ALERTAS)
        return
    await update.message.reply_html(AJUDA)


BOAS_VINDAS_ALERTAS = (
    "👋 Olá! Sou o assistente do <b>Pechincha PT</b>.\n\n"
    "Diz-me o que procuras e aviso-te <b>em privado</b> quando aparecer em promoção. Escreve, por exemplo:\n"
    "• <b>air fryer até 60€</b>\n• <b>lego</b>\n• <b>auriculares bluetooth até 30€</b>\n\n"
    "/alertas — ver os teus alertas · /apagar — apagar um alerta")


async def cmd_alerta(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    from . import alertas
    u = update.effective_user
    await update.message.reply_html(alertas.criar(u.id, u.first_name or "", " ".join(ctx.args or [])))


async def cmd_alertas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    from . import alertas
    await update.message.reply_html(alertas.listar(update.effective_user.id))


async def cmd_apagar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    from . import alertas
    await update.message.reply_html(alertas.apagar(update.effective_user.id, " ".join(ctx.args or [])))


async def cmd_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_html(f"O teu número de utilizador: <code>{update.effective_user.id}</code>\n"
                                    "Põe-no em TELEGRAM_OWNER_ID no ficheiro .env.")


@so_dono
async def cmd_ajuda(update, ctx):
    await update.message.reply_html(AJUDA)


@so_dono
async def cmd_fila(update, ctx):
    fila = db.listar_fila()
    estado = "⏸ PAUSADO" if config.pausado else ("🌙 fora do horário" if not dentro_do_horario() else "▶️ a publicar")
    if not fila:
        await update.message.reply_text(f"Fila vazia. Estado: {estado} · ritmo {config.minutos_entre_posts} min")
        return
    linhas = [f"📋 Fila ({len(fila)}) · {estado} · uma a cada {config.minutos_entre_posts} min", ""]
    botoes = []
    for i, (fid, o) in enumerate(fila[:15], 1):
        h = motor.hora_prevista(i).strftime("%H:%M")
        linhas.append(f"{i}. {h} — {o.titulo[:50]}")
        botoes.append([InlineKeyboardButton(f"🚀 {i}", callback_data=f"ja:{fid}"),
                       InlineKeyboardButton(f"🗑 {i}", callback_data=f"tirar:{fid}")])
    await update.message.reply_text("\n".join(linhas), reply_markup=InlineKeyboardMarkup(botoes[:8]))


@so_dono
async def cmd_ritmo(update, ctx):
    try:
        n = int(ctx.args[0])
        assert 0 <= n <= 240
    except (IndexError, ValueError, AssertionError):
        await update.message.reply_text(f"Ritmo atual: {config.minutos_entre_posts} min.\nUsa: /ritmo 4  (0 a 240)")
        return
    config.guardar_ajuste(minutos_entre_posts=n)
    aviso = "\n⚠️ Menos de 3 min pode fazer as pessoas silenciarem o canal." if n < 3 else ""
    await update.message.reply_text(f"✅ Agora sai uma publicação a cada {n} min.{aviso}")


@so_dono
async def cmd_pausa(update, ctx):
    config.guardar_ajuste(pausado=True)
    await update.message.reply_text("⏸ Pausado. Continuo a aceitar links para a fila. /retomar para voltar.")


@so_dono
async def cmd_retomar(update, ctx):
    config.guardar_ajuste(pausado=False)
    await update.message.reply_text("▶️ A publicar outra vez.")


def _teclado_redes():
    linhas = []
    for r, nome in (("telegram", "Telegram"), ("facebook", "Facebook"), ("instagram", "Instagram")):
        on = r in config.redes
        linhas.append([InlineKeyboardButton(f"{'✅' if on else '⬜'} {nome}", callback_data=f"rede:{r}")])
    return InlineKeyboardMarkup(linhas)


@so_dono
async def cmd_redes(update, ctx):
    await update.message.reply_text("Onde publicar? (toca para ligar/desligar)", reply_markup=_teclado_redes())


@so_dono
async def cmd_top10(update, ctx):
    await update.message.reply_text(await motor.top10(ctx.bot, forcar=True))


@so_dono
async def cmd_nota(update, ctx):
    texto = " ".join(ctx.args).strip()
    if not texto:
        await update.message.reply_text("Usa: /nota pedir acesso à API do AliExpress")
        return
    nid = db.nova_nota(texto)
    await update.message.reply_text(f"📝 Nota {nid} guardada.")


@so_dono
async def cmd_notas(update, ctx):
    ns = db.notas()
    if not ns:
        await update.message.reply_text("Sem notas por fazer. Junta com /nota texto")
        return
    await update.message.reply_text("📝 Por fazer:\n" + "\n".join(f"{i}. {t}" for i, t, _ in ns) +
                                    "\n\nMarca como feita: /feito número")


@so_dono
async def cmd_feito(update, ctx):
    try:
        ok = db.marcar_feita(int(ctx.args[0]))
    except (IndexError, ValueError):
        ok = False
    await update.message.reply_text("✅ Feito!" if ok else "Usa: /feito 3 (o número vem em /notas)")


@so_dono
async def cmd_limparfila(update, ctx):
    await update.message.reply_text(f"🗑 Tirei {db.limpar_fila()} da fila.")


@so_dono
async def cmd_estado(update, ctx):
    agora_ = agora()
    hoje = db.publicadas_desde(agora_.replace(hour=0, minute=0, second=0, microsecond=0))
    semana = db.publicadas_desde(agora_ - timedelta(days=7))

    def por_rede(lista):
        c = {"telegram": 0, "facebook": 0, "instagram": 0}
        for p in lista:
            import json
            for r, v in json.loads(p["redes"] or "{}").items():
                if v == "ok":
                    c[r] = c.get(r, 0) + 1
        return c

    h, s = por_rede(hoje), por_rede(semana)
    m = await motor.recolher_metricas(ctx.bot)
    hist = db.metricas(8)
    def evol(idx, atual):
        if atual is None or len(hist) < 2 or hist[-1][idx] is None:
            return ""
        d = atual - hist[-1][idx]
        return f" ({'+' if d >= 0 else ''}{d} em {len(hist) - 1} dias)"
    origem = {}
    for p in semana:
        origem[p["origem"]] = origem.get(p["origem"], 0) + 1
    media_desc = [p["desconto"] for p in semana if p["desconto"]]
    linhas = [
        f"📊 <b>Estado — {agora_.strftime('%d/%m %H:%M')}</b>", "",
        f"<b>Publicações hoje:</b> TG {h['telegram']} · FB {h['facebook']} · IG {h['instagram']}",
        f"<b>Últimos 7 dias:</b> TG {s['telegram']} · FB {s['facebook']} · IG {s['instagram']}",
        f"Origem (7 dias): " + ", ".join(f"{k} {v}" for k, v in origem.items()) if origem else "Origem: —",
        f"Desconto médio (7 dias): {round(sum(media_desc) / len(media_desc))}%" if media_desc else "",
        "",
        f"👥 Membros Telegram: {m.get('membros_tg', '—')}{evol(1, m.get('membros_tg'))}",
        f"👍 Seguidores Facebook: {m.get('seguidores_fb', '—')}{evol(2, m.get('seguidores_fb'))}",
        f"📸 Seguidores Instagram: {m.get('seguidores_ig', '—')}{evol(3, m.get('seguidores_ig'))}",
        "",
        f"📋 Na fila: {len(db.listar_fila())} · ritmo {config.minutos_entre_posts} min · "
        f"{'⏸ pausado' if config.pausado else '▶️ ativo'}",
        f"📝 Notas por fazer: {len(db.notas())}",
        "",
        "💶 Cliques e vendas: vê no painel Amazon Afiliados → Relatórios, por ID de rastreamento "
        f"(TG={config.amazon_tag}, FB={config.amazon_tag_fb}, IG={config.amazon_tag_ig}).",
    ]
    await update.message.reply_html("\n".join(l for l in linhas if l is not None))


@so_dono
async def cmd_diagnostico(update, ctx):
    itens = await motor.diagnostico(ctx.bot)
    icone = {True: "✅", False: "❌", None: "•"}
    linhas = ["🩺 <b>Diagnóstico</b>", ""] + [f"{icone[i['ok']]} {escape(i['texto'])}" for i in itens]
    await update.message.reply_html("\n".join(linhas))


# ── receber ofertas ─────────────────────────────────────────────────

def _urls_da_mensagem(msg) -> list[str]:
    urls = []
    for ent, txt in list((msg.parse_entities() or {}).items()) + list((msg.parse_caption_entities() or {}).items()):
        if ent.type == MessageEntity.TEXT_LINK and ent.url:
            urls.append(ent.url)
        elif ent.type == MessageEntity.URL:
            urls.append(txt if txt.startswith("http") else "https://" + txt)
    urls += extrair_urls(msg.text or msg.caption or "")
    vistos, unicos = set(), []
    for u in urls:
        if u not in vistos and (amazon.e_link(u) or aliexpress.e_link(u)):
            vistos.add(u)
            unicos.append(u)
    return unicos


async def _por_na_fila_e_responder(update: Update, o: Oferta):
    motivo = motor.motivo_recusa(o, automatica=False)
    if motivo:
        await update.effective_message.reply_text(f"⛔ «{o.titulo[:60] or o.id_produto}» — {motivo}.")
        return
    if not db.por_na_fila(o):
        await update.effective_message.reply_text(f"ℹ️ «{o.titulo[:60]}» já estava na fila.")
        return
    fila = db.listar_fila()
    pos = next((i for i, (_, f) in enumerate(fila, 1) if f.uid == o.uid), len(fila))
    fid = fila[pos - 1][0]
    quando = motor.hora_prevista(pos).strftime("%H:%M")
    preco = f" · {preco_pt(o.preco)}" if o.preco else (f" · -{o.desconto}%" if o.desconto else "")
    estado = " (⏸ pausado)" if config.pausado else ""
    pedir = "" if o.preco else "\n💬 Não consegui ver o preço — responde a esta mensagem com ele (ex.: 27,96 71,16). Espero 90 s antes de publicar sem preço."
    resp = await update.effective_message.reply_text(
        f"✅ Na fila: «{o.titulo[:60]}»{preco}\nPosição {pos} · sai por volta das {quando}{estado}{pedir}",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🚀 Publicar já", callback_data=f"ja:{fid}"),
                                            InlineKeyboardButton("🗑 Tirar", callback_data=f"tirar:{fid}")]]))
    if o.preco:
        await motor.tique_fila(update.get_bot())  # se não houver espera, sai já
    else:
        _sem_preco[resp.message_id] = fid   # a fila espera 90 s pela tua resposta antes de publicar sem preço


@so_dono
async def receber(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not _dono(update):                    # qualquer outra pessoa: o texto é um pedido de alerta
        from . import alertas
        if msg.text:
            u = update.effective_user
            await msg.reply_html(alertas.criar(u.id, u.first_name or "", msg.text))
        else:
            await msg.reply_html(BOAS_VINDAS_ALERTAS)
        return

    # resposta com o preço de um item da fila
    if msg.reply_to_message and msg.reply_to_message.message_id in _sem_preco:
        fid = _sem_preco.pop(msg.reply_to_message.message_id)
        try:
            o = motor.atualizar_preco(fid, msg.text or "")
        except Exception as e:
            _sem_preco[msg.reply_to_message.message_id] = fid
            await msg.reply_text(f"⚠️ {e}")
            return
        if not o:
            await msg.reply_text("ℹ️ Essa oferta já saiu da fila (já foi publicada ou tirada).")
            return
        await msg.reply_text(f"💶 Preço atualizado: {preco_pt(o.preco)}" +
                             (f" (antes {preco_pt(o.preco_original)})" if o.preco_original else ""))
        await motor.tique_fila(ctx.bot)
        return

    # resposta à pergunta "qual é o nome do produto?"
    if msg.reply_to_message and msg.reply_to_message.message_id in _sem_titulo:
        o = _sem_titulo.pop(msg.reply_to_message.message_id)
        extra = leitor.ler(msg.text or "")
        o.titulo = (msg.text or "").strip()[:200]
        for k in ("preco", "preco_original", "desconto_pct", "cupao"):
            if extra.get(k) and not getattr(o, k):
                setattr(o, k, extra[k])
        if extra.get("titulo"):
            o.titulo = extra["titulo"]
        await _por_na_fila_e_responder(update, o)
        return

    urls = _urls_da_mensagem(msg)
    if not urls:
        await msg.reply_text("Não encontrei nenhum link da Amazon.es ou do AliExpress aqui. 🤔\n/ajuda")
        return

    origem_fwd = getattr(msg, "forward_origin", None)
    visto_em = origem_fwd.date.astimezone(TZ) if origem_fwd else agora()
    origem = "reencaminhada" if origem_fwd else "link"
    texto = msg.text or msg.caption or ""

    foto = None
    if msg.photo and len(urls) == 1:
        try:
            f = await msg.photo[-1].get_file()
            foto = bytes(await f.download_as_bytearray())
        except Exception as e:
            log.warning("Não consegui descarregar a foto: %s", e)

    # vários links: cada linha com link é uma oferta
    if len(urls) > 1:
        blocos = []
        for linha in texto.splitlines():
            us = [u for u in urls if u in linha]
            if us:
                blocos.append((us[0], linha))
        restantes = [u for u in urls if u not in {b[0] for b in blocos}]
        blocos += [(u, "") for u in restantes]
    else:
        blocos = [(urls[0], texto)]

    for url, bloco in blocos:
        try:
            o = await asyncio.to_thread(motor.montar, url, bloco, foto, visto_em, origem)
        except Exception as e:
            await msg.reply_text(f"❌ Não consegui tratar {url[:60]}: {e}")
            continue

        idade = (agora() - visto_em).total_seconds() / 60
        if origem_fwd and idade > config.max_idade_reencaminhada_min:
            token = secrets.token_hex(4)
            _pendentes[token] = o
            await msg.reply_text(
                f"⏰ Este post tem {int(idade // 60)} h {int(idade % 60)} min — o preço pode já ter mudado.\n"
                "Confirma na Amazon antes de publicar.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("✅ Confirmei — publicar", callback_data=f"forcar:{token}"),
                    InlineKeyboardButton("🗑 Descartar", callback_data=f"drop:{token}")]]))
            continue

        if not o.titulo:
            pergunta = await msg.reply_text(
                f"Qual é o nome do produto ({o.id_produto})? Responde a esta mensagem.\n"
                "Podes juntar o preço, ex.: Auriculares XYZ 19,99€ antes 29,99€",
                reply_markup=ForceReply(selective=True))
            _sem_titulo[pergunta.message_id] = o
            continue

        await _por_na_fila_e_responder(update, o)


# ── botões ──────────────────────────────────────────────────────────

async def botoes(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not _dono(update):
        await q.answer()
        return
    acao, _, arg = q.data.partition(":")
    await q.answer()

    async def marcar(texto):
        try:
            await q.edit_message_text((q.message.text or "") + f"\n\n{texto}")
        except Exception:
            await q.message.reply_text(texto)

    if acao == "rede":
        redes = list(config.redes)
        redes.remove(arg) if arg in redes else redes.append(arg)
        config.guardar_ajuste(redes=redes)
        await q.edit_message_reply_markup(_teclado_redes())
    elif acao in ("ja", "tirar"):
        item = next(((fid, o) for fid, o in db.listar_fila() if str(fid) == arg), None)
        if not item:
            await marcar("ℹ️ Já não está na fila.")
        elif acao == "tirar":
            db.tirar_da_fila(item[0])
            await marcar("🗑 Tirada da fila.")
        else:
            res = await motor.publicar_agora(ctx.bot, *item)
            await marcar("🚀 " + ", ".join(f"{r} {'✅' if e == 'ok' else '❌'}" for r, e in res.items()))
    elif acao in ("forcar", "drop"):
        o = _pendentes.pop(arg, None)
        if not o:
            await marcar("⚠️ Expirou — reencaminha outra vez.")
        elif acao == "drop":
            await marcar("🗑 Descartada.")
        else:
            o.visto_em = agora()
            await marcar("✅ Confirmada.")
            await _por_na_fila_e_responder(update, o)


# ── entradas e saídas do canal (para os links de convite) ─────────

async def membros_canal(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cm = update.chat_member
    if not cm:
        return
    alvo = str(config.chat_id).lstrip("@").lower()
    chat = cm.chat
    if str(chat.id) != str(config.chat_id) and (chat.username or "").lower() != alvo:
        return
    antes, depois = cm.old_chat_member.status, cm.new_chat_member.status
    dentro = ("member", "administrator", "creator", "restricted")
    from . import convites
    if depois in dentro and antes not in dentro:
        convites.registar(cm.new_chat_member.user.id, cm.invite_link.invite_link if cm.invite_link else None, True)
    elif antes in dentro and depois not in dentro:
        convites.registar(cm.new_chat_member.user.id, None, False)


# ── tarefas agendadas ───────────────────────────────────────────────

async def job_fila(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        await motor.tique_fila(ctx.bot)
    except Exception as e:
        log.exception("fila")
        db.registar_erro("fila", str(e))


async def job_busca(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        await motor.ciclo_busca(ctx.bot)
    except Exception as e:
        log.exception("busca")
        db.registar_erro("busca", str(e))


async def job_top10(ctx: ContextTypes.DEFAULT_TYPE):
    if config.pausado:
        return
    r = await motor.top10(ctx.bot)
    await motor.avisar_dono(ctx.bot, "🏆 " + r)


async def job_story(ctx: ContextTypes.DEFAULT_TYPE):
    if config.pausado:
        return
    r = await motor.story_automatica(ctx.bot, top3=bool(ctx.job.data))
    log.info("Story: %s", r)


async def job_kit_story(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        await motor.kit_story(ctx.bot)
    except Exception as e:
        log.warning("kit story: %s", e)


async def job_reel(ctx: ContextTypes.DEFAULT_TYPE):
    if config.pausado:
        return
    from . import reels, convites
    try:
        if not convites.link_de("Reels"):
            await convites.criar(ctx.bot, "Reels")
        reels._LINK_TG[0] = convites.link_de("Reels")
    except Exception as e:
        log.warning("link Reels: %s", e)
    try:
        log.info("%s", await asyncio.to_thread(reels.publicar_auto))
    except Exception as e:
        log.warning("reel: %s", e)


async def job_resumo(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        await motor.resumo_diario(ctx.bot)
    except Exception as e:
        log.warning("resumo: %s", e)


async def job_copia(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        log.info("Cópia de segurança: %s", await asyncio.to_thread(motor.copia_seguranca))
    except Exception as e:
        log.warning("cópia: %s", e)


async def job_engajamento(ctx: ContextTypes.DEFAULT_TYPE):
    from . import redes
    try:
        await redes.recolher(ctx.bot)
    except Exception as e:
        log.warning("engajamento: %s", e)


async def job_tarefas(ctx: ContextTypes.DEFAULT_TYPE):
    from . import marketing
    t = marketing.tarefas_de_hoje()
    if t:
        await motor.avisar_dono(ctx.bot, "🎯 <b>Marketing de hoje</b>\n\n" + "\n".join(f"☐ {x}" for x in t) +
                                "\n\nMarca como feito na app › Marketing.", parse_mode="HTML")


async def job_concorrencia(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        n = await canais.medir_concorrencia()
        if n:
            log.info("Concorrência: membros de %s canais guardados", n)
    except Exception as e:
        log.info("Concorrência: %s", e)


async def job_site(ctx: ContextTypes.DEFAULT_TYPE):
    from . import site
    try:
        r = await asyncio.to_thread(site.publicar)
        if r.get("enviados"):
            log.info("Site atualizado: %s ficheiros", r["enviados"])
    except Exception as e:
        log.warning("site: %s", e)
        db.registar_erro("site", str(e))


def _avisar_systemd(msg: bytes = b"WATCHDOG=1") -> None:
    """Diz ao systemd que o bot está vivo (só no servidor, com WatchdogSec). Sem efeito no PC."""
    import os
    import socket
    alvo = os.environ.get("NOTIFY_SOCKET")
    if not alvo:
        return
    try:
        if alvo.startswith("@"):
            alvo = "\0" + alvo[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.connect(alvo)
            s.sendall(msg)
    except Exception:
        pass


async def job_batimento(ctx: ContextTypes.DEFAULT_TYPE):
    """Avisa um serviço externo (ex.: healthchecks.io) de que o bot está vivo.
    Se o bot parar, esse serviço manda-te um alerta (email/Telegram) — funciona mesmo com o bot morto."""
    _avisar_systemd()
    import gc
    gc.collect()
    if not config.healthcheck_url:
        return
    import requests
    try:
        r = await asyncio.to_thread(requests.get, config.healthcheck_url, timeout=15)
        if not r.ok:
            log.warning("Alerta (healthcheck) respondeu %s", r.status_code)
    except Exception as e:
        log.warning("Alerta (healthcheck) falhou: %s", e)


async def job_metricas(ctx: ContextTypes.DEFAULT_TYPE):
    await motor.recolher_metricas(ctx.bot)


async def _ao_arrancar(app: Application):
    await app.bot.set_my_commands([
        BotCommand("estado", "Métricas"), BotCommand("fila", "O que vai sair"),
        BotCommand("ritmo", "Minutos entre posts"), BotCommand("pausa", "Parar"),
        BotCommand("retomar", "Voltar a publicar"), BotCommand("redes", "Onde publicar"),
        BotCommand("top10", "Top 10 de hoje"), BotCommand("nota", "Nova nota"),
        BotCommand("notas", "Notas por fazer"), BotCommand("diagnostico", "Algo não sai?"),
        BotCommand("ajuda", "Ajuda")])
    from . import ocr, painel
    painel.ligar_bot(app.bot, asyncio.get_running_loop())
    from . import canais
    asyncio.get_running_loop().create_task(canais.iniciar(app.bot))
    ligado = await asyncio.to_thread(ocr.disponivel)
    log.info("Leitura do preço nas imagens: %s", "ligada" if ligado else "indisponível neste PC")
    falta = verificar()
    try:                                   # anúncio único (fixado) dos alertas personalizados
        if not db.ler_estado("anuncio_alertas"):
            u = app.bot.username
            m = await app.bot.send_message(config.chat_id, (
                "🔔 <b>NOVO: alertas personalizados!</b>\n\n"
                "Procuras algo em concreto? Diz-me o quê e o preço máximo, e aviso-te <b>em privado</b> "
                "assim que aparecer em promoção.\n\n"
                f"👉 Fala comigo: @{u}\n"
                "Escreve por exemplo: <i>air fryer até 60€</i> ou <i>lego</i>"), parse_mode="HTML")
            try:
                await app.bot.pin_chat_message(config.chat_id, m.message_id, disable_notification=True)
            except Exception:
                pass
            db.gravar_estado("anuncio_alertas", "1")
    except Exception as e:
        log.warning("anúncio alertas: %s", e)
    txt = "🟢 Bot ligado." + (("\n\nFalta configurar:\n• " + "\n• ".join(falta)) if falta else "")
    await motor.avisar_dono(app.bot, txt)


def rodar():
    if not config.bot_token:
        raise SystemExit("Falta TELEGRAM_BOT_TOKEN no ficheiro .env — vê o LEIA-ME.")
    app = Application.builder().token(config.bot_token).post_init(_ao_arrancar).build()
    for nome, fn in (("start", cmd_start), ("id", cmd_id), ("ajuda", cmd_ajuda), ("help", cmd_ajuda),
                     ("fila", cmd_fila), ("ritmo", cmd_ritmo), ("pausa", cmd_pausa),
                     ("retomar", cmd_retomar), ("redes", cmd_redes), ("top10", cmd_top10),
                     ("nota", cmd_nota), ("notas", cmd_notas), ("feito", cmd_feito),
                     ("limparfila", cmd_limparfila), ("estado", cmd_estado),
                     ("diagnostico", cmd_diagnostico), ("alerta", cmd_alerta), ("alertas", cmd_alertas),
                     ("apagar", cmd_apagar)):
        app.add_handler(CommandHandler(nome, fn))
    app.add_handler(CallbackQueryHandler(botoes))
    app.add_handler(ChatMemberHandler(membros_canal, ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND &
                                   (filters.TEXT | filters.CAPTION | filters.PHOTO), receber))

    jq = app.job_queue
    jq.run_repeating(job_fila, interval=20, first=10)
    if config.intervalo_busca_minutos > 0 and (config.fonte_ali.get("ativa") or config.fonte_amazon.get("ativa")):
        jq.run_repeating(job_busca, interval=config.intervalo_busca_minutos * 60, first=60)
    if config.top10_ativo:
        h, m = (int(x) for x in config.top10_hora.split(":"))
        jq.run_daily(job_top10, dtime(h, m, tzinfo=TZ))
    jq.run_daily(job_metricas, dtime(23, 50, tzinfo=TZ))
    for i, hora in enumerate(config.stories_horas):
        h, m = (int(x) for x in hora.split(":"))
        ultima = i == len(config.stories_horas) - 1
        jq.run_daily(job_story, dtime(h, m, tzinfo=TZ), data=ultima)   # a última do dia é o Top 3
    h, m = (int(x) for x in config.kit_story_hora.split(":"))
    jq.run_daily(job_kit_story, dtime(h, m, tzinfo=TZ))
    for h, m in ((12, 40), (18, 40), (21, 40)):
        jq.run_daily(job_reel, dtime(h, m, tzinfo=TZ))
    jq.run_daily(job_resumo, dtime(23, 35, tzinfo=TZ))
    jq.run_daily(job_copia, dtime(4, 10, tzinfo=TZ))
    jq.run_repeating(job_engajamento, interval=3 * 3600, first=120)
    jq.run_daily(job_tarefas, dtime(9, 5, tzinfo=TZ))
    jq.run_repeating(job_batimento, interval=300, first=30)
    jq.run_repeating(job_site, interval=3600, first=300)
    jq.run_repeating(job_concorrencia, interval=6 * 3600, first=600)

    log.info("Bot a correr — fala com ele no privado do Telegram")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=False)
