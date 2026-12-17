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
        voz.synthesize_wav(texto, wf)
    buf.seek(0)
    with wave.open(buf, "rb") as wf:
        sr, n = wf.getframerate(), wf.getnframes()
        a = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if sr != SR:
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a)
    return a


# ── música (gerada, sem direitos) ───────────────────────────────────

_PROG = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 9, 5, 7], [5, 7, 9, 9], [0, 4, 9, 5]]


def _nota(semitom: float) -> float:
    return 220.0 * 2 ** (semitom / 12)


def _musica(segundos: float, semente: int) -> np.ndarray:
    rnd = random.Random(semente)
    bpm = rnd.choice([104, 110, 116, 122])
    tom = rnd.randint(-3, 4)
    prog = rnd.choice(_PROG)
    beat = 60 / bpm
    n = int(segundos * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    compasso = beat * 4
    menor = {9}  # o vi é menor
    for i in range(int(segundos / compasso) + 1):
        raiz = prog[i % 4] + tom
        terca = 3 if prog[i % 4] in menor else 4
        ini, fim = int(i * compasso * SR), min(n, int((i + 1) * compasso * SR))
        if ini >= n:
            break
        tt = t[ini:fim] - t[ini]
        env = np.minimum(1, tt / 0.25) * np.minimum(1, (compasso - tt) / 0.1)
        pad = sum(np.sin(2 * np.pi * _nota(raiz + s) * tt) + 0.25 * np.sin(4 * np.pi * _nota(raiz + s) * tt)
                  for s in (0, terca, 7))
        out[ini:fim] += 0.07 * pad * env
        # baixo em colcheias
        for k in range(8):
            a, b = ini + int(k * beat / 2 * SR), min(fim, ini + int((k + 1) * beat / 2 * SR))
            if a >= fim:
                break
            x = np.arange(b - a) / SR
            out[a:b] += 0.16 * np.sin(2 * np.pi * _nota(raiz - 24) * x) * np.exp(-x * 6)
        # arpejo
        notas = [raiz + 12, raiz + 12 + terca, raiz + 19, raiz + 24]
        for k in range(16):
            a = ini + int(k * beat / 4 * SR)
            b = min(fim, a + int(0.35 * SR))
            if a >= fim:
                break
            x = np.arange(b - a) / SR
            out[a:b] += 0.06 * np.sin(2 * np.pi * _nota(notas[(k * rnd.choice([1, 1, 3])) % 4]) * x) * np.exp(-x * 9)
    # bateria
    ruido = np.random.default_rng(semente).uniform(-1, 1, int(0.05 * SR)).astype(np.float32)
    for k in range(int(segundos / beat) + 1):
        a = int(k * beat * SR)
        if a >= n:
            break
        b = min(n, a + int(0.18 * SR))
        x = np.arange(b - a) / SR
        out[a:b] += 0.45 * np.sin(2 * np.pi * (50 + 90 * np.exp(-x * 30)) * x) * np.exp(-x * 14)
        h = int((k + 0.5) * beat * SR)
        if h < n:
            m = min(n - h, len(ruido))
            out[h:h + m] += 0.05 * ruido[:m] * np.exp(-np.arange(m) / SR * 60)
    fade = int(1.2 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)
    out[: int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))
    return out / (np.abs(out).max() + 1e-6)


# ── texto falado ────────────────────────────────────────────────────

def _nome_curto(titulo: str) -> str:
    t = (titulo or "").split(" · ")[0]
    t = re.sub(r"\(.*?\)|\[.*?\]", "", t)
    t = re.sub(r"\s[|–—-]\s.*$|[|,;:].*$", "", t).strip()
    pal = t.split()
    return " ".join(pal[:6]) if pal else "Esta promoção"


def _preco_falado(p) -> str:
    if not p:
        return ""
    e, c = int(p), int(round((p - int(p)) * 100))
    return f"{e} euros" + (f" e {c}" if c else "")


def _preco_txt(p) -> str:
    return f"{p:.2f}".replace(".", ",") + " €" if p else ""


# ── imagens ─────────────────────────────────────────────────────────

def _legenda(img: Image.Image, texto: str, y: int = 1350) -> Image.Image:
    img = img.copy()
    d = ImageDraw.Draw(img)
    f = cartao._fonte(74)
    linhas = cartao._quebrar(d, texto.upper(), f, W - 180, 2)
    alt = 40 + 92 * len(linhas)
    d.rounded_rectangle((60, y, W - 60, y + alt), radius=36, fill=(10, 12, 22))
    cor = cartao.AMARELO if re.search(r"\d", texto) else (255, 255, 255)
    for i, l in enumerate(linhas):
        d.text((W // 2, y + 20 + 46 + 92 * i), l, font=f, fill=cor, anchor="mm")
    return img


def _fundo_intro(n: int) -> Image.Image:
    img = Image.new("RGB", (W, H), cartao.NAVY)
    d = ImageDraw.Draw(img)
    d.text((W // 2, 520), str(n), font=cartao._fonte(420), fill=cartao.AMARELO, anchor="mm")
    d.text((W // 2, 830), "PECHINCHAS", font=cartao._fonte(120), fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 960), "DE HOJE", font=cartao._fonte(90), fill=cartao.AMARELO, anchor="mm")
    d.text((W // 2, 1780), config.nome_canal.upper(), font=cartao._fonte(54), fill=(255, 255, 255), anchor="mm")
    return img


def _fundo_fim() -> Image.Image:
    img = Image.new("RGB", (W, H), cartao.AMARELO)
    d = ImageDraw.Draw(img)
    d.text((W // 2, 420), "AS PROMOÇÕES", font=cartao._fonte(96), fill=cartao.NAVY, anchor="mm")
    d.text((W // 2, 540), "CHEGAM PRIMEIRO", font=cartao._fonte(96), fill=cartao.NAVY, anchor="mm")
    d.text((W // 2, 660), "AO TELEGRAM", font=cartao._fonte(96), fill=cartao.VERMELHO, anchor="mm")
    d.rounded_rectangle((140, 820, W - 140, 1000), radius=60, fill=cartao.NAVY)
    d.text((W // 2, 910), "LINK NO PERFIL", font=cartao._fonte(72), fill=cartao.AMARELO, anchor="mm")
    d.text((W // 2, 1100), config.link_canal.replace("https://", ""), font=cartao._fonte(48), fill=cartao.NAVY, anchor="mm")
    return img


def _pedacos(texto: str, max_pal: int = 4) -> list[str]:
    p = texto.split()
    return [" ".join(p[i:i + max_pal]) for i in range(0, len(p), max_pal)] or [texto]


# ── montagem ────────────────────────────────────────────────────────

def gerar(itens: list[dict], semente: int | None = None) -> tuple[Path, str]:
    """Cria o MP4 e devolve (caminho, resumo para a legenda da publicação)."""
    from .motor import _oferta_de
    semente = semente if semente is not None else int(time.time())
    itens = sorted(itens, key=lambda p: p["desconto"] or 0)   # o melhor fica para o fim
    cenas = [(_fundo_intro(len(itens)), f"{len(itens)} pechinchas que encontrei hoje. A última é a melhor.")]
    for p in itens:
        img = Image.open(io.BytesIO(cartao.gerar_story(_oferta_de(p)))).convert("RGB")
        fala = _nome_curto(p["titulo"])
        if p.get("desconto"):
            fala += f", com {p['desconto']} por cento de desconto"
        if p.get("preco"):
            fala += f", agora a {_preco_falado(p['preco'])}"
        cenas.append((img, fala + "."))
    cenas.append((_fundo_fim(), "Estas promoções acabam depressa. Entra no nosso canal do Telegram, o link está no perfil."))

    tmp = PASTA / f"tmp_{semente}"
    tmp.mkdir(exist_ok=True)
    lista, voz_partes, k = [], [], 0
    for img, fala in cenas:
        a = _falar(fala)
        dur = max(2.6, (len(a) / SR + 0.45) if a is not None else len(fala) / 14)
        voz_partes.append(np.concatenate([a, np.zeros(int(SR * dur) - len(a), np.float32)]) if a is not None
                          else np.zeros(int(SR * dur), np.float32))
        peds = _pedacos(fala)
        tot = sum(len(x) for x in peds)
        for ped in peds:
            f = tmp / f"{k:03d}.jpg"
            _legenda(img, ped).save(f, "JPEG", quality=88)
            lista.append((f, dur * len(ped) / tot))
            k += 1
    with open(tmp / "lista.txt", "w") as fh:
        for f, d in lista:
            fh.write(f"file '{f.name}'\nduration {d:.3f}\n")
        fh.write(f"file '{lista[-1][0].name}'\n")
    voz = np.concatenate(voz_partes)
    mus = _musica(len(voz) / SR + 0.1, semente)[: len(voz)]
    if np.abs(voz).max() > 0:
        env = np.convolve(np.abs(voz), np.ones(2205) / 2205, "same")
        duck = np.where(env > 0.01, 0.13, 0.32)
        duck = np.convolve(duck, np.ones(4410) / 4410, "same")
        mix = voz * 0.95 + mus * duck
    else:
        mix = mus * 0.6
    mix = (mix / max(1.0, np.abs(mix).max()) * 32000).astype(np.int16)
    with wave.open(str(tmp / "audio.wav"), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(mix.tobytes())
    saida = PASTA / f"reel_{semente}.mp4"
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
           "-i", str(tmp / "audio.wav"), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "23", "-threads", "1", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-shortest",
           "-movflags", "+faststart", str(saida)]
    subprocess.run(cmd, check=True, cwd=tmp, timeout=600)
    shutil.rmtree(tmp, ignore_errors=True)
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


TAGS = "#promoções #descontos #pechinchas #portugal #poupar #ofertas"


def escolher() -> list[dict]:
    from .motor import _melhores_de_hoje
    feitas = set((db.ler_estado("reels_uids") or "").split(","))
    return [p for p in _melhores_de_hoje(12, feitas) if (p["desconto"] or 0) <= 80 and p.get("preco")][:3]


def publicar_auto(forcar: bool = False) -> str:
    if not forcar and db.contar_hoje("reels") >= 3:
        return "já saíram os 3 Reels de hoje"
    itens = escolher()
    if len(itens) < 2:
        return "ainda não há promoções novas suficientes para um Reel"
    caminho, resumo = gerar(itens)
    video = caminho.read_bytes()
    res = {}
    if config.tem_facebook and "facebook" in config.redes:
        try:
            _facebook(video, f"🔥 {len(itens)} pechinchas de hoje\n\n{resumo}\n\n"
                             f"👥 Junta-te ao grupo: {FB_GRUPO}\n📲 Chegam primeiro ao Telegram: {config.link_canal}\n\n{TAGS}")
            res["facebook"] = "ok"
        except Exception as e:
            res["facebook"] = str(e)[:120]
            db.registar_erro("facebook", f"reel: {e}")
    if config.tem_instagram and "instagram" in config.redes:
        try:
            _instagram(video, f"🔥 {len(itens)} pechinchas de hoje\n\n{resumo}\n\n"
                              f"📲 As promoções chegam primeiro ao nosso Telegram — link no perfil!\n\n{TAGS}")
            res["instagram"] = "ok"
        except Exception as e:
            res["instagram"] = str(e)[:120]
            db.registar_erro("instagram", f"reel: {e}")
    if "ok" in res.values():
        db.somar_hoje("reels")
        feitas = [x for x in (db.ler_estado("reels_uids") or "").split(",") if x]
        db.gravar_estado("reels_uids", ",".join((feitas + [p["uid"] for p in itens])[-60:]))
    return "Reel: " + json.dumps(res, ensure_ascii=False)
