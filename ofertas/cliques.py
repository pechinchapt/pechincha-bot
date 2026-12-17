"""Contador de cliques do site (pechinchapt.github.io).

O site envia um aviso anónimo ao servidor quando alguém clica numa promoção ou no botão do Telegram.
Não guarda IP, cookies nem dados pessoais: só contagens por dia, por produto e se a visita veio do anúncio.
Fica em data/cliques.json (últimos 30 dias).
"""
from __future__ import annotations

import json
import threading
from datetime import timedelta

from .config import DATA_DIR, agora

_F = DATA_DIR / "cliques.json"
_TRANCA = threading.Lock()
_ULTIMOS: dict[str, float] = {}


def _ler() -> dict:
    try:
        return json.loads(_F.read_text(encoding="utf-8"))
    except Exception:
        return {}


def registar(dados: dict, ip: str = "") -> bool:
    uid = str(dados.get("u") or "")[:60]
    titulo = str(dados.get("t") or "")[:90]
    tipo = {"telegram": "telegram", "visita": "visita", "fbgrupo": "fbgrupo"}.get(uid, "produto")
    anuncio = bool(dados.get("a"))
    if not uid:
        return False
    # limite simples contra abusos: 1 clique por IP+produto a cada 5 s (o IP não é guardado)
    chave = f"{ip}|{uid}"
    t = agora().timestamp()
    if t - _ULTIMOS.get(chave, 0) < (1800 if tipo == "visita" else 5):
        return False
    _ULTIMOS[chave] = t
    if len(_ULTIMOS) > 5000:
        _ULTIMOS.clear()
    dia = agora().strftime("%Y-%m-%d")
    with _TRANCA:
        d = _ler()
        x = d.setdefault(dia, {"total": 0, "anuncio": 0, "telegram": 0, "telegram_anuncio": 0, "produtos": {}})
        if tipo == "fbgrupo":
            x["fbgrupo"] = x.get("fbgrupo", 0) + 1
            x["fbgrupo_anuncio"] = x.get("fbgrupo_anuncio", 0) + anuncio
        elif tipo == "visita":
            x["visitas"] = x.get("visitas", 0) + 1
            x["visitas_anuncio"] = x.get("visitas_anuncio", 0) + anuncio
        elif tipo == "telegram":
            x["telegram"] += 1
            x["telegram_anuncio"] += anuncio
        else:
            x["total"] += 1
            x["anuncio"] += anuncio
            if uid in x["produtos"] or len(x["produtos"]) < 400:
                p = x["produtos"].setdefault(uid, {"n": 0, "t": titulo})
                p["n"] += 1
        limite = (agora() - timedelta(days=30)).strftime("%Y-%m-%d")
        d = {k: v for k, v in d.items() if k >= limite}
        _F.parent.mkdir(parents=True, exist_ok=True)
        _F.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return True


def estado() -> dict:
    d = _ler()
    hoje = agora().strftime("%Y-%m-%d")
    h = d.get(hoje, {})
    top = sorted(h.get("produtos", {}).values(), key=lambda p: -p["n"])[:8]
    dias = [{"dia": k[8:10] + "/" + k[5:7], "total": v["total"], "anuncio": v["anuncio"], "telegram": v["telegram"]}
            for k, v in sorted(d.items())[-7:]]
    return {"hoje": h.get("total", 0), "hoje_anuncio": h.get("anuncio", 0), "telegram_hoje": h.get("telegram", 0),
            "telegram_anuncio_hoje": h.get("telegram_anuncio", 0), "top": top, "dias": dias}
