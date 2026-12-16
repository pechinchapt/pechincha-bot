"""Ler o preço que vem escrito na imagem de um post reencaminhado (ex.: Descontos Dibbs).

Usa o reconhecimento de texto que já vem com o Windows 10/11 (Windows.Media.Ocr),
por isso não envia a imagem para lado nenhum nem toca na Amazon.
Noutros sistemas (ex.: servidor Linux) fica desligado e o bot pergunta o preço.
"""
import asyncio
import io
import logging
import re
import sys

from PIL import Image, ImageOps

log = logging.getLogger("ofertas.ocr")
_RE_PRECO = re.compile(r"(\d{1,4})\s?[,.]\s?(\d{2})")
_disponivel: bool | None = None


def disponivel() -> bool:
    global _disponivel
    if _disponivel is None:
        if sys.platform != "win32":
            import shutil
            _disponivel = bool(shutil.which("tesseract"))
        else:
            try:
                from winrt.windows.media.ocr import OcrEngine  # noqa: F401
                _disponivel = True
            except Exception:
                _disponivel = _instalar_windows()
    return _disponivel


def _instalar_windows() -> bool:
    """Instala sozinho a peça de leitura de texto do Windows (só na 1.ª vez)."""
    import importlib
    import subprocess
    from pathlib import Path
    req = Path(__file__).resolve().parent.parent / "requirements-windows.txt"
    log.info("A instalar a leitura de preços nas imagens (só desta vez)…")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(req)],
                       check=True, timeout=300, capture_output=True)
        importlib.invalidate_caches()
        from winrt.windows.media.ocr import OcrEngine  # noqa: F401
        log.info("Leitura de preços nas imagens instalada ✅")
        return True
    except Exception as e:
        log.warning("Leitura de texto do Windows indisponível: %s", e)
        return False


async def _ocr_windows(png: bytes) -> str:
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream

    stream = InMemoryRandomAccessStream()
    escritor = DataWriter(stream)
    escritor.write_bytes(png)
    await escritor.store_async()
    escritor.detach_stream()
    stream.seek(0)
    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()
    motor = OcrEngine.try_create_from_user_profile_languages()
    if motor is None:
        raise RuntimeError("o Windows não tem nenhum idioma de reconhecimento de texto instalado")
    res = await motor.recognize_async(bitmap)
    return res.text or ""


def _laranja(px) -> bool:
    r, g, b = px
    return r > 170 and r - b > 90 and g < 200


def _preparar(foto: Image.Image) -> bytes:
    """Recorta e limpa a zona do preço: texto preto em fundo branco, preço novo e antigo."""
    foto = foto.resize((1000, 1000)) if foto.size != (1000, 1000) else foto
    p = foto.load()
    # 1) pílula (laranja/vermelha): texto branco lá dentro passa a preto
    y0, y1 = 830, 1000
    pilula = Image.new("L", (1000, y1 - y0), 255)
    q = pilula.load()
    for y in range(y0, y1):
        xs = [x for x in range(300, 1000, 2) if _laranja(p[x, y])]
        if len(xs) < 20:
            continue
        for x in range(xs[0], xs[-1] + 1):
            r, g, b = p[x, y]
            if r > 215 and g > 200 and b > 190:
                q[x, y - y0] = 0
    # 2) preço antigo por cima da pílula: texto escuro em fundo claro
    antigo = foto.crop((400, 740, 1000, 860)).convert("L").point(lambda v: 0 if v < 130 else 255)
    a = antigo.load()
    W, H = antigo.size
    cols = [x for x in range(W) if any(a[x, y] == 0 for y in range(H))]
    if cols:
        largura = cols[-1] - cols[0] + 1
        riscadas = []
        for y in range(H):   # encontra o risco (linha horizontal) e a borda da pílula
            corrida = melhor = 0
            for x in range(W):
                corrida = corrida + 1 if a[x, y] == 0 else 0
                melhor = max(melhor, corrida)
            if melhor > max(60, largura * .5):
                riscadas.append(y)
        for y in riscadas:   # apaga o risco, mas mantém os traços verticais dos números
            for x in range(W):
                cima = next((a[x, yy] for yy in range(y - 1, max(-1, y - 8), -1) if yy not in riscadas), 255)
                baixo = next((a[x, yy] for yy in range(y + 1, min(H, y + 8)) if yy not in riscadas), 255)
                if not (cima == 0 and baixo == 0):
                    a[x, y] = 255
    return _png(pilula, 2), _png(antigo, 3)


def _png(im: Image.Image, escala: int) -> bytes:
    caixa = ImageOps.invert(im).getbbox()
    if caixa:
        im = im.crop(caixa)
    im = im.resize((max(1, im.width * escala), max(1, im.height * escala)), Image.LANCZOS)
    out = io.BytesIO()
    ImageOps.expand(im, 30, fill=255).convert("RGB").save(out, "PNG")
    return out.getvalue()


def ler_texto(png: bytes) -> str:
    if sys.platform == "win32":
        return asyncio.run(_ocr_windows(png))
    import subprocess   # servidor Linux: usa o tesseract se estiver instalado
    r = subprocess.run(["tesseract", "stdin", "-", "--psm", "7"], input=png, capture_output=True, timeout=30)
    return r.stdout.decode(errors="ignore")


def precos_da_imagem(dados: bytes) -> tuple[float | None, float | None]:
    """(preço, preço antigo) lidos da faixa de preço da imagem; (None, None) se não der."""
    if not dados or not disponivel():
        return None, None
    try:
        foto = Image.open(io.BytesIO(dados)).convert("RGB")
        png_novo, png_antigo = _preparar(foto)
        t_novo = ler_texto(png_novo)
        t_antigo = ler_texto(png_antigo)
    except Exception as e:
        log.warning("Não consegui ler o preço da imagem: %s", e)
        return None, None

    def valor(t):
        for a, b in _RE_PRECO.findall(t.replace(" ", "")):
            v = float(f"{a}.{b}")
            if 0.5 <= v <= 20000:
                return v
        return None

    novo, antigo = valor(t_novo), valor(t_antigo)
    log.info("Preço lido da imagem: novo %r -> %s · antigo %r -> %s",
             t_novo.strip()[:20], novo, t_antigo.strip()[:20], antigo)
    if antigo is not None and (novo is None or antigo <= novo):
        antigo = None
    return novo, antigo
