"""Amazon.es — link de afiliado SEM scraping.

O bot nunca abre páginas da Amazon (isso viola as regras do programa de
afiliados e é a principal causa de bloqueios e de "o bot parou").
- Links completos: tira o ASIN e monta https://www.amazon.es/dp/ASIN?tag=TUA-TAG
- Links curtos (amzn.to / amzn.eu): lê só o destino do redirecionamento
  (cabeçalho Location), sem descarregar a página do produto.
- Título/preço vêm do texto que tu mandas ou do post reencaminhado.
- Creators API (opcional): só fica disponível depois de 10 vendas em 30 dias.
  Quando tiveres acesso, preenche AMAZON_CREDENTIAL_ID/SECRET e o bot passa a
  buscar título, preço e foto oficiais.
"""
import logging
import re
import time

import requests

from ..config import config
from ..models import Oferta

log = logging.getLogger("ofertas.amazon")

MARKETPLACE = "www.amazon.es"
TOKEN_URL = "https://api.amazon.co.uk/auth/o2/token"   # região EU
API_BASE = "https://creatorsapi.amazon/catalog/v1/"
RESOURCES = ["itemInfo.title", "images.primary.large", "offersV2.listings.price",
             "offersV2.listings.dealDetails", "offersV2.listings.isBuyBoxWinner"]

_RE_ASIN = re.compile(r"/(?:dp|gp/product|gp/aw/d|o/ASIN)/([A-Z0-9]{10})")
_CURTOS = ("amzn.to/", "amzn.eu/", "a.co/")
_token = {"valor": None, "expira": 0.0}


def e_link(url: str) -> bool:
    return "amazon.es" in url or any(c in url for c in _CURTOS)


def tem_api() -> bool:
    return bool(config.amazon_credential_id and config.amazon_credential_secret)


def expandir(url: str, saltos: int = 4) -> str:
    """Segue só os redirecionamentos (HEAD, sem corpo) até chegar a um link amazon.es."""
    for _ in range(saltos):
        if not any(c in url for c in _CURTOS) and _RE_ASIN.search(url):
            return url
        try:
            r = requests.head(url, allow_redirects=False, timeout=15,
                              headers={"User-Agent": "Mozilla/5.0 (compatible; PechinchaBot/1.0)"})
            if r.status_code in (403, 405) and not any(c in url for c in _CURTOS):
                r = requests.get(url, allow_redirects=False, timeout=15, stream=True,
                                 headers={"User-Agent": "Mozilla/5.0 (compatible; PechinchaBot/1.0)"})
                r.close()
        except requests.RequestException as e:
            raise RuntimeError(f"não consegui abrir o link curto ({e})") from e
        destino = r.headers.get("Location")
        if not destino:
            break
        url = destino if destino.startswith("http") else requests.compat.urljoin(url, destino)
    return url


def asin_de(url: str) -> str | None:
    m = _RE_ASIN.search(url)
    return m.group(1) if m else None


def link_afiliado(asin: str, tag: str | None = None) -> str:
    return f"https://www.amazon.es/dp/{asin}?tag={tag or config.amazon_tag}"


def oferta_de_link(url: str, titulo: str = "", **campos) -> Oferta:
    url = expandir(url)
    asin = asin_de(url)
    if not asin:
        raise RuntimeError("não encontrei o código do produto (ASIN) neste link")
    o = Oferta(plataforma="amazon", id_produto=asin, titulo=titulo,
               url_afiliado=link_afiliado(asin), url_produto=f"https://www.amazon.es/dp/{asin}",
               **campos)
    if tem_api():
        try:
            completar_com_api(o)
        except Exception as e:  # a API é um extra; sem ela publica com o que tem
            log.warning("Creators API indisponível: %s", e)
    return o


# ── Creators API (opcional) ─────────────────────────────────────────

def _access_token() -> str:
    if _token["valor"] and time.time() < _token["expira"] - 60:
        return _token["valor"]
    r = requests.post(TOKEN_URL, json={
        "grant_type": "client_credentials", "client_id": config.amazon_credential_id,
        "client_secret": config.amazon_credential_secret, "scope": "creatorsapi::default"}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"token da Creators API falhou (HTTP {r.status_code}): {r.text[:200]}")
    d = r.json()
    _token.update(valor=d["access_token"], expira=time.time() + int(d.get("expires_in", 3600)))
    return _token["valor"]


def _chamar(operacao: str, corpo: dict) -> list[dict]:
    corpo = {"marketplace": MARKETPLACE, "partnerTag": config.amazon_tag, "resources": RESOURCES, **corpo}
    r = requests.post(API_BASE + operacao, json=corpo, timeout=30, headers={
        "Authorization": f"Bearer {_access_token()}", "Content-Type": "application/json",
        "x-marketplace": MARKETPLACE})
    if r.status_code != 200:
        raise RuntimeError(f"Creators API {operacao} HTTP {r.status_code}: {r.text[:300]}")
    d = r.json()
    res = d.get("itemsResult") or d.get("searchResult") or {}
    return res.get("items") or []


def _preencher(o: Oferta, item: dict) -> None:
    titulo = ((item.get("itemInfo") or {}).get("title") or {}).get("displayValue")
    imagem = (((item.get("images") or {}).get("primary") or {}).get("large") or {}).get("url")
    listings = (item.get("offersV2") or {}).get("listings") or []
    lst = next((l for l in listings if l.get("isBuyBoxWinner")), listings[0] if listings else {})
    p = lst.get("price") or {}
    preco = (p.get("money") or {}).get("amount")
    antes = ((p.get("savingBasis") or {}).get("money") or {}).get("amount")
    pct = (p.get("savings") or {}).get("percentage")
    o.titulo = o.titulo or titulo or ""
    o.imagem = o.imagem or imagem
    if preco is not None:
        o.preco = float(preco)
        o.preco_original = float(antes) if antes else o.preco_original
        o.desconto_pct = int(pct) if pct else o.desconto_pct
        from ..config import agora
        o.visto_em = agora()
    if lst.get("dealDetails"):
        o.extras.append("⚡ Oferta relâmpago")


def completar_com_api(o: Oferta) -> None:
    itens = _chamar("getItems", {"itemIds": [o.id_produto]})
    if itens:
        _preencher(o, itens[0])


def buscar_ofertas() -> list[Oferta]:
    """Busca automática por termos (fontes.amazon.buscas) — precisa da Creators API."""
    if not tem_api():
        return []
    vistos: dict[str, Oferta] = {}
    for termo in config.fonte_amazon.get("buscas") or []:
        try:
            itens = _chamar("searchItems", {"keywords": str(termo), "itemCount": 10,
                                            "minSavingPercent": max(1, config.desconto_minimo)})
        except Exception as e:
            log.error("Amazon '%s': %s", termo, e)
            continue
        for it in itens:
            asin = it.get("asin")
            if not asin or asin in vistos:
                continue
            o = Oferta(plataforma="amazon", id_produto=asin, titulo="", url_afiliado=link_afiliado(asin),
                       url_produto=f"https://www.amazon.es/dp/{asin}")
            _preencher(o, it)
            if o.titulo:
                vistos[asin] = o
    return list(vistos.values())
