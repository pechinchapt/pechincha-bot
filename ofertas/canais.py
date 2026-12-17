"""Ler automaticamente os canais de promoções que segues (ex.: Descontos Dibbs).

Usa a TUA conta do Telegram (só para ler) através da API oficial do Telegram
(my.telegram.org). Cada promoção nova da Amazon.es num canal escolhido é
convertida para o teu link de afiliado, com o preço lido da imagem, e vai para a fila.

A sessão fica em data/leitor.session — é como estares com sessão iniciada no
Telegram: não partilhes esse ficheiro. Para terminar: painel › Integrações › Sair,
ou no telemóvel: Definições › Dispositivos.
"""
import asyncio
import logging
import sys
from datetime import timedelta

from . import db, motor
from .config import DATA_DIR, agora, config, gravar_env
from .sources import amazon

log = logging.getLogger("ofertas.canais")

_cliente = None
_bot = None
_pendente = {}          # telefone, phone_code_hash durante o início de sessão
_estado = {"ligado": False, "conta": None, "erro": None, "vistas": 0, "aceites": 0}


def _telethon():
    try:
        import telethon  # noqa: F401
    except ImportError:
        import importlib
        import subprocess
        log.info("A instalar a leitura de canais (só desta vez)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "telethon"],
                       check=True, timeout=300, capture_output=True)
        importlib.invalidate_caches()
    import telethon
    return telethon


def estado() -> dict:
    return {**_estado, "configurado": bool(config.tg_api_id and config.tg_api_hash),
            "canais": config.canais_seguir, "ativo": config.canais_ativo}


async def _novo_cliente():
    global _cliente
    telethon = await asyncio.to_thread(_telethon)
    if _cliente is None:
        _cliente = telethon.TelegramClient(str(DATA_DIR / "leitor"), int(config.tg_api_id), config.tg_api_hash,
                                           device_model="Pechincha PT", app_version="1.0")
    if not _cliente.is_connected():
        await _cliente.connect()
    return _cliente


async def iniciar(bot) -> None:
    """Chamado no arranque do bot: liga-se se já houver sessão iniciada."""
    global _bot
    _bot = bot
    if not (config.tg_api_id and config.tg_api_hash):
        return
    try:
        c = await _novo_cliente()
        if not await c.is_user_authorized():
            _estado.update(ligado=False, erro="falta iniciar sessão (painel › Integrações)")
            return
        await _ativar(c)
    except Exception as e:
        log.exception("canais")
        _estado.update(ligado=False, erro=str(e))


async def _ativar(c):
    from telethon import events
    eu = await c.get_me()
    _estado.update(ligado=True, erro=None, conta=(eu.first_name or "") + (f" (@{eu.username})" if eu.username else ""))
    if not getattr(c, "_pechincha_handler", False):
        c.add_event_handler(_nova_mensagem, events.NewMessage())
        c._pechincha_handler = True
    log.info("A ler canais com a conta %s: %s", _estado["conta"], config.canais_seguir or "(nenhum escolhido)")


# ── início de sessão (pedido pelo painel) ──────────────────────────

async def enviar_codigo(api_id: str, api_hash: str, telefone: str) -> dict:
    global _cliente
    if api_id and api_hash:
        if (api_id, api_hash) != (config.tg_api_id, config.tg_api_hash):
            gravar_env({"TELEGRAM_API_ID": api_id.strip(), "TELEGRAM_API_HASH": api_hash.strip()})
            if _cliente:
                await _cliente.disconnect()
                _cliente = None
    if not (config.tg_api_id and config.tg_api_hash):
        raise RuntimeError("falta o api_id e o api_hash (my.telegram.org › API development tools)")
    c = await _novo_cliente()
    if await c.is_user_authorized():
        await _ativar(c)
        return {"ja_ligado": True, "conta": _estado["conta"]}
    r = await c.send_code_request(telefone.strip())
    _pendente.update(telefone=telefone.strip(), hash=r.phone_code_hash)
    return {"codigo_enviado": True}


async def entrar(codigo: str, palavra_passe: str = "") -> dict:
    from telethon.errors import SessionPasswordNeededError
    c = await _novo_cliente()
    try:
        if codigo:
            await c.sign_in(_pendente.get("telefone"), codigo.strip(), phone_code_hash=_pendente.get("hash"))
        elif palavra_passe:
            await c.sign_in(password=palavra_passe)
    except SessionPasswordNeededError:
        if not palavra_passe:
            return {"precisa_palavra_passe": True}
        await c.sign_in(password=palavra_passe)
    _pendente.clear()
    await _ativar(c)
    return {"ok": True, "conta": _estado["conta"]}


async def sair() -> dict:
    global _cliente
    if _cliente:
        try:
            await _cliente.log_out()
        except Exception:
            pass
        _cliente = None
    _estado.update(ligado=False, conta=None)
    return {"ok": True}


async def listar_canais() -> list[dict]:
    c = await _novo_cliente()
    if not await c.is_user_authorized():
        raise RuntimeError("inicia sessão primeiro")
    lista = []
    async for d in c.iter_dialogs(limit=300):
        if d.is_channel and not d.is_group:
            lista.append({"id": d.id, "nome": d.name, "seguir": d.id in config.canais_seguir})
    return lista


# ── membros dos canais concorrentes ────────────────────────────────

_PALAVRAS_PROMO = ("descont", "promo", "cup", "ofert", "pechinch", "achad", "dicas", "poup", "saldo")


def _tabela_concorrencia():
    from . import db
    with db._conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS concorrencia (dia TEXT, canal INTEGER, nome TEXT, membros INTEGER,"
                  " atualizado TEXT, PRIMARY KEY (dia, canal))")
    return db._conn


async def medir_concorrencia() -> int:
    """Guarda (1 valor por dia, o último) o número de membros dos canais de promoções que a conta segue."""
    if not _estado.get("ligado"):
        return 0
    from telethon.tl.functions.channels import GetFullChannelRequest
    c = await _novo_cliente()
    conn = _tabela_concorrencia()
    hoje, agora_txt, n = agora().date().isoformat(), agora().isoformat(timespec="minutes"), 0
    async for d in c.iter_dialogs(limit=300):
        if not (d.is_channel and not d.is_group):
            continue
        if d.id not in config.canais_seguir and not any(k in (d.name or "").lower() for k in _PALAVRAS_PROMO):
            continue
        if "pechincha pt" in (d.name or "").lower() or str(d.id) == str(config.chat_id):
            continue
        try:
            membros = getattr(d.entity, "participants_count", None)
            if not membros:
                membros = (await c(GetFullChannelRequest(d.entity))).full_chat.participants_count
        except Exception as e:
            log.info("concorrência: %s sem contagem (%s)", d.name, e)
            continue
        with conn() as db_c:
            db_c.execute("INSERT OR REPLACE INTO concorrencia VALUES (?,?,?,?,?)", (hoje, d.id, d.name, int(membros), agora_txt))
        n += 1
    return n


def concorrencia(datas: list[str]) -> list[dict]:
    conn = _tabela_concorrencia()
    with conn() as c:
        rows = c.execute("SELECT dia, canal, nome, membros FROM concorrencia WHERE dia >= ? ORDER BY dia",
                         ((agora().date() - __import__("datetime").timedelta(days=30)).isoformat(),)).fetchall()
    por = {}
    for dia, canal, nome, m in rows:
        if "pechincha pt" in (nome or "").lower():
            continue
        x = por.setdefault(canal, {"canal": canal, "nome": nome, "dias": {}})
        x["nome"] = nome
        x["dias"][dia] = m
    hoje = agora().date()
    out = []
    for x in por.values():
        ds = x.pop("dias")
        ult = ds[max(ds)]

        def antes(k):
            alvo = (hoje - __import__("datetime").timedelta(days=k)).isoformat()
            ant = [d for d in ds if d <= alvo]
            return ult - ds[max(ant)] if ant else None
        x.update(membros=ult, d1=antes(1), d7=antes(7), d30=antes(30), serie=[ds.get(d) for d in datas],
                 seguido=x["canal"] in config.canais_seguir)
        out.append(x)
    return sorted(out, key=lambda x: -x["membros"])


# ── receber as promoções ───────────────────────────────────────────

def _texto_e_links(msg) -> tuple[str, list[str]]:
    from telethon.tl.types import MessageEntityTextUrl, MessageEntityUrl
    texto = msg.message or ""
    links = []
    for ent, txt in (msg.get_entities_text() or []):
        if isinstance(ent, MessageEntityTextUrl):
            links.append(ent.url)
        elif isinstance(ent, MessageEntityUrl):
            links.append(txt if txt.startswith("http") else "https://" + txt)
    # botões por baixo do post (ex.: "Ver oferta")
    for linha in (getattr(msg, "buttons", None) or []):
        for b in linha:
            if getattr(b, "url", None):
                links.append(b.url)
    return texto, links


def _publicadas_ultima_hora() -> int:
    desde = agora() - timedelta(hours=1)
    n = sum(1 for p in db.publicadas_desde(desde) if (p["origem"] or "").startswith("canal"))
    n += sum(1 for _, o in db.listar_fila() if o.origem.startswith("canal"))
    return n


_IGNORAR = ("t.me", "telegram.me", "instagram.com", "facebook.com", "whatsapp.com", "chat.whatsapp", "youtube.com", "tiktok.com")


def _links_que_levam_a_amazon(links: list[str]) -> list[str]:
    """Muitos canais usam links próprios (ex.: site.pt/go/123) que redirecionam para a Amazon.
    Segue os redirecionamentos (só cabeçalhos, sem abrir páginas) e devolve os que acabam na amazon.es."""
    out = []
    for u in links:
        if any(d in u for d in _IGNORAR):
            continue
        try:
            final = amazon.expandir(u, saltos=6)
        except Exception:
            continue
        if "amazon.es" in final and amazon.asin_de(final):
            out.append(final)
            break
        if len(out) == 0 and links.index(u) >= 2:
            break
    return out


async def _nova_mensagem(evento):
    try:
        if not config.canais_ativo or evento.chat_id not in config.canais_seguir:
            return
        msg = evento.message
        texto, links = _texto_e_links(msg)
        links += [u for u in motor.extrair_urls(texto) if u not in links]
        amz = [u for u in links if amazon.e_link(u)]
        if not amz:
            amz = await asyncio.to_thread(_links_que_levam_a_amazon, links)
        if not amz:
            from urllib.parse import urlparse
            dominios = sorted({urlparse(u).netloc for u in links})[:4]
            log.info("Canal %s: sem link Amazon (links: %s) %s", getattr(evento.chat, "title", evento.chat_id),
                     ", ".join(dominios) or "nenhum", (texto or "").replace("\n", " ")[:60])
            return
        _estado["vistas"] += 1
        if _publicadas_ultima_hora() >= config.canais_max_hora:
            log.info("Limite de %d/hora atingido — ignorada", config.canais_max_hora)
            motor.contar_ignorada("limite")
            return
        foto = None
        if msg.photo:
            foto = await msg.download_media(bytes)
        canal = getattr(evento.chat, "title", "canal")
        o = await asyncio.to_thread(motor.montar, amz[0], texto, foto, msg.date.astimezone(agora().tzinfo),
                                    f"canal:{canal}"[:40])
        motivo = motor.motivo_recusa(o, automatica=False)
        if not motivo and config.canais_desconto_min and (o.desconto or 0) < config.canais_desconto_min:
            motivo = f"desconto abaixo de {config.canais_desconto_min}%"
        if motivo:
            log.info("Canal %s: ignorada (%s) %s", canal, motivo, o.titulo[:50])
            motor.contar_ignorada(motivo)
            return
        if db.por_na_fila(o):
            _estado["aceites"] += 1
            log.info("Canal %s → fila: %s %s", canal, o.titulo[:60], o.preco)
            if _bot:
                await motor.tique_fila(_bot)
    except Exception as e:
        log.exception("canal")
        db.registar_erro("canais", str(e))
