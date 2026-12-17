"""Reels automáticos: 3 promoções do dia num vídeo vertical com voz (pt-PT), legendas e música gerada pelo bot.

A música é sintetizada aqui (sem direitos de autor). A voz usa o Piper (offline, licença livre);
se a voz não estiver disponível, o vídeo sai só com música e legendas.
"""
from __future__ import annotations

import io
import json
import logging
import random
import re
import shutil
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageDraw

from . import cartao, db
from .config import DATA_DIR, config

log = logging.getLogger("ofertas.reels")

PASTA = DATA_DIR / "reels"
PASTA.mkdir(exist_ok=True)
VOZ_DIR = DATA_DIR / "voz"
VOZ_NOME = "pt_PT-tugão-medium"
VOZ_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_PT/tug%C3%A3o/medium/pt_PT-tug%C3%A3o-medium.onnx"
SR = 22050
W, H = 1080, 1920
FB_GRUPO = "https://www.facebook.com/groups/1684188739917527"


def _ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


# ── voz ─────────────────────────────────────────────────────────────

_voz = None

# pronúncia "à portuguesa" de palavras inglesas e marcas comuns nas promoções
PRONUNCIA = {
    "wireless": "uáiarless", "bluetooth": "blutufe", "smart": "esmárt", "smartwatch": "esmártuótch",
    "watch": "uótch", "gaming": "guêiming", "gamer": "guêimer", "pro": "prô", "max": "mács", "mini": "míni",
    "plus": "plâs", "air": "ér", "buds": "bâds", "headphones": "rédfones", "earbuds": "írbâds", "pack": "páque",
    "kit": "quít", "set": "sét", "apple": "épol", "sony": "sóni", "philips": "fílips", "tommy": "tómi",
    "hilfiger": "rílfiguer", "jeans": "djíns", "levi's": "lívais", "levis": "lívais", "nike": "náique",
    "calvin": "cálvin", "klein": "cláin", "under": "ânder", "armour": "ármor", "redken": "rédquen",
    "roborock": "róborróque", "braun": "bráun", "garmin": "gármin", "jbl": "jota bê éle", "usb": "u ésse bê",
    "hd": "agá dê", "4k": "quatro cá", "tv": "tê vê", "amazon": "amázon", "echo": "éco", "kindle": "quíndel",
    "fire": "fáier", "stick": "stíque", "iphone": "aifóne", "ipad": "aipád", "airpods": "érpóds",
    "galaxy": "gálaxi", "black": "bléque", "decker": "déquer", "bosch": "bóche", "dyson": "dáisson",
    "moulinex": "mulinéx", "ninja": "níndja", "fryer": "fráier", "shark": "chárque", "mustang": "mâstangue",
    "t-shirt": "tichârt", "sneakers": "esníquers", "power": "páuer", "bank": "bânque", "powerbank": "páuer bânque",
    "speaker": "espíquer", "home": "rôme", "light": "láit", "pod": "pód", "case": "quêis", "cover": "câver",
    "xiaomi": "chaómi", "huawei": "uauêi", "lenovo": "lenôvo", "logitech": "lógitéque", "razer": "rêizer",
    "steelseries": "stílsíries", "hyperx": "ráiper écs", "oral-b": "óral bê", "gillette": "jilléte",
    "tonoshark": "tonochárque", "the": "dâ", "and": "ênde", "for": "fór", "with": "uíd", "men": "mén",
    "women": "uímen", "sport": "spórt", "running": "râning", "dark": "dárque", "white": "uáite",
}


def _para_fala(texto: str) -> str:
    def troca(m):
        w = m.group(0)
        return PRONUNCIA.get(w.lower(), w.capitalize() if w.isupper() and len(w) > 3 else w)
    return re.sub(r"[A-Za-z0-9][A-Za-z0-9'\-]*", troca, texto)


def _carregar_voz():
    global _voz
    if _voz is not None:
        return _voz or None
    try:
        try:
            from piper_tts import PiperVoice  # type: ignore
        except ImportError:
            from piper import PiperVoice  # type: ignore
        VOZ_DIR.mkdir(exist_ok=True)
        modelo = VOZ_DIR / f"{VOZ_NOME}.onnx"
        for url, dest in ((VOZ_URL, modelo), (VOZ_URL + ".json", Path(str(modelo) + ".json"))):
            if not dest.exists() or dest.stat().st_size < 100:
                r = requests.get(url, timeout=120)
                r.raise_for_status()
                dest.write_bytes(r.content)
        _voz = PiperVoice.load(str(modelo))
    except Exception as e:
        log.warning("Voz indisponível (%s) — Reel sai sem narração", e)
        _voz = False
    return _voz or None


def _falar(texto: str) -> np.ndarray | None:
    voz = _carregar_voz()
    if not voz:
        return None
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        try:
            try:
                from piper_tts import SynthesisConfig  # type: ignore
            except ImportError:
                from piper import SynthesisConfig  # type: ignore
            voz.synthesize_wav(_para_fala(texto), wf, syn_config=SynthesisConfig(length_scale=0.86, noise_scale=0.8, noise_w_scale=0.9))
        except Exception:
            voz.synthesize_wav(_para_fala(texto), wf)
    buf.seek(0)
    with wave.open(buf, "rb") as wf:
        sr, n = wf.getframerate(), wf.getnframes()
        a = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if sr != SR:
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
    # um pouco mais agudo e rápido = mais energia
    a = np.interp(np.arange(0, len(a) - 1, 1.05), np.arange(len(a)), a).astype(np.float32)
    on = np.where(np.abs(a) > 0.02)[0]                      # corta silêncios no início e no fim
    if len(on):
        a = a[max(0, on[0] - 400): on[-1] + 1500]
    return a


# ── música e efeitos (gerados, sem direitos) ────────────────────────

_PROG = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 9, 5, 7], [5, 7, 9, 9], [0, 4, 9, 5]]


def _nota(semitom: float) -> float:
    return 220.0 * 2 ** (semitom / 12)


def _musica(segundos: float, semente: int) -> np.ndarray:
    rnd = random.Random(semente)
    bpm = rnd.choice([112, 118, 124, 128])
    tom = rnd.randint(-3, 4)
    prog = rnd.choice(_PROG)
    beat = 60 / bpm
    n = int(segundos * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    compasso = beat * 4
    for i in range(int(segundos / compasso) + 1):
        raiz = prog[i % 4] + tom
        terca = 3 if prog[i % 4] == 9 else 4
        ini, fim = int(i * compasso * SR), min(n, int((i + 1) * compasso * SR))
        if ini >= n:
            break
        tt = t[ini:fim] - t[ini]
        env = np.minimum(1, tt / 0.15) * np.minimum(1, (compasso - tt) / 0.1)
        pad = sum(np.sin(2 * np.pi * _nota(raiz + s) * tt) + 0.25 * np.sin(4 * np.pi * _nota(raiz + s) * tt)
                  for s in (0, terca, 7))
        out[ini:fim] += 0.06 * pad * env
        for k in range(8):
            a, b = ini + int(k * beat / 2 * SR), min(fim, ini + int((k + 1) * beat / 2 * SR))
            if a >= fim:
                break
            x = np.arange(b - a) / SR
            out[a:b] += 0.16 * np.sin(2 * np.pi * _nota(raiz - 24) * x) * np.exp(-x * 6)
        notas = [raiz + 12, raiz + 12 + terca, raiz + 19, raiz + 24]
        for k in range(16):
            a = ini + int(k * beat / 4 * SR)
            b = min(fim, a + int(0.3 * SR))
            if a >= fim:
                break
            x = np.arange(b - a) / SR
            out[a:b] += 0.05 * np.sin(2 * np.pi * _nota(notas[(k * rnd.choice([1, 1, 3])) % 4]) * x) * np.exp(-x * 10)
    ruido = np.random.default_rng(semente).uniform(-1, 1, int(0.05 * SR)).astype(np.float32)
    for k in range(int(segundos / beat) + 1):
        a = int(k * beat * SR)
        if a >= n:
            break
        b = min(n, a + int(0.18 * SR))
        x = np.arange(b - a) / SR
        out[a:b] += 0.5 * np.sin(2 * np.pi * (50 + 90 * np.exp(-x * 30)) * x) * np.exp(-x * 14)
        h = int((k + 0.5) * beat * SR)
        if h < n:
            m = min(n - h, len(ruido))
            out[h:h + m] += 0.06 * ruido[:m] * np.exp(-np.arange(m) / SR * 60)
    fade = int(1.0 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out / (np.abs(out).max() + 1e-6)


def _sfx_caching() -> np.ndarray:
    """'Ka-ching' de caixa registadora para o gancho."""
    n = int(0.9 * SR)
    x = np.arange(n) / SR
    clique = np.random.default_rng(1).uniform(-1, 1, n) * np.exp(-x * 80) * 0.6
    sino = np.zeros(n)
    for ini, f in ((0.08, 2093), (0.08, 2637), (0.08, 3136)):
        xx = np.clip(x - ini, 0, None)
        sino += np.sin(2 * np.pi * f * xx) * np.exp(-xx * 5) * (x >= ini)
    return ((clique + 0.35 * sino) / 1.4).astype(np.float32)


def _sfx_whoosh() -> np.ndarray:
    n = int(0.35 * SR)
    x = np.linspace(0, 1, n)
    r = np.random.default_rng(2).uniform(-1, 1, n)
    r = np.convolve(r, np.ones(6) / 6, "same")
    return (r * np.sin(np.pi * x) ** 2 * 0.5).astype(np.float32)


# ── texto falado ────────────────────────────────────────────────────

def _nome_curto(titulo: str) -> str:
    partes = [x.strip() for x in (titulo or "").split(" · ") if x.strip()]
    if not partes:
        return "Esta promoção"
    def limpa(t):
        t = re.sub(r"\(.*?\)|\[.*?\]", "", t)
        return re.sub(r"\s[|–—-]\s.*$|[|,;:].*$", "", t).strip()
    marca = limpa(partes[0])
    if len(marca.split()) <= 2 and len(partes) > 1:
        prod = limpa(partes[1]).split()[:4]
        nome = " ".join(prod) + " " + (marca.title() if marca.isupper() else marca)
    else:
        nome = " ".join(marca.split()[:6])
    pal = nome.split()
    while len(pal) > 1 and pal[-1].lower() in {"de", "da", "do", "das", "dos", "para", "com", "e", "a", "o", "em", "por", "sem", "the", "for", "with", "and"}:
        pal.pop()
    return " ".join(pal).strip()


def _preco_falado(p) -> str:
    if not p:
        return ""
    e, c = int(p), int(round((p - int(p)) * 100))
    return f"{e} euros" + (f" e {c}" if c else "")


def _preco_txt(p) -> str:
    return f"{p:.2f}".replace(".", ",") + " €" if p else ""


GANCHOS = [
    "Os melhores descontos da Amazon estão aqui! {n}, menos {d} por cento.",
    "Os melhores descontos da Amazon são aqui: {n}, menos {d} por cento.",
    "Para de pagar o preço todo! Isto está com {d} por cento de desconto.",
    "{d} por cento de desconto. Não, não é engano.",
    "Ninguém está a falar disto: {n} a {p}.",
    "Se vais comprar alguma coisa esta semana, vê isto primeiro.",
    "Encontrei {k} promoções que não vão durar. A última é a melhor.",
]


# ── desenho ─────────────────────────────────────────────────────────

FPS = 30
BRANCO = (255, 255, 255)
CINZA = (150, 156, 175)


def _fonte(t):
    return cartao._fonte(t)


def _cartao_foto(p) -> Image.Image:
    from .motor import _oferta_de
    o = _oferta_de(p)
    foto = cartao._foto(o)
    base = Image.new("RGB", (980, 980), BRANCO)
    if foto is not None:
        from PIL import ImageOps
        f = ImageOps.contain(foto.convert("RGB"), (900, 900), Image.LANCZOS)
        base.paste(f, ((980 - f.width) // 2, (980 - f.height) // 2))
    return base


def _mascara(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


_MASC = None
_DEST = [cartao.AMARELO]
TEMAS = [cartao.AMARELO, (60, 220, 120), (255, 80, 170), (90, 200, 255)]


def _legenda_karaoke(img, palavras, atual, idade):
    """2-3 palavras, a palavra dita a amarelo, letra grossa com contorno — estilo CapCut."""
    d = ImageDraw.Draw(img)
    escala = 1.0 + max(0, 0.18 - idade * 0.06)            # 'pop' quando aparece o grupo
    f = _fonte(int(92 * escala))
    txt = [w.upper().strip(",.;:") for w in palavras]
    larg = [d.textlength(w, font=f) for w in txt]
    esp = 26
    total = sum(larg) + esp * (len(txt) - 1)
    linhas = [list(range(len(txt)))] if total < W - 120 else [list(range(0, (len(txt) + 1) // 2)), list(range((len(txt) + 1) // 2, len(txt)))]
    y = 1520
    for lin in linhas:
        tw = sum(larg[i] for i in lin) + esp * (len(lin) - 1)
        x = (W - tw) / 2
        for i in lin:
            cor = _DEST[0] if i == atual else BRANCO
            d.text((x, y), txt[i], font=f, fill=cor, stroke_width=9, stroke_fill=(0, 0, 0))
            x += larg[i] + esp
        y += int(110 * escala)


_FUNDO = None


def _fundo_pro():
    """Degradê escuro com brilho suave ao centro (feito uma vez)."""
    global _FUNDO
    if _FUNDO is None:
        y, x = np.mgrid[0:H, 0:W]
        base = np.array(cartao.NAVY, float)
        topo = np.array((28, 34, 62), float)
        g = (y / H)[..., None]
        img = topo * (1 - g) + base * g
        r = np.sqrt(((x - W / 2) / 620) ** 2 + ((y - 760) / 620) ** 2)[..., None]
        img = img + np.clip(1 - r, 0, 1) ** 2 * np.array((40, 46, 90), float)
        _FUNDO = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return _FUNDO


def _sombra(w, h, r, blur=40):
    from PIL import ImageFilter
    m = Image.new("L", (w + blur * 4, h + blur * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((blur * 2, blur * 2 + 20, blur * 2 + w, blur * 2 + h + 20), radius=r, fill=150)
    return m.filter(ImageFilter.GaussianBlur(blur))


def _cena_produto(p, k, total, destaque=False, esconder=False):
    """Devolve uma função frame(t, dur) -> Image para um produto (layout 'pro')."""
    global _MASC
    if _MASC is None:
        _MASC = _mascara(900, 900, 50)
    foto = _cartao_foto(p)
    fundo = _fundo_pro().copy()
    sh = _sombra(860, 860, 50)
    fundo.paste((0, 0, 0), (110 - 80, 230 - 80), sh)
    d = ImageDraw.Draw(fundo)
    # marca em pílula
    d.rounded_rectangle((60, 84, 400, 150), radius=33, fill=(255, 255, 255))
    d.text((230, 117), config.nome_canal.upper(), font=_fonte(36), fill=cartao.NAVY, anchor="mm")
    if total:
        d.rounded_rectangle((W - 190, 84, W - 60, 150), radius=33, fill=None, outline=CINZA, width=3)
        d.text((W - 125, 117), f"{k}/{total}", font=_fonte(36), fill=BRANCO, anchor="mm")
    # nome do produto
    nm = _nome_curto(p["titulo"])
    fl = _fonte(46)
    for i, l in enumerate(cartao._quebrar(d, nm, fl, W - 160, 2)):
        d.text((W // 2, 1178 + i * 56), l, font=fl, fill=BRANCO, anchor="mm")
    # bloco de preço
    preco, desc = p.get("preco"), p.get("desconto") or 0
    d.rounded_rectangle((90, 1300, W - 90, 1440), radius=40, fill=(255, 255, 255))
    if esconder:
        d.text((W // 2, 1370), "??? €", font=_fonte(96), fill=cartao.VERMELHO, anchor="mm")
    elif preco and desc:
        antes = preco / (1 - desc / 100)
        ta, fa = _preco_txt(antes), _fonte(46)
        wa = d.textlength(ta, font=fa)
        d.text((150, 1370), ta, font=fa, fill=(140, 140, 150), anchor="lm")
        d.line((150, 1372, 150 + wa, 1372), fill=cartao.VERMELHO, width=5)
        d.text((W - 150, 1370), _preco_txt(preco), font=_fonte(92), fill=cartao.NAVY, anchor="rm")
    elif preco:
        d.text((W // 2, 1370), _preco_txt(preco), font=_fonte(92), fill=cartao.NAVY, anchor="mm")

    def frame(t, dur):
        img = fundo.copy()
        z = 1.0 + 0.08 * (t / max(dur, 0.1))
        lado = int(980 / z)
        o = (980 - lado) // 2
        c = foto.crop((o, o, o + lado, o + lado)).resize((860, 860), Image.BILINEAR)
        ent = min(1.0, t / 0.22)
        dy = int((1 - ent) ** 2 * 260)
        img.paste(c, (110, 230 + dy), _MASC.resize((860, 860)))
        if desc and not esconder:
            pop = min(1.0, max(0.0, (t - 0.15) / 0.18))
            if pop > 0:
                s = 1 + (1 - pop) * 0.6
                bw, bh = int(220 * s), int(96 * s)
                bx, by = 80, 200 + dy
                dd = ImageDraw.Draw(img)
                dd.rounded_rectangle((bx, by, bx + bw, by + bh), radius=bh // 2, fill=cartao.VERMELHO)
                dd.text((bx + bw // 2, by + bh // 2), f"-{desc}%", font=_fonte(int(56 * s)), fill=BRANCO, anchor="mm")
        return img
    return frame


def _cena_gancho(p, k):
    global _MASC
    if _MASC is None:
        _MASC = _mascara(900, 900, 50)
    foto = _cartao_foto(p)
    desc = p.get("desconto") or 0

    def frame(t, dur):
        img = _fundo_pro().copy()
        z = 1.12 - 0.08 * min(1, t / dur)
        lado = int(980 / z)
        o = (980 - lado) // 2
        c = foto.crop((o, o, o + lado, o + lado)).resize((900, 900), Image.BILINEAR)
        img.paste(c, (90, 420), _MASC)
        d = ImageDraw.Draw(img)
        s = 1 + max(0, (0.25 - t) / 0.25) * 0.5                # o desconto "bate" no ecrã
        f = _fonte(int(230 * s))
        d.text((W // 2, 250), f"-{desc}%", font=f, fill=cartao.VERMELHO, anchor="mm", stroke_width=12, stroke_fill=BRANCO)
        if t < 0.08:                                           # flash
            img = Image.blend(img, Image.new("RGB", (W, H), BRANCO), 0.7)
        return img
    return frame


def _cena_alerta(p):
    foto = _cartao_foto(p).resize((700, 700), Image.BILINEAR)
    desc = p.get("desconto") or 0

    def frame(t, dur):
        on = int(t * 6) % 2 == 0
        img = Image.new("RGB", (W, H), cartao.VERMELHO if on else (120, 10, 10))
        d = ImageDraw.Draw(img)
        d.text((W // 2, 260), "ALERTA", font=_fonte(190), fill=BRANCO, anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
        d.text((W // 2, 420), "DESCONTO LOUCO", font=_fonte(80), fill=cartao.AMARELO, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        sh = int(np.sin(t * 40) * 10) if t < 0.6 else 0
        img.paste(foto, (190 + sh, 540), _mascara(700, 700, 40))
        d.text((W // 2, 1330), f"-{desc}%", font=_fonte(150), fill=BRANCO, anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
        return img
    return frame


def _cena_fim():
    fundo = Image.new("RGB", (W, H), cartao.AMARELO)
    d = ImageDraw.Draw(fundo)
    c = CTAS[_CTA[0]]
    for i, (txt, k) in enumerate(c["linhas"]):
        cor = cartao.VERMELHO if k == "v" else cartao.NAVY
        d.text((W // 2, 380 + i * 115), txt, font=_fonte(84), fill=cor, anchor="mm")
    d.text((W // 2, 1180), "Pechincha PT", font=_fonte(50), fill=cartao.NAVY, anchor="mm")

    def frame(t, dur):
        img = fundo.copy()
        dd = ImageDraw.Draw(img)
        b = int(abs(np.sin(t * 5)) * 30)                      # botão a "respirar"
        dd.rounded_rectangle((140 - b // 2, 830 - b // 2, W - 140 + b // 2, 1030 + b // 2), radius=70, fill=cartao.NAVY)
        dd.text((W // 2, 930), c["botao"], font=_fonte(52), fill=cartao.AMARELO, anchor="mm")
        return img
    return frame


# ── montagem ────────────────────────────────────────────────────────

CTAS = {
    "telegram": {"linhas": (("AS PROMOÇÕES", "n"), ("CHEGAM PRIMEIRO", "n"), ("AO TELEGRAM", "v")), "botao": "LINK NOS COMENTÁRIOS",
                 "falas": ["As promoções chegam primeiro ao nosso Telegram. Link nos comentários!",
                           "Entra já no nosso Telegram para não perderes nada. Link nos comentários!"]},
    "fbgrupo": {"linhas": (("ENTRA NO NOSSO", "n"), ("GRUPO DO", "n"), ("FACEBOOK", "v")), "botao": "LINK NOS COMENTÁRIOS",
                "falas": ["Entra já no nosso grupo de Facebook para não perderes nada. Link nos comentários!",
                          "Junta-te ao grupo de Facebook, lá estão todas as pechinchas. Link nos comentários!"]},
    "seguir": {"linhas": (("SEGUE A PÁGINA", "n"), ("PARA NÃO PERDERES", "n"), ("A PRÓXIMA", "v")), "botao": "CARREGA EM SEGUIR",
               "falas": ["Segue a página para não perderes a próxima pechincha!",
                         "Carrega em seguir, amanhã há mais descontos destes!"]},
}
_CTA = ["telegram"]
_LINK_TG = [""]


def _link_tg() -> str:
    return _LINK_TG[0] or config.link_canal


FORMATOS = ["top3", "destaque", "abaixo20", "alerta", "adivinha"]


def _cenas(formato: str, itens: list[dict], rnd) -> list:
    global _MASC
    if _MASC is None:
        _MASC = _mascara(900, 900, 50)
    fim = (_cena_fim(), rnd.choice(CTAS[_CTA[0]]["falas"]))
    itens = sorted(itens, key=lambda p: p["desconto"] or 0)
    melhor = itens[-1]
    nome = lambda p: _nome_curto(p["titulo"])
    if formato == "destaque":
        p = melhor
        antes = p["preco"] / (1 - (p.get("desconto") or 0) / 100) if p.get("desconto") else None
        g = rnd.choice([f"Os melhores descontos da Amazon são aqui: {nome(p)}, menos {p.get('desconto')} por cento.", "Para tudo! Olha o preço disto.", "Isto não devia estar tão barato.", "Se andavas à procura disto, é agora."])
        f = f"{nome(p)}. " + (f"Estava a {_preco_falado(antes)}, agora só {_preco_falado(p['preco'])}! " if antes else f"Só {_preco_falado(p['preco'])}! ") + "Estas promoções costumam esgotar rápido."
        return [(_cena_gancho(p, 1), g), (_cena_produto(p, 0, 0), f), fim]
    if formato == "alerta":
        p = melhor
        return [(_cena_alerta(p), f"Alerta! {p.get('desconto')} por cento de desconto!"),
                (_cena_produto(p, 0, 0), f"{nome(p)} a {_preco_falado(p['preco'])}. Corre, que isto não dura."), fim]
    if formato == "adivinha":
        p = melhor
        return [(_cena_produto(p, 0, 0, esconder=True), f"Quanto achas que custa {nome(p)}? Escreve nos comentários. Três, dois, um."),
                (_cena_produto(p, 0, 0), f"Só {_preco_falado(p['preco'])}! Menos {p.get('desconto')} por cento."), fim]
    if formato == "abaixo20":
        cenas = [(_cena_gancho(melhor, len(itens)), rnd.choice(["Tudo abaixo de 20 euros!", "Prendas baratas, abaixo de 20 euros!"]))]
        for i, p in enumerate(itens, 1):
            cenas.append((_cena_produto(p, i, len(itens)), f"{nome(p)}, só {_preco_falado(p['preco'])}!"))
        return cenas + [fim]
    gancho = rnd.choice(GANCHOS).format(d=melhor.get("desconto") or 0, n=nome(melhor),
                                        p=_preco_falado(melhor.get("preco")), k=len(itens))
    cenas = [(_cena_gancho(melhor, len(itens)), gancho)]
    for i, p in enumerate(itens, 1):
        ult = i == len(itens)
        fala = ("E a melhor! " if ult else "") + nome(p)
        if p.get("preco"):
            fala += rnd.choice([f", só {_preco_falado(p['preco'])}!", f" por apenas {_preco_falado(p['preco'])}!", f", {_preco_falado(p['preco'])}! Uau!"])
        if ult and p.get("desconto"):
            fala += f" Menos {p['desconto']} por cento!"
        cenas.append((_cena_produto(p, i, len(itens)), fala))
    return cenas + [fim]


def gerar(itens: list[dict], semente: int | None = None, formato: str = "top3", cta: str = "telegram") -> tuple[Path, str]:
    """Cria o MP4 e devolve (caminho, resumo para a legenda da publicação)."""
    semente = semente if semente is not None else int(time.time())
    rnd = random.Random(semente)
    _DEST[0] = rnd.choice(TEMAS)
    _CTA[0] = cta if cta in CTAS else "telegram"
    itens = sorted(itens, key=lambda p: p["desconto"] or 0)
    cenas = _cenas(formato, itens, rnd)
    partes, plano = [], []          # plano: (frame_fn, dur, palavras_com_tempos)
    for fn, fala in cenas:
        a = _falar(fala)
        dur = (len(a) / SR + 0.12) if a is not None else max(2.0, len(fala) / 15)
        if a is None:
            a = np.zeros(0, np.float32)
        partes.append(np.concatenate([a, np.zeros(int(SR * dur) - len(a), np.float32)]))
        pal = fala.replace(" por cento", "%").split()
        pal = [w for w in pal if w]
        pesos = np.array([max(1, len(re.findall(r"[aeiouáéíóúâêôãõà]+", w.lower()))) + 0.3 for w in pal], float)
        fim_fala = (len(a) / SR) if len(a) else dur
        tempos = np.concatenate([[0], np.cumsum(pesos) / pesos.sum() * fim_fala])
        plano.append((fn, dur, pal, tempos))
    voz = np.concatenate(partes)
    n = len(voz)
    mus = _musica(n / SR + 0.1, semente)[:n]
    sfx = np.zeros(n, np.float32)
    c = _sfx_caching()
    sfx[: len(c)] += c[: n]
    pos = 0
    w = _sfx_whoosh()
    for _fn, dur, _p, _t in plano[:-1]:
        pos += int(dur * SR)
        a = max(0, pos - len(w) // 2)
        sfx[a: a + len(w)] += w[: max(0, min(len(w), n - a))]
    if np.abs(voz).max() > 0:
        env = np.convolve(np.abs(voz), np.ones(2205) / 2205, "same")
        duck = np.convolve(np.where(env > 0.01, 0.14, 0.32), np.ones(4410) / 4410, "same")
        mix = voz * 0.95 + mus * duck + sfx * 0.5
    else:
        mix = mus * 0.6 + sfx * 0.5
    mix = (mix / max(1.0, np.abs(mix).max()) * 32000).astype(np.int16)
    tmp = PASTA / f"tmp_{semente}"
    tmp.mkdir(exist_ok=True)
    with wave.open(str(tmp / "audio.wav"), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(mix.tobytes())
    saida = PASTA / f"reel_{semente}.mp4"
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(tmp / "audio.wav"), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "23", "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
           "-shortest", "-movflags", "+faststart", str(saida)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        ncen = len(plano)
        for ic, (fn, dur, pal, tempos) in enumerate(plano):
            nf = int(round(dur * FPS))
            for f in range(nf):
                t = f / FPS
                img = fn(t, dur)
                dp = ImageDraw.Draw(img)
                larg = (W - 120 - 12 * (ncen - 1)) / ncen
                for j in range(ncen):
                    x0 = 60 + j * (larg + 12)
                    dp.rounded_rectangle((x0, 40, x0 + larg, 50), radius=5, fill=(255, 255, 255, 90) if False else (90, 96, 120))
                    fr = 1 if j < ic else (t / dur if j == ic else 0)
                    if fr > 0:
                        dp.rounded_rectangle((x0, 40, x0 + max(10, larg * fr), 50), radius=5, fill=BRANCO)
                if pal:
                    i = int(np.searchsorted(tempos, t + 0.12, side="right") - 1)
                    i = min(max(i, 0), len(pal) - 1)
                    g0 = (i // 2) * 2
                    grupo = pal[g0:g0 + 2]
                    _legenda_karaoke(img, grupo, i - g0, t - tempos[g0])
                proc.stdin.write(img.tobytes())
        proc.stdin.close()
        proc.wait(timeout=600)
    finally:
        if proc.poll() is None:
            proc.kill()
    shutil.rmtree(tmp, ignore_errors=True)
    if proc.returncode:
        raise RuntimeError("ffmpeg falhou")
    for velho in sorted(PASTA.glob("reel_*.mp4"))[:-6]:
        velho.unlink(missing_ok=True)
    resumo = "\n".join(f"{i}) {_nome_curto(p['titulo'])}" + (f" · -{p['desconto']}%" if p.get("desconto") else "")
                       + (f" · {_preco_txt(p['preco'])}" if p.get("preco") else "")
                       for i, p in enumerate(reversed(itens), 1))
    return saida, resumo


# ── publicar ────────────────────────────────────────────────────────

def _rupload(url: str, video: bytes) -> dict:
    r = requests.post(url, data=video, timeout=300, headers={
        "Authorization": f"OAuth {config.fb_page_token}", "offset": "0", "file_size": str(len(video))})
    if r.status_code != 200:
        raise RuntimeError(f"upload: {r.text[:200]}")
    return r.json() if r.text else {}


def _instagram(video: bytes, legenda: str) -> str:
    from .publicador import _graph
    c = _graph("POST", f"{config.ig_user_id}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": legenda,
        "share_to_feed": "true", "access_token": config.fb_page_token})
    _rupload(c["uri"], video)
    for _ in range(40):
        time.sleep(8)
        st = _graph("GET", c["id"], params={"fields": "status_code", "access_token": config.fb_page_token})
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError("o Instagram recusou o vídeo")
    return _graph("POST", f"{config.ig_user_id}/media_publish",
                  data={"creation_id": c["id"], "access_token": config.fb_page_token})["id"]


def _facebook(video: bytes, legenda: str) -> str:
    from .publicador import _graph
    tk = config.fb_page_token
    s = _graph("POST", f"{config.fb_page_id}/video_reels", data={"upload_phase": "start", "access_token": tk})
    _rupload(s.get("upload_url") or f"https://rupload.facebook.com/video-upload/{config.graph_versao}/{s['video_id']}", video)
    _graph("POST", f"{config.fb_page_id}/video_reels", data={
        "upload_phase": "finish", "video_id": s["video_id"], "video_state": "PUBLISHED",
        "description": legenda, "access_token": tk})
    return s["video_id"]


def _comentario() -> str:
    c = _CTA[0]
    if c == "fbgrupo":
        return f"👥 Entra no nosso grupo do Facebook: {FB_GRUPO}"
    if c == "seguir":
        return "🔔 Segue a página Pechincha PT para veres as próximas pechinchas!"
    return f"📲 As promoções chegam primeiro ao Telegram: {_link_tg()}"


def _comentar(obj_id: str, ig: bool = False) -> str:
    """Comenta como página. No Facebook tenta o vídeo e, se falhar, o post do Reel."""
    from .publicador import _graph
    tk = config.fb_page_token
    alvos = [obj_id]
    if not ig:
        try:
            v = _graph("GET", obj_id, params={"fields": "post_id", "access_token": tk})
            if v.get("post_id"):
                alvos.insert(0, f"{config.fb_page_id}_{v['post_id']}" if "_" not in v["post_id"] else v["post_id"])
        except Exception:
            pass
    erro = ""
    for alvo in alvos:
        for tent in range(3):
            try:
                campo = "message"
                _graph("POST", f"{alvo}/{'comments' if not ig else 'comments'}", data={campo: _comentario(), "access_token": tk})
                return "ok"
            except Exception as e:
                erro = str(e)
                time.sleep(15)
    db.registar_erro("instagram" if ig else "facebook", f"comentário: {erro}")
    return erro[:200]


TAGS = "#promoções #descontos #pechinchas #portugal #poupar #ofertas"


def escolher(formato: str = "top3") -> list[dict]:
    from .motor import _melhores_de_hoje
    feitas = set((db.ler_estado("reels_uids") or "").split(","))
    cands = [p for p in _melhores_de_hoje(40, feitas) if (p["desconto"] or 0) <= 80 and p.get("preco")]
    if formato == "abaixo20":
        return [p for p in cands if p["preco"] <= 20][:3]
    if formato == "alerta":
        return [p for p in cands if (p["desconto"] or 0) >= 70][:1]
    if formato in ("destaque", "adivinha"):
        return cands[:1]
    return cands[:3]


def _proximo_formato() -> list[str]:
    hist = json.loads(db.ler_estado("reels_log") or "[]")
    ult = hist[-1]["formato"] if hist else None
    usados = [h["formato"] for h in hist[-10:]]
    peso = {"destaque": 0, "alerta": 0, "adivinha": 0, "top3": 1, "abaixo20": 1}
    ordem = sorted(FORMATOS, key=lambda f: (f == ult, usados.count(f) + peso[f], random.random()))
    return ordem


def publicar_auto(forcar: bool = False, formato: str | None = None) -> str:
    from .config import agora
    if not forcar and db.contar_hoje("reels") >= 3:
        return "já saíram os 3 Reels de hoje"
    itens = []
    for f in ([formato] if formato else _proximo_formato()):
        itens = escolher(f)
        minimo = 2 if f in ("top3", "abaixo20") else 1
        if len(itens) >= minimo:
            formato = f
            break
    else:
        return "ainda não há promoções novas suficientes para um Reel"
    hist0 = json.loads(db.ler_estado("reels_log") or "[]")
    usados = [h.get("cta") for h in hist0[-9:]]
    cta = sorted(CTAS, key=lambda c: (usados.count(c), random.random()))[0]
    caminho, resumo = gerar(itens, formato=formato, cta=cta)
    rodape = {"telegram": f"📲 As promoções chegam primeiro ao Telegram: {_link_tg()}",
              "fbgrupo": f"👥 Entra no nosso grupo do Facebook: {FB_GRUPO}",
              "seguir": "🔔 Segue a página para não perderes a próxima!"}[cta]
    video = caminho.read_bytes()
    titulo = {"top3": f"🔥 {len(itens)} pechinchas de hoje", "destaque": "🔥 A pechincha do momento",
              "abaixo20": "💸 Tudo abaixo de 20 €", "alerta": "🚨 Alerta de desconto louco",
              "adivinha": "🤔 Adivinha o preço (resposta no vídeo)"}[formato]
    res = {}
    if config.tem_facebook and "facebook" in config.redes:
        try:
            res["facebook_id"] = _facebook(video, f"{titulo}\n\n{resumo}\n\n{rodape}\n\n{TAGS}")
            res["facebook"] = "ok"
            time.sleep(20)
            res["fb_comentario"] = _comentar(res["facebook_id"])
        except Exception as e:
            res["facebook"] = str(e)[:120]
            db.registar_erro("facebook", f"reel: {e}")
    if config.tem_instagram and "instagram" in config.redes:
        try:
            res["instagram_id"] = _instagram(video, f"{titulo}\n\n{resumo}\n\n" + {"telegram": "📲 As promoções chegam primeiro ao nosso Telegram — link no perfil!", "fbgrupo": "👥 Entra no nosso grupo do Facebook — link no perfil!", "seguir": "🔔 Segue para não perderes a próxima pechincha!"}[cta] + f"\n\n{TAGS}")
            res["instagram"] = "ok"
            res["ig_comentario"] = _comentar(res["instagram_id"], ig=True)
        except Exception as e:
            res["instagram"] = str(e)[:120]
            db.registar_erro("instagram", f"reel: {e}")
    if "ok" in (res.get("facebook"), res.get("instagram")):
        db.somar_hoje("reels")
        feitas = [x for x in (db.ler_estado("reels_uids") or "").split(",") if x]
        db.gravar_estado("reels_uids", ",".join((feitas + [p["uid"] for p in itens])[-80:]))
        hist = json.loads(db.ler_estado("reels_log") or "[]")
        hist.append({"quando": agora().strftime("%d/%m %H:%M"), "formato": formato, "cta": cta, **res})
        db.gravar_estado("reels_log", json.dumps(hist[-200:]))
    return f"Reel ({formato}, {cta}): " + json.dumps({k: v for k, v in res.items() if not k.endswith("_id")}, ensure_ascii=False)


def testar_comentario() -> dict:
    hist = json.loads(db.ler_estado("reels_log") or "[]")
    if not hist:
        return {"ok": False, "mensagem": "sem Reels registados"}
    h = hist[-1]
    _CTA[0] = h.get("cta") or "telegram"
    out = {"reel": h.get("quando")}
    if h.get("facebook_id"):
        out["facebook"] = _comentar(h["facebook_id"])
    if h.get("instagram_id"):
        out["instagram"] = _comentar(h["instagram_id"], ig=True)
    return out
