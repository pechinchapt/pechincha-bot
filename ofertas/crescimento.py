"""Dados do separador "Crescimento" do painel: membros, entradas por origem, saídas e cliques do site."""
from __future__ import annotations

from datetime import date, timedelta

from . import cliques, convites, db
from .config import agora


def dados(dias: int = 30) -> dict:
    dias = max(7, min(int(dias or 30), 180))
    hoje = agora().date()
    datas = [(hoje - timedelta(days=i)).isoformat() for i in range(dias - 1, -1, -1)]
    idx = {d: i for i, d in enumerate(datas)}

    # membros (histórico diário guardado pelo bot), com o último valor conhecido nos dias sem registo
    hist = {d: m for d, m, *_ in db.metricas(400) if m is not None}
    membros, ultimo = [], None
    for d in sorted(hist):
        if d < datas[0]:
            ultimo = hist[d]
    for d in datas:
        if d in hist:
            ultimo = hist[d]
        membros.append(ultimo)

    # entradas e saídas por origem
    links = {c["link"]: c["nome"] for c in convites.estado() if c.get("link")}
    with convites._conn() as c:
        mov = c.execute("SELECT link, tipo, quando FROM entradas WHERE quando >= ?", (datas[0],)).fetchall()
    por_origem: dict[str, list[int]] = {}
    saidas = [0] * dias
    for link, tipo, quando in mov:
        i = idx.get(quando[:10])
        if i is None:
            continue
        if tipo in ("teste", "teste-saiu"):
            continue
        if tipo == "entrou":
            nome = links.get(link) or ("Link público / pesquisa" if link == "publico" else "Outros")
            por_origem.setdefault(nome, [0] * dias)[i] += 1
        else:
            saidas[i] += 1

    # cliques no site (guardados 30 dias)
    cl = cliques._ler()
    cl_prod = [cl.get(d, {}).get("total", 0) for d in datas]
    cl_anuncio = [cl.get(d, {}).get("anuncio", 0) for d in datas]
    cl_tg = [cl.get(d, {}).get("telegram", 0) for d in datas]

    cl_vis = [cl.get(d, {}).get("visitas", 0) for d in datas]
    cl_vis_an = [cl.get(d, {}).get("visitas_anuncio", 0) for d in datas]
    tg_an = [cl.get(d, {}).get("telegram_anuncio", 0) for d in datas]
    ent_an = por_origem.get("Anúncio Facebook", [0] * dias)
    ent_site = por_origem.get("Site", [0] * dias)
    funil = {
        "anuncio": {"visitas": sum(cl_vis_an), "promocoes": sum(cl_anuncio), "telegram": sum(tg_an), "membros": sum(ent_an)},
        "outros": {"visitas": sum(cl_vis) - sum(cl_vis_an), "promocoes": sum(cl_prod) - sum(cl_anuncio),
                   "telegram": sum(cl_tg) - sum(tg_an), "membros": sum(ent_site)},
    }
    ult7 = slice(-7, None)
    entradas7 = sum(sum(v[ult7]) for v in por_origem.values())
    site7 = sum(por_origem.get("Site", [0] * dias)[ult7])
    tg7 = sum(cl_tg[ult7])
    return {
        "datas": datas,
        "membros": membros,
        "por_origem": por_origem,
        "saidas": saidas,
        "cliques": {"produtos": cl_prod, "anuncio": cl_anuncio, "telegram": cl_tg, "visitas": cl_vis, "visitas_anuncio": cl_vis_an},
        "funil": funil,
        "kpi": {
            "membros": next((m for m in reversed(membros) if m is not None), None),
            "entradas7": entradas7,
            "saidas7": sum(saidas[ult7]),
            "cliques7": sum(cl_prod[ult7]),
            "tg7": tg7,
            "conversao_site": round(100 * site7 / tg7) if tg7 else None,
        },
        "links": convites.estado(),
        "concorrencia": _conc(datas),
        "top": cliques.estado().get("top", []),
    }


def _conc(datas):
    try:
        from . import canais
        return canais.concorrencia(datas)
    except Exception:
        return []
