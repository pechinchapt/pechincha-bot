"""Publica uma oferta no Telegram, Facebook e Instagram.

Instagram só aceita imagens por URL pública: o bot envia a imagem para a Página
de Facebook (como foto, publicada ou escondida) e usa o endereço que o Facebook
devolve. Assim não precisas de servidor de imagens.
"""
import asyncio
import logging
import time

import requests
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions
from telegram.constants import ParseMode

from . import cartao, db, textos
from .config import config
from .models import Oferta

log = logging.getLogger("ofertas.publicador")


def _graph(metodo: str, caminho: str, **kw) -> dict:
    url = f"https://graph.facebook.com/{config.graph_versao}/{caminho}"
    kw.setdefault("timeout", 60)
    for tentativa in range(3):          # falhas de rede / erros temporários da Meta: tenta outra vez
        try:
            r = requests.request(metodo, url, **kw)
        except requests.RequestException:
            if tentativa == 2:
                raise
            time.sleep(3 * (tentativa + 1))
            continue
        if r.status_code < 500:
            break
        time.sleep(3 * (tentativa + 1))
    try:
        dados = r.json()
    except ValueError:
        dados = {}
    if r.status_code != 200 or "error" in dados:
        erro = (dados.get("error") or {}).get("message") or r.text[:200]
        raise RuntimeError(f"Meta: {erro}")
    return dados


def teclado(o: Oferta) -> InlineKeyboardMarkup:
    linha = [InlineKeyboardButton("🛒 Ver oferta", url=o.link_para("telegram"))]
    if config.botao_comparar:
        linha.append(InlineKeyboardButton("🔎 Comparar preços", url=textos.link_comparar(o)))
    return InlineKeyboardMarkup([linha])


async def telegram(bot: Bot, o: Oferta, imagem: bytes, chat_id=None, markup=None) -> int:
    msg = await bot.send_photo(chat_id or config.chat_id, imagem, caption=textos.telegram(o),
                               parse_mode=ParseMode.HTML, reply_markup=markup or teclado(o))
    return msg.message_id


def _foto_facebook(imagem: bytes, mensagem: str, publicar: bool) -> dict:
    return _graph("POST", f"{config.fb_page_id}/photos",
                  data={"message": mensagem, "published": "true" if publicar else "false",
                        "access_token": config.fb_page_token},
                  files={"source": ("oferta.jpg", imagem, "image/jpeg")})


def _url_da_foto(foto_id: str) -> str:
    # fotos "não publicadas" às vezes demoram uns segundos a existir do lado da Meta
    ultimo = None
    for tentativa in range(6):
        try:
            d = _graph("GET", foto_id, params={"fields": "images", "access_token": config.fb_page_token})
            imgs = sorted(d.get("images") or [], key=lambda i: i.get("width", 0), reverse=True)
            if imgs:
                return imgs[0]["source"]
        except RuntimeError as e:
            ultimo = e
        time.sleep(3 + tentativa * 2)
    raise ultimo or RuntimeError("o Facebook não devolveu o endereço da imagem")


def _url_publico(imagem: bytes) -> str:
    """URL público da imagem para o Instagram: tenta pela Meta; se falhar, põe-na no GitHub (raw)."""
    try:
        f = _foto_facebook(imagem, "", publicar=False)
        return _url_da_foto(f["id"])
    except RuntimeError as e:
        if not (config.github_token and config.github_repo):
            raise
        import hashlib
        from . import site
        nome = "ig/" + hashlib.sha1(imagem).hexdigest()[:16] + ".jpg"
        site._enviar(nome, imagem, {})
        log.info("Imagem do Instagram servida pelo GitHub (a Meta falhou: %s)", e)
        return f"https://raw.githubusercontent.com/{config.github_repo}/main/{nome}"


def _instagram(url_imagem: str, legenda: str) -> str:
    c = _graph("POST", f"{config.ig_user_id}/media",
               data={"image_url": url_imagem, "caption": legenda, "access_token": config.fb_page_token})
    cid = c["id"]
    for _ in range(20):                      # o Instagram processa a imagem antes de publicar
        try:
            st = _graph("GET", cid, params={"fields": "status_code", "access_token": config.fb_page_token})
        except RuntimeError:
            time.sleep(3)
            continue
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError("o Instagram recusou a imagem")
        time.sleep(3)
    return _graph("POST", f"{config.ig_user_id}/media_publish",
                  data={"creation_id": cid, "access_token": config.fb_page_token})["id"]


def facebook_e_instagram(o: Oferta, imagem: bytes, redes: list[str]) -> dict:
    res = {}
    quer_fb = "facebook" in redes and config.tem_facebook
    quer_ig = "instagram" in redes and config.tem_instagram
    foto_id = None
    if quer_fb or quer_ig:
        try:
            f = _foto_facebook(imagem, textos.facebook(o), publicar=quer_fb)
            foto_id = f["id"]
            if quer_fb:
                res["facebook"] = "ok"
                if f.get("post_id"):   # guardado para as métricas (a Meta não deixa listar os posts da página)
                    import json as _j
                    ids = _j.loads(db.ler_estado("fb_posts") or "[]")
                    db.gravar_estado("fb_posts", _j.dumps((ids + [f["post_id"]])[-150:]))
        except Exception as e:
            if quer_fb:
                res["facebook"] = str(e)
            if quer_ig:
                res["instagram"] = f"sem imagem pública ({e})"
            return res
    if quer_ig and foto_id:
        try:
            try:
                url_ig = _url_da_foto(foto_id)
            except RuntimeError:
                url_ig = _url_publico(imagem)
            _instagram(url_ig, textos.instagram(o))
            res["instagram"] = "ok"
        except Exception as e:
            res["instagram"] = str(e)
    return res


def nota(o: Oferta) -> int:
    """Quão boa é a promoção (para decidir o que vai para o Facebook/Instagram)."""
    n = o.desconto or 0
    if o.minimo_historico:
        n += 15
    if o.cupao:
        n += 5
    if o.preco and o.preco <= 30:
        n += 5          # impulso: produtos baratos vendem mais
    return n


def redes_para(o: Oferta) -> list[str]:
    """Telegram leva tudo; Facebook e Instagram só as melhores, até ao limite do dia."""
    redes = [r for r in config.redes if r == "telegram"]
    n = nota(o)
    if "facebook" in config.redes and n >= config.fb_nota_min and db.publicadas_hoje_em("facebook") < config.fb_por_dia:
        redes.append("facebook")
    if "instagram" in config.redes and n >= config.ig_nota_min and db.publicadas_hoje_em("instagram") < config.ig_por_dia:
        redes.append("instagram")
    return redes


async def publicar(bot: Bot, o: Oferta) -> dict:
    """Publica nas redes certas para esta oferta. Devolve {rede: 'ok' | erro}."""
    imagem = await asyncio.to_thread(cartao.gerar, o)
    redes = redes_para(o)
    res, tg_id = {}, None
    if "telegram" in redes:
        try:
            tg_id = await telegram(bot, o, imagem)
            res["telegram"] = "ok"
        except Exception as e:
            res["telegram"] = str(e)
    if "facebook" in redes or "instagram" in redes:
        res.update(await asyncio.to_thread(facebook_e_instagram, o, imagem, redes))
    for rede, r in res.items():
        if r != "ok":
            db.registar_erro(rede, r)
            log.error("%s: %s", rede, r)
    if any(r == "ok" for r in res.values()):
        db.registar(o, res, tg_id)
        try:
            from . import alertas
            n = await alertas.notificar(bot, o)
            if n:
                log.info("Alertas enviados: %d", n)
        except Exception as e:
            log.warning("alertas: %s", e)
    return res


async def publicar_top10(bot: Bot, itens: list[dict]) -> dict:
    res = {}
    if "telegram" in config.redes:
        try:
            msg = await bot.send_message(config.chat_id, textos.top10(itens), parse_mode=ParseMode.HTML,
                                         link_preview_options=LinkPreviewOptions(is_disabled=True))
            res["telegram"] = "ok"
            if config.top10_fixar:
                anterior = db.ler_estado("top10_msg")
                if anterior:
                    try:
                        await bot.unpin_chat_message(config.chat_id, int(anterior))
                    except Exception:
                        pass
                await bot.pin_chat_message(config.chat_id, msg.message_id, disable_notification=True)
                db.gravar_estado("top10_msg", str(msg.message_id))
        except Exception as e:
            res["telegram"] = str(e)
            db.registar_erro("telegram", f"top10: {e}")
    if "facebook" in config.redes and config.tem_facebook:
        try:
            await asyncio.to_thread(_graph, "POST", f"{config.fb_page_id}/feed",
                                    data={"message": textos.top10(itens, "facebook"),
                                          "access_token": config.fb_page_token})
            res["facebook"] = "ok"
        except Exception as e:
            res["facebook"] = str(e)
            db.registar_erro("facebook", f"top10: {e}")
    return res


# ── Instagram Stories (a API não deixa pôr o sticker de link: o CTA manda para a bio) ──

def publicar_story(imagem: bytes) -> str:
    if not config.tem_instagram:
        raise RuntimeError("Instagram não está ligado")
    url = _url_publico(imagem)
    c = _graph("POST", f"{config.ig_user_id}/media",
               data={"image_url": url, "media_type": "STORIES", "access_token": config.fb_page_token})
    cid = c["id"]
    for _ in range(20):
        try:
            st = _graph("GET", cid, params={"fields": "status_code", "access_token": config.fb_page_token})
        except RuntimeError:
            time.sleep(3)
            continue
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError("o Instagram recusou a story")
        time.sleep(3)
    return _graph("POST", f"{config.ig_user_id}/media_publish",
                  data={"creation_id": cid, "access_token": config.fb_page_token})["id"]
