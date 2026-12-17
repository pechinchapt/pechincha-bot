"""Métricas de engajamento de cada rede (para a aba "Redes sociais").

- Telegram: membros + visualizações, partilhas e reações de cada post do canal
  (as visualizações só se conseguem ler com a sessão de leitura de canais).
- Facebook: seguidores + reações, comentários e partilhas dos posts da Página.
- Instagram: seguidores + gostos e comentários de cada post.
Guarda o último resultado em data/engajamento.json (a aba abre logo, sem esperar).
"""
import asyncio
import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta

from . import db
from .config import DATA_DIR, TZ, agora, config

log = logging.getLogger("ofertas.redes")
_FICHEIRO = DATA_DIR / "engajamento.json"


def ultimo() -> dict:
    try:
        return json.loads(_FICHEIRO.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def _primeira_linha(t: str | None, n: int = 70) -> str:
    for l in (t or "").splitlines():
        l = l.strip()
        if l:
            return l[:n]
    return "(sem texto)"


def _resumo(posts: list[dict], seguidores: int | None, campo_alcance: str | None) -> dict:
    """Totais, médias, taxa de engajamento, top posts e melhores horas (últimos 7 dias)."""
    limite = agora() - timedelta(days=7)
    semana = [p for p in posts if p["quando"] >= limite.isoformat()]
    inter = [p["interacoes"] for p in semana]
    alcance = [p.get(campo_alcance) or 0 for p in semana] if campo_alcance else []
    por_hora = defaultdict(list)
    for p in posts:
        h = int(p["quando"][11:13])
        por_hora[h].append((p.get(campo_alcance) or 0) if campo_alcance else p["interacoes"])
    horas = sorted(((h, round(sum(v) / len(v), 1)) for h, v in por_hora.items() if v), key=lambda x: x[1], reverse=True)
    taxa = None
    if seguidores and semana:
        base = (sum(alcance) / len(alcance)) if campo_alcance and any(alcance) else seguidores
        if base:
            taxa = round(100 * (sum(inter) / len(semana)) / base, 2)
    return {
        "seguidores": seguidores,
        "posts_7d": len(semana),
        "interacoes_7d": sum(inter),
        "media_interacoes": round(sum(inter) / len(semana), 1) if semana else 0,
        "alcance_7d": sum(alcance) if campo_alcance else None,
        "media_alcance": round(sum(alcance) / len(alcance), 1) if alcance else None,
        "taxa_engajamento": taxa,
        "melhores_horas": horas[:3],
        "top": sorted(posts, key=lambda p: ((p.get(campo_alcance) or 0) if campo_alcance else 0) + p["interacoes"] * 10,
                      reverse=True)[:5],
        "por_dia": _por_dia(posts, campo_alcance),
    }


def _por_dia(posts, campo):
    dias = {(agora() - timedelta(days=6 - i)).date().isoformat(): 0 for i in range(7)}
    for p in posts:
        d = p["quando"][:10]
        if d in dias:
            dias[d] += (p.get(campo) or 0) if campo else p["interacoes"]
    return dias


async def _telegram(bot) -> dict:
    res = {"ligado": True}
    try:
        from . import convites
        res["seguidores"] = convites.reais(await bot.get_chat_member_count(config.chat_id))
    except Exception as e:
        res["erro"] = str(e)
    from . import canais
    c = canais._cliente
    if not c or not await c.is_user_authorized():
        res["aviso"] = "Para ver visualizações por post, liga a leitura de canais (Integrações)."
        res.update(_resumo([], res.get("seguidores"), "views"))
        return res
    posts = []
    canal = await c.get_entity(config.chat_id)
    usuario = getattr(canal, "username", None)
    async for m in c.iter_messages(canal, limit=150):
        if not (m.message or m.photo):
            continue
        reacoes = sum(r.count for r in (m.reactions.results if m.reactions else []))
        posts.append({
            "id": m.id, "texto": _primeira_linha(m.message), "quando": m.date.astimezone(TZ).isoformat(),
            "views": m.views or 0, "partilhas": m.forwards or 0, "reacoes": reacoes,
            "interacoes": (m.forwards or 0) + reacoes,
            "link": f"https://t.me/{usuario}/{m.id}" if usuario else None,
        })
    res.update(_resumo(posts, res.get("seguidores"), "views"))
    return res


def _facebook() -> dict:
    from .publicador import _graph
    tk = config.fb_page_token
    pag = _graph("GET", config.fb_page_id, params={"fields": "followers_count,fan_count,name", "access_token": tk})
    campos = ("id,message,created_time,permalink_url,shares,"
              "reactions.summary(total_count).limit(0),comments.summary(total_count).limit(0)")
    try:
        d = _graph("GET", f"{config.fb_page_id}/posts", params={"fields": campos, "limit": 60, "access_token": tk})
    except RuntimeError:
        # sem a permissão pages_read_user_content: lê um a um os posts que o bot publicou
        ids = json.loads(db.ler_estado("fb_posts") or "[]")[-60:]
        dados = []
        for pid in reversed(ids):
            try:
                dados.append(_graph("GET", pid, params={"fields": campos, "access_token": tk}))
            except RuntimeError:
                continue
        d = {"data": dados}
    posts = []
    for p in d.get("data", []):
        r = ((p.get("reactions") or {}).get("summary") or {}).get("total_count", 0)
        c = ((p.get("comments") or {}).get("summary") or {}).get("total_count", 0)
        s = (p.get("shares") or {}).get("count", 0)
        quando = datetime.fromisoformat(p["created_time"].replace("+0000", "+00:00")).astimezone(TZ).isoformat()
        posts.append({"id": p["id"], "texto": _primeira_linha(p.get("message")), "quando": quando,
                      "reacoes": r, "comentarios": c, "partilhas": s, "interacoes": r + c + s,
                      "link": p.get("permalink_url")})
    res = {"ligado": True, "nome": pag.get("name")}
    res.update(_resumo(posts, pag.get("followers_count") or pag.get("fan_count"), None))
    return res


def _instagram() -> dict:
    from .publicador import _graph
    tk = config.fb_page_token
    conta = _graph("GET", config.ig_user_id, params={"fields": "followers_count,media_count,username", "access_token": tk})
    d = _graph("GET", f"{config.ig_user_id}/media", params={
        "fields": "id,caption,timestamp,like_count,comments_count,permalink,media_type", "limit": 60, "access_token": tk})
    posts = []
    for p in d.get("data", []):
        l, c = p.get("like_count", 0) or 0, p.get("comments_count", 0) or 0
        quando = datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00")).astimezone(TZ).isoformat()
        posts.append({"id": p["id"], "texto": _primeira_linha(p.get("caption")), "quando": quando,
                      "gostos": l, "comentarios": c, "interacoes": l + c, "link": p.get("permalink")})
    res = {"ligado": True, "nome": "@" + (conta.get("username") or ""), "total_posts": conta.get("media_count")}
    res.update(_resumo(posts, conta.get("followers_count"), None))
    res["stories_hoje"] = db.contar_hoje("stories")
    return res


async def recolher(bot) -> dict:
    out = {"atualizado": agora().isoformat(timespec="minutes")}
    if bot is not None:
        try:
            out["telegram"] = await _telegram(bot)
        except Exception as e:
            log.warning("engajamento TG: %s", e)
            out["telegram"] = {"ligado": False, "erro": str(e)}
    for nome, fn, ligado in (("facebook", _facebook, config.tem_facebook), ("instagram", _instagram, config.tem_instagram)):
        if not ligado:
            out[nome] = {"ligado": False}
            continue
        try:
            out[nome] = await asyncio.to_thread(fn)
        except Exception as e:
            log.warning("engajamento %s: %s", nome, e)
            out[nome] = {"ligado": False, "erro": str(e)}
    _FICHEIRO.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    db.guardar_metricas(membros_tg=(out.get("telegram") or {}).get("seguidores"),
                        seguidores_fb=(out.get("facebook") or {}).get("seguidores"),
                        seguidores_ig=(out.get("instagram") or {}).get("seguidores"))
    return out
