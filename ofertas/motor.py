"""O motor: fila de publicação, busca automática, top 10 e métricas.

Porque é que antes demorava quando mandavas várias?
O programa do ambiente de trabalho esperava 10 min entre publicações e só lia
o Telegram de 60 em 60 s — 5 links = quase 1 hora. Aqui o bot recebe na hora
(ligação permanente ao Telegram), a 1.ª sai logo e as seguintes saem de
`minutos_entre_posts` em `minutos_entre_posts` (por omissão 4; muda com /ritmo).
O espaçamento existe de propósito: 10 posts seguidos fazem as pessoas
silenciarem o canal e o Facebook/Instagram tratam rajadas como spam.
"""
import asyncio
import logging
import re
from datetime import datetime, timedelta

from telegram import Bot

from . import db, publicador
from .config import agora, config, dentro_do_horario
from .models import Oferta
from . import leitor
from .sources import aliexpress, amazon
from .utils import extrair_urls, preco_pt

log = logging.getLogger("ofertas.motor")


# ── filtros ─────────────────────────────────────────────────────────

def motivo_recusa(o: Oferta, automatica: bool) -> str | None:
    """None se pode publicar; senão o motivo (mostrado ao dono)."""
    if not o.titulo:
        return "falta o nome do produto"
    if db.ja_publicada(o.uid, config.nao_repetir_dias):
        return f"já foi publicada nos últimos {config.nao_repetir_dias} dias"
    if any(p in o.titulo.lower() for p in config.palavras_bloqueadas):
        return "tem uma palavra bloqueada no título"
    if automatica:
        if config.desconto_minimo and (o.desconto or 0) < config.desconto_minimo:
            return f"desconto abaixo de {config.desconto_minimo}%"
        if o.preco and config.preco_minimo and o.preco < config.preco_minimo:
            return "preço abaixo do mínimo"
        if o.preco and config.preco_maximo and o.preco > config.preco_maximo:
            return "preço acima do máximo"
    return None


def preco_velho(o: Oferta) -> bool:
    if not o.visto_em:
        return False
    return agora() - o.visto_em > timedelta(hours=config.max_idade_preco_horas)


# ── fila ────────────────────────────────────────────────────────────

def _ultima_pub() -> datetime | None:
    v = db.ler_estado("ultima_pub")
    return datetime.fromisoformat(v) if v else None


def hora_prevista(posicao: int) -> datetime:
    """Quando sai o item na posição N da fila (1 = o próximo)."""
    base = agora()
    ult = _ultima_pub()
    gap = timedelta(minutes=config.minutos_entre_posts)
    proxima = max(base, ult + gap) if ult else base
    t = proxima + gap * (posicao - 1)
    if not dentro_do_horario(t):
        try:
            h, m = (int(x) for x in config.horario_ativo.split("-")[0].split(":"))
            amanha = (t + timedelta(days=1)) if t.hour >= h else t
            t = amanha.replace(hour=h, minute=m) + gap * (posicao - 1)
        except ValueError:
            pass
    return t


async def avisar_dono(bot: Bot, texto: str, **kw) -> None:
    if not config.owner_id:
        return
    try:
        await bot.send_message(config.owner_id, texto, **kw)
    except Exception as e:
        log.warning("Não consegui avisar o dono: %s", e)


async def publicar_agora(bot: Bot, fid: int, o: Oferta) -> dict:
    db.tirar_da_fila(fid)
    if preco_velho(o):
        await avisar_dono(bot, f"⏰ Não publiquei «{o.titulo[:60]}»: o preço foi visto há mais de "
                               f"{config.max_idade_preco_horas:g} h e pode já não ser verdade.")
        return {}
    res = await publicador.publicar(bot, o)
    db.gravar_estado("ultima_pub", agora().isoformat(timespec="seconds"))
    falhas = {r: e for r, e in res.items() if e != "ok"}
    if falhas:
        txt = "\n".join(f"• {r}: {e[:150]}" for r, e in falhas.items())
        await avisar_dono(bot, f"⚠️ «{o.titulo[:60]}» falhou em:\n{txt}\n\nVê /diagnostico")
    return res


async def tique_fila(bot: Bot) -> None:
    """Corre a cada 20 s: publica o próximo da fila se já passou o intervalo."""
    if config.pausado or not dentro_do_horario():
        return
    ult = _ultima_pub()
    if ult and agora() - ult < timedelta(minutes=config.minutos_entre_posts):
        return
    prontas = db.prontas(90)
    if not prontas:
        return
    # promoções excecionais (nota ≥ 60: desconto enorme ou mínimo histórico forte) furam a fila
    from .publicador import nota
    vip = [x for x in prontas if nota(x[1]) >= 60]
    await publicar_agora(bot, *(vip[0] if vip else prontas[0]))


# ── busca automática (AliExpress e, quando houver acesso, Creators API) ──

def _chave_similar(titulo: str) -> str:
    return " ".join(re.findall(r"\w+", titulo.lower())[:5])


def recolher() -> list[Oferta]:
    todas: list[Oferta] = []
    if config.fonte_ali.get("ativa") and aliexpress.tem_api():
        try:
            todas += aliexpress.buscar_ofertas(int(config.fonte_ali.get("limite", 30)))
        except Exception as e:
            db.registar_erro("aliexpress", str(e))
    if config.fonte_amazon.get("ativa") and amazon.tem_api():
        try:
            todas += amazon.buscar_ofertas()
        except Exception as e:
            db.registar_erro("amazon", str(e))
    for o in todas:
        o.visto_em = o.visto_em or agora()
        o.origem = "auto"
    return todas


async def ciclo_busca(bot: Bot) -> int:
    if config.pausado or not dentro_do_horario():
        return 0
    brutas = await asyncio.to_thread(recolher)
    boas = sorted((o for o in brutas if not motivo_recusa(o, automatica=True)),
                  key=lambda o: o.desconto or 0, reverse=True)
    vistas, n = set(), 0
    for o in boas:
        k = _chave_similar(o.titulo)
        if k in vistas:
            continue
        vistas.add(k)
        if db.por_na_fila(o):
            n += 1
        if n >= config.max_posts_por_busca:
            break
    log.info("Busca: %d recolhidas, %d boas, %d para a fila", len(brutas), len(boas), n)
    return n


# ── top 10 ──────────────────────────────────────────────────────────

def itens_top10() -> list[dict]:
    inicio = agora().replace(hour=0, minute=0, second=0, microsecond=0)
    vistos, itens = set(), []
    for p in sorted(db.publicadas_desde(inicio), key=lambda p: (p["desconto"] or 0), reverse=True):
        if p["uid"] in vistos:
            continue
        vistos.add(p["uid"])
        itens.append(p)
    return itens[:10]


async def top10(bot: Bot, forcar: bool = False) -> str:
    itens = itens_top10()
    if len(itens) < 3 and not forcar:
        return f"Só há {len(itens)} ofertas hoje — o Top 10 precisa de pelo menos 3."
    if not itens:
        return "Ainda não há ofertas publicadas hoje."
    res = await publicador.publicar_top10(bot, itens)
    return "Top 10 publicado: " + ", ".join(f"{r} {'✅' if e == 'ok' else '❌ ' + e[:80]}" for r, e in res.items())


# ── métricas ────────────────────────────────────────────────────────

async def recolher_metricas(bot: Bot) -> dict:
    m = {}
    try:
        m["membros_tg"] = await bot.get_chat_member_count(config.chat_id)
    except Exception as e:
        log.warning("membros TG: %s", e)
    if config.tem_facebook:
        try:
            d = await asyncio.to_thread(publicador._graph, "GET", config.fb_page_id,
                                        params={"fields": "followers_count", "access_token": config.fb_page_token})
            m["seguidores_fb"] = d.get("followers_count")
        except Exception as e:
            log.warning("seguidores FB: %s", e)
    if config.tem_instagram:
        try:
            d = await asyncio.to_thread(publicador._graph, "GET", config.ig_user_id,
                                        params={"fields": "followers_count", "access_token": config.fb_page_token})
            m["seguidores_ig"] = d.get("followers_count")
        except Exception as e:
            log.warning("seguidores IG: %s", e)
    db.guardar_metricas(**m)
    return m


# ── diagnóstico (usado no /diagnostico e no painel) ─────────────────

async def diagnostico(bot: Bot | None) -> list[dict]:
    from .config import verificar
    l = []
    add = lambda ok, t: l.append({"ok": ok, "texto": t})
    for f in verificar():
        add(False, f"Falta: {f}")
    if bot is None:
        add(False, "Bot do Telegram desligado — põe o token em Integrações")
    else:
        try:
            eu = await bot.get_me()
            add(True, f"Bot ligado: @{eu.username}")
            membro = await bot.get_chat_member(config.chat_id, eu.id)
            if membro.status not in ("administrator", "creator"):
                add(False, f"O bot não é administrador de {config.chat_id}")
            else:
                add(bool(getattr(membro, "can_post_messages", False)), f"Pode publicar em {config.chat_id}")
                add(bool(getattr(membro, "can_edit_messages", False)) or None,
                    "Pode fixar mensagens (precisa de 'editar mensagens') — usado no Top 10")
                add(bool(getattr(membro, "can_invite_users", False)) or None,
                    "Pode criar links de convite (precisa de 'convidar utilizadores') — para saber de onde vêm os membros")
        except Exception as e:
            add(False, f"Canal {config.chat_id}: {e}")
    if not config.owner_id:
        add(False, "Ainda não tens dono registado — manda /start ao bot no Telegram")
    if config.tem_facebook:
        try:
            d = await asyncio.to_thread(publicador._graph, "GET", config.fb_page_id,
                                        params={"fields": "name", "access_token": config.fb_page_token})
            add(True, f"Facebook: {d.get('name')}")
        except Exception as e:
            add(False, f"Facebook: {e} — volta a ligar em Integrações")
    if config.tem_instagram:
        try:
            d = await asyncio.to_thread(publicador._graph, "GET", config.ig_user_id,
                                        params={"fields": "username", "access_token": config.fb_page_token})
            add(True, f"Instagram: @{d.get('username')}")
        except Exception as e:
            add(False, f"Instagram: {e}")
    add(None, f"Redes ligadas: {', '.join(config.redes) or 'nenhuma!'}")
    add(dentro_do_horario() or None, f"Horário {config.horario_ativo or '24 h'} — agora {'dentro' if dentro_do_horario() else 'FORA (só publica dentro do horário)'}")
    add(not config.pausado or None, "Pausado — carrega em Retomar" if config.pausado else "A publicar (não está pausado)")
    ult = db.ler_estado("ultima_pub")
    add(None, f"Última publicação: {ult[:16].replace('T', ' ') if ult else 'nunca'}")
    for q, r, m in db.erros_recentes(4):
        add(False, f"Erro {q[5:16].replace('T', ' ')} · {r}: {m[:140]}")
    return l


# ── entrada de links (usado pelo bot e pelo painel) ─────────────────

def montar(url: str, texto: str, foto: bytes | None, visto_em, origem: str) -> Oferta:
    dados = leitor.ler(texto)
    if amazon.e_link(url):
        o = amazon.oferta_de_link(url, **dados)
    else:
        o = aliexpress.converter(url)
        for k, v in dados.items():
            if v and not getattr(o, k, None):
                setattr(o, k, v)
    o.imagem_bytes = foto
    o.visto_em = visto_em
    o.origem = origem
    if foto and not o.preco:
        from . import ocr
        novo, antigo = ocr.precos_da_imagem(foto)
        if novo:
            if antigo and o.desconto_pct:
                calc = round(100 * (1 - novo / antigo))
                if abs(calc - o.desconto_pct) > 3:   # leitura duvidosa: não inventa o preço antigo
                    antigo = None
            o.preco, o.preco_original = novo, antigo or o.preco_original
    return o


def atualizar_preco(fid: int, texto: str) -> Oferta | None:
    """Põe o preço (e o antigo, se vier) num item da fila: '27,96' ou '27,96 71,16'."""
    item = next(((i, o) for i, o in db.listar_fila() if i == fid), None)
    if not item:
        return None
    nums = [float(f"{a}.{b or '00'}") for a, b in re.findall(r"(\d{1,5})(?:[.,](\d{1,2}))?", texto.replace(" €", ""))]
    nums = [n for n in nums if n > 0]
    if not nums:
        raise RuntimeError("não encontrei nenhum preço (ex.: 27,96 ou 27,96 71,16)")
    o = item[1]
    o.preco = nums[0]
    o.preco_original = nums[1] if len(nums) > 1 and nums[1] > nums[0] else None
    if o.preco_original:
        o.desconto_pct = None
    o.visto_em = agora()
    db.atualizar_fila(fid, o)
    return o


def blocos_de_texto(texto: str, urls: list[str]) -> list[tuple[str, str]]:
    """Vários links: cada linha com link é uma oferta."""
    if len(urls) <= 1:
        return [(urls[0], texto)] if urls else []
    blocos = []
    for linha in texto.splitlines():
        us = [u for u in urls if u in linha]
        if us:
            blocos.append((us[0], linha))
    usados = {b[0] for b in blocos}
    return blocos + [(u, "") for u in urls if u not in usados]


async def adicionar_texto(bot: Bot | None, texto: str, titulo_manual: str = "") -> list[dict]:
    """Do painel: cola um ou vários links (com nome/preço opcional). Devolve o resultado de cada um."""
    urls = [u for u in extrair_urls(texto) if amazon.e_link(u) or aliexpress.e_link(u)]
    if not urls:
        return [{"ok": False, "texto": "Não encontrei links da Amazon.es ou do AliExpress."}]
    res = []
    for url, bloco in blocos_de_texto(texto, list(dict.fromkeys(urls))):
        try:
            o = await asyncio.to_thread(montar, url, bloco, None, agora(), "painel")
        except Exception as e:
            res.append({"ok": False, "texto": f"{url[:50]}: {e}"})
            continue
        if not o.titulo and titulo_manual:
            o.titulo = titulo_manual
        motivo = motivo_recusa(o, automatica=False)
        if motivo:
            res.append({"ok": False, "texto": f"{o.titulo[:60] or o.id_produto}: {motivo}"
                        + (" — escreve o nome do produto na mesma linha do link" if "nome" in motivo else "")})
            continue
        if not db.por_na_fila(o):
            res.append({"ok": False, "texto": f"{o.titulo[:60]}: já estava na fila"})
            continue
        p = f" · {preco_pt(o.preco)}" if o.preco else ""
        res.append({"ok": True, "texto": f"Na fila: {o.titulo[:60]}{p}"})
    if bot is not None:
        await tique_fila(bot)
    return res


# ── Stories do Instagram + kit diário com link ──────────────────────

def _melhores_de_hoje(n: int, excluir: set[str] = frozenset()) -> list[dict]:
    from .publicador import nota
    inicio = agora().replace(hour=0, minute=0, second=0, microsecond=0)
    vistos, itens = set(), []
    pubs = db.publicadas_desde(inicio)
    def chave(p):
        return (p["desconto"] or 0) + (5 if p["preco"] and p["preco"] <= 30 else 0)
    for p in sorted(pubs, key=chave, reverse=True):
        if p["uid"] in vistos or p["uid"] in excluir:
            continue
        vistos.add(p["uid"])
        itens.append(p)
    return itens[:n]


def _oferta_de(p: dict) -> Oferta:
    pl, _, idp = p["uid"].partition(":")
    o = Oferta(plataforma=pl, id_produto=idp, titulo=p["titulo"], url_afiliado=p["url"],
               preco=p["preco"], desconto_pct=p["desconto"], visto_em=agora())
    caminho = db._IMGS / f"{p['uid'].replace(':', '_')}.jpg"
    if caminho.exists():
        o.imagem_bytes = caminho.read_bytes()
    return o


async def story_automatica(bot: Bot, top3: bool = False) -> str:
    from . import cartao, publicador
    if not config.tem_instagram or "instagram" not in config.redes:
        return "Instagram desligado"
    if db.contar_hoje("stories") >= config.stories_por_dia:
        return "limite de stories do dia atingido"
    if top3:
        itens = _melhores_de_hoje(3)
        if len(itens) < 3:
            return "ainda não há 3 promoções hoje"
        img = await asyncio.to_thread(cartao.gerar_story_top3, itens)
    else:
        feitas = set((db.ler_estado("stories_uids") or "").split(","))
        itens = _melhores_de_hoje(1, feitas)
        if not itens:
            return "sem promoções novas para story"
        img = await asyncio.to_thread(cartao.gerar_story, _oferta_de(itens[0]))
        db.gravar_estado("stories_uids", ",".join(list(feitas)[-50:] + [itens[0]["uid"]]))
    try:
        await asyncio.to_thread(publicador.publicar_story, img)
    except Exception as e:
        db.registar_erro("instagram", f"story: {e}")
        return f"story falhou: {e}"
    db.somar_hoje("stories")
    return "story publicada"


async def kit_story(bot: Bot) -> None:
    """Manda-te a story da melhor promoção do dia + o link, para publicares com o sticker de link."""
    from . import cartao
    itens = _melhores_de_hoje(1)
    if not itens or not config.owner_id:
        return
    o = _oferta_de(itens[0])
    img = await asyncio.to_thread(cartao.gerar_story, o)
    link = o.link_para("instagram")
    await bot.send_photo(config.owner_id, img, caption=(
        "📲 <b>Story com link (10 segundos)</b>\n\n1. Guarda esta imagem\n2. No Instagram: nova story › escolhe-a\n"
        f"3. Sticker › Link › cola:\n<code>{link}</code>\n4. Publicar\n\n"
        "A API do Instagram não deixa o bot pôr o sticker de link — por isso esta é à mão."),
        parse_mode="HTML")


# ── resumo diário ───────────────────────────────────────────────────

def contar_ignorada(motivo: str) -> None:
    chave = "ign:" + motivo.split(" ")[0][:20]
    db.somar_hoje(chave)


async def resumo_diario(bot: Bot) -> None:
    if not config.owner_id:
        return
    tg, fb, ig = (db.publicadas_hoje_em(r) for r in ("telegram", "facebook", "instagram"))
    st = db.contar_hoje("stories")
    erros = [e for e in db.erros_recentes(20) if e[0][:10] == agora().date().isoformat()]
    ign = []
    for m in ("já", "desconto", "falta", "tem", "preço", "limite"):
        n = db.contar_hoje("ign:" + m)
        if n:
            ign.append(f"{n} {m}")
    try:
        membros = await bot.get_chat_member_count(config.chat_id)
    except Exception:
        membros = "—"
    linhas = [f"🌙 <b>Resumo de hoje</b>", "",
              f"📤 Publicadas: Telegram {tg} · Facebook {fb} · Instagram {ig} · Stories {st}",
              f"👥 Membros no canal: {membros}",
              f"🚫 Ignoradas: {', '.join(ign) if ign else 'nenhuma'}",
              f"⚠️ Erros: {len(erros)}" + (f" (último: {erros[0][1]} — {erros[0][2][:80]})" if erros else ""),
              f"📋 Fica na fila para amanhã: {len(db.listar_fila())}"]
    await avisar_dono(bot, "\n".join(linhas), parse_mode="HTML")


# ── mensagem de boas-vindas fixada no canal ─────────────────────────

BOAS_VINDAS = (
    "👋 <b>Bem-vindo à Pechincha PT!</b>\n\n"
    "Todos os dias partilhamos as melhores promoções da Amazon.es e outras lojas para Portugal.\n\n"
    "✅ Só descontos reais, com o preço e a hora em que foi visto\n"
    "⚡ As promoções acabam depressa — ativa as notificações 🔔\n"
    "🏆 Todas as noites: Top 10 do dia\n\n"
    "📢 Partilha o canal com quem gosta de poupar: {link}\n\n"
    "<i>Alguns links são de afiliado: se comprares, recebemos uma pequena comissão sem pagares mais por isso. "
    "Enquanto Afiliado da Amazon, recebo comissões por compras qualificadas.</i>"
)


async def boas_vindas(bot: Bot) -> str:
    msg = await bot.send_message(config.chat_id, BOAS_VINDAS.format(link=config.link_canal), parse_mode="HTML")
    try:
        await bot.pin_chat_message(config.chat_id, msg.message_id, disable_notification=True)
    except Exception as e:
        return f"Publicada, mas não consegui fixar: {e}"
    return "Mensagem de boas-vindas publicada e fixada ✅"


def prazo_amazon() -> dict:
    from datetime import date
    try:
        inicio = date.fromisoformat(config.amazon_inicio)
    except ValueError:
        inicio = agora().date()
    limite = inicio + timedelta(days=180)
    return {"inicio": inicio.isoformat(), "limite": limite.isoformat(),
            "dias": (limite - agora().date()).days, "vendas": config.vendas_amazon}


# ── cópia de segurança diária (base de dados + definições; os segredos do .env ficam de fora) ──

def copia_seguranca(manter: int = 14) -> str:
    import shutil
    import sqlite3
    import zipfile
    from .config import DATA_DIR
    pasta = DATA_DIR / "copias"
    pasta.mkdir(exist_ok=True)
    nome = pasta / f"pechincha-{agora().strftime('%Y-%m-%d')}.zip"
    tmp = pasta / "tmp.db"
    origem = sqlite3.connect(db._DB)
    destino = sqlite3.connect(tmp)
    origem.backup(destino)
    destino.close()
    origem.close()
    with zipfile.ZipFile(nome, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp, "pechincha.db")
        for f in ("ajustes.json",):
            if (DATA_DIR / f).exists():
                z.write(DATA_DIR / f, f)
    tmp.unlink(missing_ok=True)
    for velho in sorted(pasta.glob("pechincha-*.zip"))[:-manter]:
        velho.unlink(missing_ok=True)
    return str(nome)
