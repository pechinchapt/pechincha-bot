"""Textos dos posts: curtos, claros e honestos (é isso que dá confiança).

Regras da Amazon que o texto cumpre:
- preço só com data/hora em que foi visto ("Preço visto a 15/12 às 21:40")
- aviso de afiliado + #publicidade
- urgência verdadeira (os preços mudam mesmo) — nada de contadores falsos
"""
from html import escape
from urllib.parse import quote_plus

from .config import agora, config
from .models import Oferta
from .utils import preco_pt

AVISO = "Enquanto Afiliado da Amazon, recebo comissões por compras qualificadas."
_LOJA = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}


def _quando(o: Oferta) -> str:
    v = o.visto_em or agora()
    return v.strftime("%d/%m às %H:%M")


def _urgencia(o: Oferta) -> str | None:
    if not config.urgencia:
        return None
    if o.minimo_historico:
        return "⏳ Preço mais baixo de sempre — costuma esgotar depressa"
    if (o.desconto or 0) >= 50:
        return "⏳ Desconto raro — os preços mudam sem aviso"
    return "⏳ Os preços mudam a qualquer momento"


def _linha_preco(o: Oferta, html: bool) -> list[str]:
    b = (lambda s: f"<b>{s}</b>") if html else (lambda s: s)
    s = (lambda s: f"<s>{s}</s>") if html else (lambda s: f"antes {s}")
    if o.preco:
        linha = f"💶 {b(preco_pt(o.preco))}"
        if o.preco_original and o.preco_original > o.preco:
            linha += f"  {s(preco_pt(o.preco_original))}"
        if o.desconto:
            linha += f"  ({b(f'-{o.desconto}%')})"
        return [linha]
    if o.desconto:
        return [f"💥 {b(f'-{o.desconto}% de desconto')}"]
    return []


def _corpo(o: Oferta, html: bool) -> list[str]:
    estilo = config.estilo_texto
    if estilo == "minimo":
        return _corpo_minimo(o, html)
    if estilo == "dibbs":
        return _corpo_dibbs(o, html)
    return _corpo_completo(o, html)


def _corpo_minimo(o: Oferta, html: bool) -> list[str]:
    b = (lambda x: f"<b>{x}</b>") if html else (lambda x: x)
    titulo = escape(o.titulo[:120]) if html else o.titulo[:120]
    linhas = [f"🔥 {b(titulo)}"]
    if o.preco:
        l = f"💶 {b(preco_pt(o.preco))}"
        if o.preco_original and o.preco_original > o.preco:
            l += f"  <s>{preco_pt(o.preco_original)}</s>" if html else f"  (antes {preco_pt(o.preco_original)})"
        if (o.desconto or 0) >= 50:
            l += f" · 🔴 -{o.desconto}%"
        linhas.append(l)
    elif o.desconto:
        linhas.append(f"💥 {b(f'-{o.desconto}%')}")
    if o.cupao:
        linhas.append(f"🎟️ Cupão: <code>{escape(o.cupao)}</code>" if html else f"🎟️ Cupão: {o.cupao}")
    return linhas


def _corpo_dibbs(o: Oferta, html: bool) -> list[str]:
    b = (lambda x: f"<b>{x}</b>") if html else (lambda x: x)
    titulo = escape(o.titulo[:160]) if html else o.titulo[:160]
    topo = []
    if (o.desconto or 0) >= 50:
        topo.append(f"🔴 -{o.desconto}%")
    if o.preco:
        p = preco_pt(o.preco)
        if o.preco_original and o.preco_original > o.preco:
            p += f" (antes {preco_pt(o.preco_original)})"
        topo.append(p)
    linhas = [f"🔥 {b(' | '.join(topo))}" if topo else "🔥 " + b("Promoção"), f"▪️ {titulo}", ""]
    if o.minimo_historico:
        linhas.append("✅ Mínimo histórico")
    if o.cupao:
        linhas.append(f"🎟️ Cupão: <code>{escape(o.cupao)}</code>" if html else f"🎟️ Cupão: {o.cupao}")
    for e in o.extras[:2]:
        linhas.append(escape(e) if html else e)
    u = _urgencia(o)
    if u:
        linhas.append(u)
    return linhas


def _corpo_completo(o: Oferta, html: bool) -> list[str]:
    titulo = escape(o.titulo[:160]) if html else o.titulo[:160]
    linhas = [f"🔥 <b>{titulo}</b>" if html else f"🔥 {titulo}", ""]
    linhas += _linha_preco(o, html)
    if o.minimo_historico:
        linhas.append("📉 Mínimo histórico")
    if o.cupao:
        linhas.append(f"🎟️ Cupão: <code>{escape(o.cupao)}</code>" if html else f"🎟️ Cupão: {o.cupao}")
    for e in o.extras[:2]:
        linhas.append(escape(e) if html else e)
    u = _urgencia(o)
    if u:
        linhas.append(u)
    linhas.append(f"✅ Compra na {_LOJA.get(o.plataforma, o.plataforma)} · pagamento seguro e devoluções da loja")
    return linhas


def _rodape(o: Oferta) -> str:
    """Rodapé curto ("mínimo seguro"): #publicidade + aviso de afiliado + hora do preço."""
    v = o.visto_em or agora()
    loja = "Afiliado Amazon" if o.plataforma == "amazon" else "Link de afiliado"
    coisa = "preço" if o.preco else "desconto"
    return f"#publicidade · {loja} · {coisa} às {v.strftime('%H:%M')}"


def telegram(o: Oferta) -> str:
    linhas = _corpo(o, html=True)
    url = o.link_para("telegram")
    linhas += ["", f"🔗 Link: {escape(url)}", "", f"<i>{escape(_rodape(o))}</i>"]
    return "\n".join(linhas)[:1024]


def facebook(o: Oferta) -> str:
    linhas = _corpo(o, html=False)
    linhas += ["", f"🔗 Link: {o.link_para('facebook')}", "",
               f"Mais promoções todos os dias no Telegram: {config.link_canal}", "", _rodape(o)]
    return "\n".join(linhas)


def instagram(o: Oferta) -> str:
    linhas = _corpo(o, html=False)
    linhas += ["", "🔗 Link na bio (canal do Telegram) — procura pelo título.", "", _rodape(o),
               "", "#promocoes #descontos #portugal #pechincha #amazon"]
    return "\n".join(linhas)[:2200]


def link_comparar(o: Oferta) -> str:
    """Pesquisa do mesmo produto no KuantoKusta (comparador português)."""
    return "https://www.kuantokusta.pt/search?q=" + quote_plus(" ".join(o.titulo.split()[:6]))


# ── Top 10 de hoje ──────────────────────────────────────────────────

def top10(itens: list[dict], rede: str = "telegram") -> str:
    hoje = agora().strftime("%d/%m")
    html = rede == "telegram"
    cab = f"🏆 <b>TOP 10 DE HOJE · {hoje}</b>" if html else f"🏆 TOP 10 DE HOJE · {hoje}"
    linhas = [cab, "As maiores pechinchas que partilhámos hoje:", ""]
    medalhas = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, 11)]
    for i, it in enumerate(itens[:10]):
        titulo = " ".join(it["titulo"].split()[:9])
        pct = f" -{it['desconto']}%" if it.get("desconto") else ""
        preco = f" · {preco_pt(it['preco'])}" if it.get("preco") else ""
        url = it["url"]
        if html:
            linhas.append(f"{medalhas[i]} <a href=\"{escape(url)}\">{escape(titulo)}</a>{pct}{preco}")
        else:
            linhas.append(f"{medalhas[i]} {titulo}{pct}{preco}")
    linhas += ["", "Os preços mudam ao longo do dia — confirma antes de comprar."]
    if html:
        linhas.append("<i>#publicidade · Afiliado Amazon</i>")
    else:
        linhas += [f"Links no Telegram: {config.link_canal}", "#publicidade · Afiliado Amazon"]
    return "\n".join(linhas)[:4000]
