"""Lê uma mensagem (reencaminhada de outro canal, partilhada da app da Amazon
ou escrita à mão) e tira: título, preço, preço antigo, desconto, cupão, comparação…

Formato do Descontos Dibbs (o mais comum):
  🤯 -50%! MEGA preço! Mínimo histórico!          <- cabeçalho (desconto, mínimo)
  ❗ Preço PcComponentes 🇵🇹: 4,95€                <- preço NOUTRA loja (comparação, não é o preço!)
  🚚 Envio grátis
  Grupo Erik ◾ Estojo Stitch escolar com alça     <- marca ◾ título
  🔗 Link: https://www.amazon.es/dp/B0CWRT6X1Y?tag=...
  🔎 Escritório e Papelaria #pub
O preço da Amazon vem na imagem (lido pelo ocr.py).

Também entende:
  Echa un vistazo a este producto: Auriculares XYZ https://amzn.eu/d/abc
  https://www.amazon.es/dp/B0ABC12345 Auriculares XYZ 19,99€ antes 29,99€ cupão PROMO10
"""
import re

from .utils import parse_preco, preco_pt

_SEP = "▪◾◼■▫⬛▪️◾️"
_RE_SEP = re.compile(r"\s*[▪◾◼■▫⬛]️?\s*")
_RE_PCT = re.compile(r"-\s?(\d{1,2})\s?%")
_RE_PRECO = re.compile(r"(\d{1,4}(?:[.\s]\d{3})*(?:[.,]\d{1,2})?)\s?€|€\s?(\d{1,4}(?:[.,]\d{1,2})?)")
_RE_ANTES = re.compile(r"(?:antes|era|pvp|de)\s*:?\s*(\d{1,4}(?:[.,]\d{1,2})?)\s?€", re.I)
_RE_CUPAO = re.compile(r"(?:cup[ãa]o|cup[oó]n|c[oó]digo|code)\s*:?\s*([A-Z0-9]{4,20})\b", re.I)
_RE_MINIMO = re.compile(r"m[íi]nimo\s+hist[óo]rico|precio\s+m[íi]nimo|lowest", re.I)
# "Preço PcComponentes 🇵🇹: 4,95€" / "Preço Worten: 9,99 €" -> preço noutra loja
_RE_OUTRA_LOJA = re.compile(r"pre[çc]o\s+(?:na\s+|no\s+|em\s+)?([A-Za-zÀ-ÿ0-9][\w .&'-]{1,30}?)\s*(?:[\U0001F1E6-\U0001F1FF]{2})?\s*:\s*"
                            r"(\d{1,4}(?:[.,]\d{1,2})?)\s?€", re.I)
_RE_CABECALHO = re.compile(r"%\s*!|pre[çc]o\s*!|pre[çc]azo|chollo|oferta\s*!|super\s+pre|mega\s+pre", re.I)
_RE_PARTILHA = re.compile(r"^(echa un vistazo a (este producto|esto)|confira este produto|"
                          r"olha este produto|v[êe] este produto|check out this product)[:\s]*", re.I)
_RE_LIXO_LINHA = re.compile(r"(?i)^\W*(link|🔗|ver oferta|compra|recebe|segue|junta-te|entra|#pub|publicidade|"
                            r"enquanto afiliad)")
_LIXO = re.compile(r"https?://\S+|#\w+|@\w+")


def _limpar_titulo(linha: str) -> str:
    t = _LIXO.sub("", linha)
    t = _RE_PARTILHA.sub("", t.strip())
    t = _RE_CUPAO.sub("", t)
    t = _RE_ANTES.sub("", t)
    t = _RE_PCT.sub("", t)
    t = _RE_PRECO.sub("", t)
    t = re.sub(r"(?i)\b(antes|era|pvp)\b\s*:?", "", t)
    t = re.sub(r"^[^\wÀ-ÿ\"'(]+", "", t)          # emojis/símbolos no início
    t = re.sub(r"[\s|:–—-]+$", "", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def _e_linha_titulo(linha: str) -> bool:
    if _RE_CABECALHO.search(linha) or _RE_OUTRA_LOJA.search(linha) or _RE_LIXO_LINHA.match(linha):
        return False
    l = _limpar_titulo(linha)
    if len(l) < 8 or not re.search(r"[A-Za-zÀ-ÿ]{3}", l):
        return False
    return not re.match(r"(?i)(m[íi]nimo|cup[ãa]o|cup[oó]n|tamanhos?|tallas?|envio|ver |link|compra|"
                        r"preço|precio|enquanto afiliad|publicidade|antes|recebe|escrit|categoria)", l)


def _titulo_com_marca(linha: str) -> str:
    """'Grupo Erik ◾ Estojo Stitch' -> 'Estojo Stitch (Grupo Erik)'."""
    partes = [p for p in _RE_SEP.split(_LIXO.sub("", linha)) if p.strip()]
    if len(partes) >= 2:
        marca, resto = _limpar_titulo(partes[0]), _limpar_titulo(" ".join(partes[1:]))
        if resto and marca and len(marca) <= 30 and marca.lower() not in resto.lower():
            return f"{marca} · {resto}"
        return resto or marca
    return _limpar_titulo(linha)


_RE_SUBSCRICAO = re.compile(r"(?i)subscre\w*\s+e\s+poup|subscri[çc][ãa]o|subscribe\s*(&|and|e)\s*save|"
                            r"suscr[ií]bete|programe?\s+e\s+poupe|com\s+subscri|s&s\b|🔁")


def ler(texto: str) -> dict:
    texto = texto or ""
    linhas = [l for l in texto.splitlines() if l.strip()]

    # comparação com outras lojas (e tirá-las do texto antes de procurar o preço)
    comparacao = []
    for loja, valor in _RE_OUTRA_LOJA.findall(texto):
        v = parse_preco(valor)
        if v:
            comparacao.append((loja.strip(), v))
    sem_outras = _RE_OUTRA_LOJA.sub("", texto)

    # título: 1.º a linha "marca ◾ título", senão a 1.ª linha que pareça um nome de produto
    titulo = ""
    for l in linhas:
        if _RE_SEP.search(l) and not _RE_CABECALHO.search(l):
            titulo = _titulo_com_marca(l)
            if len(titulo) >= 5:
                break
            titulo = ""
    if not titulo:
        titulo = next((_limpar_titulo(l) for l in linhas if _e_linha_titulo(l)), "")

    m_antes = _RE_ANTES.search(sem_outras)
    preco_original = parse_preco(m_antes.group(1)) if m_antes else None
    sem_antes = _RE_ANTES.sub("", sem_outras)
    precos = [p for p in (parse_preco(a or b) for a, b in _RE_PRECO.findall(sem_antes)) if p]
    preco = precos[0] if precos else None
    if preco_original is None and len(precos) >= 2 and precos[1] > precos[0]:
        preco_original = precos[1]

    m_pct = _RE_PCT.search(texto)
    m_cup = _RE_CUPAO.search(texto)
    extras = []
    if _RE_SUBSCRICAO.search(texto):
        extras.append("🔁 Preço com «Subscreve e Poupa» — podes cancelar a subscrição logo a seguir à compra")
    for loja, v in comparacao[:2]:
        extras.append(f"🏪 Na {loja}: {preco_pt(v)}")
    if re.search(r"(?i)envio\s+gr[áa]tis|env[íi]o\s+gratis", texto):
        extras.append("🚚 Envio grátis")
    for l in linhas:
        if re.match(r"(?i)\W*(tamanhos?|tallas?)\b", l):
            extras.append("📏 " + re.sub(r"^\W+", "", l).strip())

    return {
        "titulo": titulo[:200],
        "preco": preco,
        "preco_original": preco_original,
        "desconto_pct": int(m_pct.group(1)) if m_pct else None,
        "cupao": m_cup.group(1).upper() if m_cup else None,
        "minimo_historico": bool(_RE_MINIMO.search(texto)),
        "extras": extras,
    }
