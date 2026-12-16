"""Imagem do post (1080x1080): foto do produto + preço/desconto + marca Pechincha PT.
Serve para Telegram, Facebook e Instagram (o Instagram exige imagem)."""
import io
import logging
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import config
from .models import Oferta
from .utils import preco_pt

log = logging.getLogger("ofertas.cartao")

LADO = 1080
FUNDO = (18, 20, 28)
AMARELO = (255, 204, 0)
BRANCO = (255, 255, 255)
CINZA = (160, 166, 180)

_FONTES_BOLD = ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/Library/Fonts/Arial Bold.ttf"]
_FONTES = ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
           "C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
           "/Library/Fonts/Arial.ttf"]
_PASTA_FONTES = Path(__file__).resolve().parent.parent / "fontes"


def _fonte(tamanho: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for nome in (_FONTES_BOLD if bold else _FONTES):
        for caminho in (_PASTA_FONTES / Path(nome).name, Path(nome)):
            try:
                return ImageFont.truetype(str(caminho), tamanho)
            except OSError:
                continue
    return ImageFont.load_default(tamanho)


# Canais com um modelo de imagem fixo: fração de cima que é só o produto (o resto é a faixa deles com logótipo/preço)
CORTE_POR_CANAL = {"ainanas": 0.67}


def _foto(o: Oferta) -> Image.Image | None:
    f = _foto_bruta(o)
    if f is None:
        return None
    origem = (getattr(o, "origem", "") or "").lower()
    for nome, frac in CORTE_POR_CANAL.items():
        if nome in origem:
            w, h = f.size
            return f.crop((0, 0, w, int(h * frac)))
    return _sem_faixa_de_outro_canal(f)


def _foto_bruta(o: Oferta) -> Image.Image | None:
    dados = o.imagem_bytes
    if not dados and o.imagem:
        try:
            r = requests.get(o.imagem, timeout=20)
            r.raise_for_status()
            dados = r.content
        except requests.RequestException as e:
            log.warning("Não consegui descarregar a foto: %s", e)
    if not dados:
        return None
    try:
        return ImageOps.exif_transpose(Image.open(io.BytesIO(dados))).convert("RGB")
    except Exception as e:
        log.warning("Foto inválida: %s", e)
        return None


def _quebrar(draw, texto, fonte, largura, max_linhas):
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if draw.textlength(teste, font=fonte) <= largura:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
        if len(linhas) == max_linhas:
            break
    if atual and len(linhas) < max_linhas:
        linhas.append(atual)
    if len(linhas) == max_linhas and " ".join(linhas) != " ".join(palavras):
        while draw.textlength(linhas[-1] + "…", font=fonte) > largura and " " in linhas[-1]:
            linhas[-1] = linhas[-1].rsplit(" ", 1)[0]
        linhas[-1] += "…"
    return linhas


def _escuro(o: Oferta) -> Image.Image:
    img = Image.new("RGB", (LADO, LADO), FUNDO)
    d = ImageDraw.Draw(img)

    # painel branco com a foto
    px0, py0, px1, py1 = 60, 60, LADO - 60, 700
    d.rounded_rectangle((px0, py0, px1, py1), radius=36, fill=BRANCO)
    foto = _foto(o)
    if foto:
        foto = ImageOps.contain(foto, (px1 - px0 - 80, py1 - py0 - 80), Image.LANCZOS)
        img.paste(foto, (px0 + (px1 - px0 - foto.width) // 2, py0 + (py1 - py0 - foto.height) // 2))
    else:
        f = _fonte(64)
        t = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}.get(o.plataforma, "Oferta")
        d.text(((px0 + px1) // 2, (py0 + py1) // 2), t, font=f, fill=(40, 44, 56), anchor="mm")

    # selo de desconto
    if o.desconto:
        cx, cy, r = px1 - 100, py0 + 100, 92
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=AMARELO)
        d.text((cx, cy), f"-{o.desconto}%", font=_fonte(54),
               fill=FUNDO, anchor="mm")

    # título
    ft = _fonte(40, bold=False)
    y = 730
    for linha in _quebrar(d, o.titulo or "", ft, LADO - 120, 2):
        d.text((60, y), linha, font=ft, fill=BRANCO)
        y += 50

    # preço
    y = max(y + 10, 850)
    if o.preco:
        fp = _fonte(96)
        txt = preco_pt(o.preco)
        d.text((60, y), txt, font=fp, fill=AMARELO)
        if o.preco_original and o.preco_original > o.preco:
            x = 60 + d.textlength(txt, font=fp) + 30
            fa = _fonte(46, bold=False)
            antes = preco_pt(o.preco_original)
            d.text((x, y + 38), antes, font=fa, fill=CINZA)
            w = d.textlength(antes, font=fa)
            d.line((x, y + 66, x + w, y + 66), fill=CINZA, width=4)
    elif o.desconto:
        d.text((60, y + 10), f"-{o.desconto}% de desconto", font=_fonte(78), fill=AMARELO)

    # barra da marca
    d.rectangle((0, LADO - 70, LADO, LADO), fill=AMARELO)
    d.text((60, LADO - 35), config.nome_canal, font=_fonte(36), fill=FUNDO, anchor="lm")
    d.text((LADO - 60, LADO - 35), config.link_canal, font=_fonte(32, bold=False), fill=FUNDO, anchor="rm")

    return img


VERMELHO = (226, 35, 35)
ESCURO_TX = (24, 26, 34)


def _foto_no_quadro(img, o, caixa):
    x0, y0, x1, y1 = caixa
    foto = _foto(o)
    d = ImageDraw.Draw(img)
    if foto:
        foto = ImageOps.contain(foto, (x1 - x0, y1 - y0), Image.LANCZOS)
        img.paste(foto, (x0 + (x1 - x0 - foto.width) // 2, y0 + (y1 - y0 - foto.height) // 2))
    else:
        t = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}.get(o.plataforma, "Oferta")
        d.text(((x0 + x1) // 2, (y0 + y1) // 2), t, font=_fonte(64), fill=(150, 155, 165), anchor="mm")


def _claro(o: Oferta) -> Image.Image:
    """Fundo branco tipo loja: foto grande, etiqueta vermelha de desconto, preço em baixo."""
    img = Image.new("RGB", (LADO, LADO), BRANCO)
    d = ImageDraw.Draw(img)
    _foto_no_quadro(img, o, (90, 70, LADO - 90, 690))
    if o.desconto:
        d.rounded_rectangle((50, 50, 320, 150), radius=18, fill=VERMELHO)
        d.text((185, 100), f"-{o.desconto}%", font=_fonte(66), fill=BRANCO, anchor="mm")
    if o.minimo_historico:
        d.rounded_rectangle((LADO - 420, 60, LADO - 50, 130), radius=35, fill=ESCURO_TX)
        d.text((LADO - 235, 95), "MÍNIMO HISTÓRICO", font=_fonte(28), fill=AMARELO, anchor="mm")
    d.line((60, 720, LADO - 60, 720), fill=(230, 232, 238), width=3)
    y = 745
    for linha in _quebrar(d, o.titulo or "", _fonte(38, bold=False), LADO - 120, 2):
        d.text((60, y), linha, font=_fonte(38, bold=False), fill=(70, 74, 86))
        y += 48
    y = max(y + 6, 850)
    if o.preco:
        fp = _fonte(100)
        txt = preco_pt(o.preco)
        d.text((60, y), txt, font=fp, fill=VERMELHO)
        if o.preco_original and o.preco_original > o.preco:
            x = 60 + d.textlength(txt, font=fp) + 30
            fa = _fonte(46, bold=False)
            antes = preco_pt(o.preco_original)
            d.text((x, y + 40), antes, font=fa, fill=(150, 155, 165))
            d.line((x, y + 68, x + d.textlength(antes, font=fa), y + 68), fill=(150, 155, 165), width=4)
    elif o.desconto:
        d.text((60, y + 10), f"-{o.desconto}% de desconto", font=_fonte(80), fill=VERMELHO)
    d.rectangle((0, LADO - 64, LADO, LADO), fill=ESCURO_TX)
    d.text((60, LADO - 32), config.nome_canal, font=_fonte(32), fill=AMARELO, anchor="lm")
    d.text((LADO - 60, LADO - 32), config.link_canal, font=_fonte(28, bold=False), fill=BRANCO, anchor="rm")
    return img


def _amarelo(o: Oferta) -> Image.Image:
    """Fundo amarelo da marca: preço enorme a puxar o olho, foto num cartão branco."""
    img = Image.new("RGB", (LADO, LADO), AMARELO)
    d = ImageDraw.Draw(img)
    d.text((60, 70), config.nome_canal.upper(), font=_fonte(34), fill=ESCURO_TX, anchor="lm")
    if o.minimo_historico:
        d.text((LADO - 60, 70), "📉 MÍNIMO HISTÓRICO".replace("📉 ", ""), font=_fonte(30), fill=VERMELHO, anchor="rm")
    d.rounded_rectangle((60, 120, LADO - 60, 640), radius=40, fill=BRANCO)
    _foto_no_quadro(img, o, (110, 150, LADO - 110, 610))
    y = 670
    if o.desconto:
        tag = f"-{o.desconto}%"
        ft = _fonte(56)
        w = d.textlength(tag, font=ft) + 50
        d.rounded_rectangle((60, y, 60 + w, y + 84), radius=20, fill=ESCURO_TX)
        d.text((60 + w / 2, y + 42), tag, font=ft, fill=AMARELO, anchor="mm")
        if o.preco:
            fp = _fonte(110)
            d.text((60 + w + 30, y + 42), preco_pt(o.preco), font=fp, fill=ESCURO_TX, anchor="lm")
    elif o.preco:
        d.text((60, y + 42), preco_pt(o.preco), font=_fonte(110), fill=ESCURO_TX, anchor="lm")
    y += 110
    if o.preco and o.preco_original and o.preco_original > o.preco:
        fa = _fonte(40, bold=False)
        antes = "antes " + preco_pt(o.preco_original)
        d.text((60, y), antes, font=fa, fill=(90, 80, 20))
        y += 56
    for linha in _quebrar(d, o.titulo or "", _fonte(36, bold=False), LADO - 120, 2):
        d.text((60, y), linha, font=_fonte(36, bold=False), fill=ESCURO_TX)
        y += 46
    d.text((LADO - 60, LADO - 40), config.link_canal, font=_fonte(28, bold=False), fill=ESCURO_TX, anchor="rm")
    return img


NAVY = (18, 22, 38)
CINZA_BANDA = (241, 242, 245)
GRAD = ((255, 221, 51), (255, 176, 0))   # amarelo da marca -> âmbar


def _sem_faixa_de_outro_canal(foto: Image.Image) -> Image.Image:
    """Posts reencaminhados (ex.: Dibbs) já trazem a faixa de preço deles em baixo.
    Se a imagem for quadrada e tiver essa faixa colorida no canto inferior direito, corta-a."""
    w, h = foto.size
    if abs(w - h) > w * 0.05:
        return foto
    zona = foto.crop((int(w * .72), int(h * .87), int(w * .95), int(h * .95))).resize((20, 8))
    px = list(zona.get_flattened_data() if hasattr(zona, "get_flattened_data") else zona.getdata())
    quentes = sum(1 for r, g, b in px if r > 200 and g < 150 and b < 110)
    if quentes > len(px) * .4:
        return foto.crop((0, 0, w, int(h * .70)))
    return _sem_faixa_generica(foto)


def _sem_faixa_generica(foto: Image.Image) -> Image.Image:
    """Outros canais (Ainanas, Bilbicos…) põem em baixo uma faixa com o logótipo deles e uma pílula de preço
    colorida. Procura essa pílula na metade de baixo e corta pela faixa branca que fica por cima dela."""
    w, h = foto.size
    N = 100
    peq = foto.convert("RGB").resize((N, N))
    px = peq.load()

    def linha(y):
        vals, cor = [], 0
        for x in range(15, 85):
            r, g, b = px[x, y]
            vals.append((r + g + b) / 3)
            mx, mn = max(r, g, b), min(r, g, b)
            if mx > 80 and (mx - mn) / mx > 0.45:
                cor += 1
        m = sum(vals) / len(vals)
        dp = (sum((v - m) ** 2 for v in vals) / len(vals)) ** .5
        return m, dp, cor / len(vals)

    stats = [linha(y) for y in range(N)]
    r0 = next((y for y in range(45, N - 1) if stats[y][2] >= .25 and stats[y + 1][2] >= .2), None)
    if r0 is None:
        return foto
    corte = None
    for y in range(r0 - 1, max(30, r0 - 40), -1):
        m, dp, _ = stats[y]
        if m >= 249 and dp <= 4:
            corte = y + 1
            break
    if corte is None:
        return foto          # sem faixa branca clara a separar: na dúvida não corta (pode ser o próprio produto)
    if corte < 40:
        return foto
    return foto.crop((0, 0, w, int(h * corte / N)))


def _pechincha(o: Oferta) -> Image.Image:
    """Foto do produto em fundo branco + faixa em baixo com o preço numa pílula amarela."""
    img = Image.new("RGB", (LADO, LADO), BRANCO)
    d = ImageDraw.Draw(img)
    foto = _foto(o)
    topo = int(LADO * .76)
    if foto:
        foto = ImageOps.contain(foto, (LADO - 60, topo - 40), Image.LANCZOS)
        img.paste(foto, ((LADO - foto.width) // 2, 20 + (topo - 40 - foto.height) // 2))
    else:
        t = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}.get(o.plataforma, "Oferta")
        d.text((LADO // 2, topo // 2), t, font=_fonte(70), fill=(170, 175, 185), anchor="mm")

    # faixa cinzenta com topo curvo
    d.ellipse((-LADO * .35, LADO * .80, LADO * 1.9, LADO * 1.55), fill=CINZA_BANDA)

    # "disponível na Amazon.es" (texto simples, sem logótipo)
    loja = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}.get(o.plataforma, "loja")
    d.text((60, int(LADO * .875)), "disponível na", font=_fonte(30, bold=False), fill=NAVY, anchor="ls")
    d.text((58, int(LADO * .94)), loja, font=_fonte(58), fill=NAVY, anchor="ls")

    # pílula com o preço (ou o desconto) a sair pela direita — grande e com sombra
    texto = preco_pt(o.preco).replace(" €", "€") if o.preco else (f"-{o.desconto}%" if o.desconto else "PROMO")
    fp = _fonte(150)
    while d.textlength(texto, font=fp) > LADO - 440 - 140 and fp.size > 80:   # não tapar o «Amazon.es»
        fp = _fonte(fp.size - 8)
    larg = int(d.textlength(texto, font=fp)) + 140
    x0, y0, y1 = LADO - larg, int(LADO * .80), int(LADO * .985)
    sombra = Image.new("L", (larg + 120, y1 - y0), 0)
    ImageDraw.Draw(sombra).rounded_rectangle((0, 0, larg + 300, y1 - y0), radius=(y1 - y0) // 2, fill=90)
    img.paste((150, 120, 0), (x0 - 6, y0 + 10), sombra)
    grad = Image.new("RGB", (larg + 80, y1 - y0))
    gd = ImageDraw.Draw(grad)
    for x in range(grad.width):
        t = x / max(1, grad.width - 1)
        gd.line((x, 0, x, grad.height), fill=tuple(int(GRAD[0][i] + (GRAD[1][i] - GRAD[0][i]) * t) for i in range(3)))
    mascara = Image.new("L", grad.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, grad.width + 200, grad.height), radius=grad.height // 2, fill=255)
    img.paste(grad, (x0, y0), mascara)
    d.text((x0 + 55, (y0 + y1) // 2 + 4), texto, font=fp, fill=NAVY, anchor="lm")

    # por cima da pílula: etiqueta vermelha com o desconto + preço antigo riscado
    yb = y0 - 22
    xr = LADO - 60
    if o.preco and o.preco_original and o.preco_original > o.preco:
        antes = preco_pt(o.preco_original).replace(" €", "€")
        fa = _fonte(58)
        d.text((xr, yb), antes, font=fa, fill=(90, 94, 110), anchor="rs")
        wa = d.textlength(antes, font=fa)
        d.line((xr - wa - 4, yb - 22, xr + 4, yb - 22), fill=VERMELHO, width=6)
        xr -= wa + 24
    if (o.desconto or 0) >= DESCONTO_DESTAQUE:
        # só os descontos grandes levam a percentagem: em grande, a vermelho, no canto de cima
        tag = f"-{o.desconto}%"
        ft = _fonte(150)
        wt = int(d.textlength(tag, font=ft)) + 80
        ht = 200
        selo = Image.new("RGBA", (wt + 40, ht + 40), (0, 0, 0, 0))
        sd = ImageDraw.Draw(selo)
        sd.rounded_rectangle((20, 24, wt + 20, ht + 24), radius=40, fill=(120, 10, 10, 120))   # sombra
        sd.rounded_rectangle((14, 14, wt + 14, ht + 14), radius=40, fill=VERMELHO + (255,))
        sd.text((14 + wt / 2, 14 + ht / 2 + 4), tag, font=ft, fill=BRANCO, anchor="mm")
        selo = selo.rotate(6, expand=True, resample=Image.BICUBIC)
        img.paste(selo, (24, 24), selo)
    return img


DESCONTO_DESTAQUE = 50   # a partir daqui a % aparece (grande e a vermelho); abaixo não aparece


ESTILOS = {"pechincha": _pechincha, "escuro": _escuro, "claro": _claro, "amarelo": _amarelo}


def gerar(o: Oferta, estilo: str | None = None) -> bytes:
    fn = ESTILOS.get(estilo or config.estilo_imagem, _pechincha)
    out = io.BytesIO()
    fn(o).save(out, "JPEG", quality=90)
    return out.getvalue()



# ── Stories do Instagram (1080x1920) ────────────────────────────────

def _cta_story(d, y, fundo=NAVY, texto=BRANCO, destaque=AMARELO):
    d.rounded_rectangle((90, y, LADO - 90, y + 230), radius=40, fill=fundo)
    d.text((LADO // 2, y + 70), "Mais promoções todos os dias", font=_fonte(50), fill=texto, anchor="mm")
    d.text((LADO // 2, y + 140), "no nosso canal do Telegram", font=_fonte(46, bold=False), fill=texto, anchor="mm")
    d.text((LADO // 2, y + 198), "LINK NA BIO  ·  " + config.link_canal, font=_fonte(34), fill=destaque, anchor="mm")


def gerar_story(o: Oferta) -> bytes:
    """Story vertical: marca em cima, o cartão da promoção ao centro e o convite para o Telegram."""
    img = Image.new("RGB", (LADO, 1920), AMARELO)
    d = ImageDraw.Draw(img)
    d.text((LADO // 2, 150), config.nome_canal.upper(), font=_fonte(76), fill=NAVY, anchor="mm")
    titulo = "MÍNIMO HISTÓRICO" if o.minimo_historico else ("PROMOÇÃO DO DIA" if (o.desconto or 0) < 50 else "DESCONTO DE LOUCOS")
    d.rounded_rectangle((LADO // 2 - 330, 225, LADO // 2 + 330, 315), radius=45, fill=VERMELHO)
    d.text((LADO // 2, 270), titulo, font=_fonte(46), fill=BRANCO, anchor="mm")
    cartao = _pechincha(o).resize((960, 960), Image.LANCZOS)
    mascara = Image.new("L", cartao.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, 960, 960), radius=48, fill=255)
    img.paste(cartao, (60, 370), mascara)
    y = 1370
    for linha in _quebrar(d, o.titulo or "", _fonte(44), LADO - 160, 2):
        d.text((LADO // 2, y), linha, font=_fonte(44), fill=NAVY, anchor="mm")
        y += 58
    _cta_story(d, 1580)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def gerar_story_top3(itens: list[dict]) -> bytes:
    """Story 'Top 3 de hoje' só com texto (títulos, desconto e preço)."""
    img = Image.new("RGB", (LADO, 1920), NAVY)
    d = ImageDraw.Draw(img)
    d.text((LADO // 2, 200), "TOP 3", font=_fonte(150), fill=AMARELO, anchor="mm")
    d.text((LADO // 2, 320), "PECHINCHAS DE HOJE", font=_fonte(60), fill=BRANCO, anchor="mm")
    y = 460
    for i, it in enumerate(itens[:3], 1):
        d.rounded_rectangle((70, y, LADO - 70, y + 300), radius=36, fill=BRANCO)
        d.ellipse((100, y + 90, 220, y + 210), fill=AMARELO)
        d.text((160, y + 150), str(i), font=_fonte(76), fill=NAVY, anchor="mm")
        ty = y + 50
        for linha in _quebrar(d, it.get("titulo") or "", _fonte(40), LADO - 370, 2):
            d.text((250, ty), linha, font=_fonte(40), fill=NAVY)
            ty += 52
        info = " · ".join(x for x in (f"-{it['desconto']}%" if it.get("desconto") else "",
                                      preco_pt(it["preco"]) if it.get("preco") else "") if x)
        d.text((250, y + 200), info or "Ver no canal", font=_fonte(56), fill=VERMELHO)
        y += 340
    _cta_story(d, 1560, fundo=AMARELO, texto=NAVY, destaque=VERMELHO)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def foto_produto(o: Oferta, lado: int = 480) -> bytes | None:
    """Só a foto do produto (sem faixa de preço) num quadrado branco — para o site."""
    foto = _foto(o)
    if not foto:
        return None
    img = Image.new("RGB", (lado, lado), BRANCO)
    f = ImageOps.contain(foto, (lado - 30, lado - 30), Image.LANCZOS)
    img.paste(f, ((lado - f.width) // 2, (lado - f.height) // 2))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=82)
    return out.getvalue()
