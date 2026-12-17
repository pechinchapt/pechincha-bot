"""Site automático da Pechincha PT (GitHub Pages, grátis).

De hora a hora gera uma página com as últimas promoções e o Top de hoje e envia-a
para o repositório <utilizador>.github.io pela API do GitHub. Só envia o que mudou.
Serve de "site" registado na Amazon Afiliados e traz visitas do Google.
"""
import base64
import hashlib
import io
import json
import logging
from datetime import timedelta
from html import escape

import requests

from . import db
from .config import agora, config, gravar_env

log = logging.getLogger("ofertas.site")
API = "https://api.github.com"
AVISO = "Enquanto Afiliado da Amazon, recebo comissões por compras qualificadas."


def _h():
    return {"Authorization": f"Bearer {config.github_token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}


def ligar(token: str) -> dict:
    """Guarda o token, descobre o utilizador e cria o repositório <utilizador>.github.io se faltar."""
    r = requests.get(f"{API}/user", headers={"Authorization": f"Bearer {token}"}, timeout=20)
    if r.status_code != 200:
        raise RuntimeError("o GitHub recusou o token (confirma que tem a permissão 'repo' / 'public_repo')")
    user = r.json()["login"]
    repo = f"{user}/{user.lower()}.github.io"
    gravar_env({"GITHUB_TOKEN": token, "GITHUB_REPO": repo})
    r = requests.get(f"{API}/repos/{repo}", headers=_h(), timeout=20)
    if r.status_code == 404:
        c = requests.post(f"{API}/user/repos", headers=_h(), timeout=30, json={
            "name": f"{user.lower()}.github.io", "description": "Pechincha PT — promoções em Portugal",
            "homepage": f"https://{user.lower()}.github.io", "auto_init": True})
        if c.status_code not in (200, 201):
            raise RuntimeError(f"não consegui criar o repositório: {c.text[:150]}")
    publicar(forcar=True)
    return {"repo": repo, "url": url_site()}


def url_site() -> str:
    if not config.github_repo:
        return ""
    return "https://" + config.github_repo.split("/", 1)[1]


# ── páginas ─────────────────────────────────────────────────────────

CATEGORIAS = [   # (nome, emoji, palavras no título) — a primeira que bater ganha
    ("Gaming", "🎮", ["ps5", "ps4", "playstation", "xbox", "nintendo", "switch", "gaming", "gamer", "comando", "jogo ps", "steam"]),
    ("Informática", "💻", ["portátil", "portatil", "laptop", "monitor", "ssd", "disco", "pen usb", "teclado", "rato ", "router", "wifi", "ups ", "impressora", "tinteiro", "ram ", "placa", "hub usb", "webcam", "pc "]),
    ("Tecnologia", "📱", ["smartphone", "telemóvel", "iphone", "samsung", "xiaomi", "tablet", "ipad", "auricular", "fones", "headphones", "earbuds", "coluna", "bluetooth", "smartwatch", "relógio inteligente", "carregador", "powerbank", "airpods", "jbl", "sony", "anker", "ugreen", "fire tv", "chromecast", "gopro", "drone", "rato", "smart", "cabo", "tv ", "televis", "câmara", "camara", "echo", "alexa", "kindle", "projetor"]),
    ("Brinquedos e Bebé", "🧸", ["brinquedo", "lego", "boneca", "puzzle", "jogo de tabuleiro", "bebé", "bebe", "infantil", "criança", "+3 anos", "1 ano", "peluche", "fraldas", "playmobil", "educa", "hot wheels", "barbie"]),
    ("Beleza e Saúde", "💄", ["perfume", "eau de", "creme", "champô", "shampoo", "maquilh", "escova de dentes", "dental", "barbear", "depila", "secador", "alisador", "sérum", "serum", "protetor solar", "vitamina", "suplemento", "oral-b", "philips one"]),
    ("Casa e Cozinha", "🏠", ["cozinha", "panela", "frigideira", "air fryer", "fritadeira", "aspirador", "robot", "cafeteira", "café", "máquina de", "liquidificadora", "varinha", "almofada", "lençol", "edredão", "toalha", "candeeiro", "lâmpada", "organizador", "garrafa", "térmic", "carrinho", "copo", "faca", "tacho", "limpeza", "detergente", "aquecedor", "ventoinha", "colchão", "micro-ondas", "microondas", "forno", "frigorífico", "torradeira", "chaleira", "batedeira", "robot de cozinha", "bimby", "ferro de", "desumidificador", "purificador", "estendal", "tapete de", "cortina", "decoração", "vela", "molduras", "cesto", "balde", "mopa", "esfregona", "panelas", "loiça", "talheres", "caneca", "lancheira", "tupperware", "cecotec", "tefal", "moulinex", "philips airfryer", "dyson", "roomba", "rowenta", "delonghi", "de'longhi", "krups", "russell hobbs"]),
    ("Ferramentas e Bricolage", "🔧", ["berbequim", "aparafusadora", "ferramenta", "bosch", "makita", "dewalt", "black+decker", "chave ", "serra", "fita métrica", "bricolage", "jardim", "mangueira"]),
    ("Desporto e Ar livre", "⚽", ["desporto", "fitness", "ginásio", "bicicleta", "trotinete", "corrida", "yoga", "haltere", "mochila", "campismo", "tenda", "bola"]),
    ("Moda", "👟", ["sapatilha", "ténis", "tenis", "camisola", "t-shirt", "casaco", "calças", "vestido", "meias", "sapato", "bota", "relógio", "carteira", "mala", "óculos", "adidas", "nike", "puma", "levi"]),
    ("Animais", "🐾", ["cão", "gato", "animal", "ração", "areia para", "pet"]),
    ("Supermercado", "🛒", ["chocolate", "café em", "cápsulas", "bebida", "snack", "azeite", "pack de", "nespresso", "dolce gusto"]),
    ("Livros", "📚", ["livro", "edição", "romance", "capa mole", "capa dura"]),
]


def categoria(titulo: str) -> tuple[str, str]:
    t = " " + (titulo or "").lower() + " "
    for nome, emo, chaves in CATEGORIAS:
        if any(k in t for k in chaves):
            return nome, emo
    return "Outros", "✨"


_CSS = """*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:120px}
body{margin:0;font:15px/1.5 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#fff;color:#111827;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}button{font:inherit;cursor:pointer}.cont{max-width:1200px;margin:0 auto;padding:0 24px}
.topo{position:sticky;top:0;z-index:20;background:#fff;border-bottom:1px solid #eef0f3}
.l1{display:flex;align-items:center;gap:28px;height:68px}
.logo{display:flex;align-items:center;gap:10px;white-space:nowrap}.logo svg{width:34px;height:34px}.logo b{font-size:19px;font-weight:800;letter-spacing:-.5px}.logo b span{font-weight:500;color:#6b7280;margin-left:3px}
.pq{flex:1;max-width:520px;position:relative}.pq input{width:100%;font:inherit;font-size:14px;padding:10px 14px 10px 40px;border:1px solid #e5e7eb;border-radius:999px;background:#f9fafb;outline:none;transition:.15s}
.pq input:focus{background:#fff;border-color:#111827;box-shadow:0 0 0 3px #1118270d}.pq svg{position:absolute;left:14px;top:50%;transform:translateY(-50%);width:16px;height:16px;stroke:#9ca3af}
.bts{margin-left:auto;display:flex;gap:8px;align-items:center}
.bt{display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:9px 16px;font-weight:600;font-size:14px;white-space:nowrap;transition:.15s}.bt svg{width:16px;height:16px;fill:currentColor}
.bt.tg{background:#229ed9;color:#fff}.bt.tg:hover{background:#1b8bc2}.bt.fb{border:1px solid #e5e7eb;color:#111827;padding:9px 12px}.bt.fb svg{fill:#1877f2}.bt.fb:hover{border-color:#cbd0d8}
.l2{display:flex;gap:26px;overflow-x:auto;scrollbar-width:none;height:46px;align-items:stretch}.l2::-webkit-scrollbar{display:none}
.chip{flex:none;border:0;background:none;padding:0;font-size:14px;font-weight:500;color:#6b7280;white-space:nowrap;border-bottom:2px solid transparent;transition:.15s}
.chip:hover{color:#111827}.chip.on,.chip.k1{color:#111827;border-bottom-color:#111827}.chip.k2{color:#111827}
.intro{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;flex-wrap:wrap;padding:32px 0 8px}
.intro h1{margin:0;font-size:30px;font-weight:800;letter-spacing:-.8px}.intro p{margin:6px 0 0;color:#6b7280;font-size:14px}
.vivo{display:inline-flex;align-items:center;gap:6px}.vivo:before{content:'';width:7px;height:7px;border-radius:50%;background:#16a34a;box-shadow:0 0 0 3px #16a34a22}
.lay{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:40px;align-items:start}
.sec{margin-top:36px}.sh{display:flex;align-items:center;gap:10px;margin-bottom:16px}.sh h2{margin:0;font-size:19px;font-weight:700;letter-spacing:-.4px}.sh .ic{display:none}
.sh .vt{margin-left:auto;color:#6b7280;font-weight:500;font-size:14px;background:none;border:0;padding:0}.sh .vt:hover{color:#111827}
.seta{width:32px;height:32px;border-radius:50%;border:1px solid #e5e7eb;background:#fff;font-size:17px;line-height:1;color:#374151}.seta:hover{border-color:#111827}
.fila{display:grid;grid-auto-flow:column;grid-auto-columns:calc((100% - 48px)/4);gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;padding:2px}.fila::-webkit-scrollbar{display:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}
.c{background:#fff;border:1px solid #eef0f3;border-radius:12px;overflow:hidden;display:flex;flex-direction:column;scroll-snap-align:start;position:relative;transition:border-color .15s,box-shadow .15s}
.c:hover{border-color:#d9dde3;box-shadow:0 6px 20px #1118270f}.c img{width:100%;aspect-ratio:1;object-fit:contain;background:#fff;padding:18px}
.c .bd{position:absolute;left:10px;top:10px;background:#fef2f2;color:#dc2626;font-weight:700;font-size:12px;border-radius:6px;padding:3px 7px}
.c .b{padding:0 14px 14px;display:flex;flex-direction:column;gap:4px;flex:1}.lj{font-size:11px;font-weight:600;letter-spacing:.4px;text-transform:uppercase;color:#9ca3af}
.c h3{margin:0;font-size:14px;font-weight:500;line-height:1.4;height:39px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;color:#1f2937}.c h3 em{font-style:normal;font-weight:700;color:#111827}
.pr{margin-top:auto;padding-top:8px;display:flex;align-items:baseline;gap:8px}.pr b{font-size:18px;font-weight:700;letter-spacing:-.3px}.pr s{font-size:13px;color:#9ca3af}.vs{font-size:11px;color:#9ca3af}
.lado{position:sticky;top:132px;display:flex;flex-direction:column;gap:20px;margin-top:36px}
.cx{background:#fff;border:1px solid #eef0f3;border-radius:12px;padding:18px}.cx h3{margin:0 0 8px;font-size:15px;font-weight:700}
.cont-h{display:none}
.tt{display:flex;align-items:center;gap:12px;padding:9px 0;border-top:1px solid #f3f4f6}.tt:first-of-type{border-top:0}
.tt .n{flex:none;width:18px;font-size:13px;font-weight:700;color:#9ca3af;text-align:center}.tt.r1 .n,.tt.r2 .n,.tt.r3 .n{color:#111827}
.tt img{flex:none;width:44px;height:44px;object-fit:contain;border-radius:8px;background:#fff}.tt .x{flex:1;min-width:0}.tt .x div{font-size:13px;color:#374151;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tt .x small{font-weight:700;font-size:14px}.tt .x small i{font-style:normal;color:#dc2626;font-size:12px;font-weight:600;margin-left:6px}.tt:hover .x div{color:#111827;text-decoration:underline}
.sub{background:#f9fafb;border-color:#eef0f3}.sub .tgi{width:40px;height:40px;border-radius:50%;background:#229ed9;display:flex;align-items:center;justify-content:center;margin-bottom:12px}.sub .tgi svg{width:20px;height:20px;fill:#fff}
.sub h3{font-size:16px}.sub p{margin:0 0 14px;font-size:13px;color:#6b7280}.sub .bt{width:100%;justify-content:center}.sub .ou{text-align:center;font-size:12px;color:#9ca3af;margin-top:10px}.sub .ou a{color:#374151;text-decoration:underline}
.so-m{display:none}.vazio{color:#6b7280;padding:24px 0}
.faixa-tg{margin-top:36px;border-radius:12px;background:#f9fafb;border:1px solid #eef0f3;padding:20px 24px;display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.faixa-tg .tgi{flex:none;width:44px;height:44px;border-radius:50%;background:#229ed9;display:flex;align-items:center;justify-content:center}.faixa-tg .tgi svg{width:22px;height:22px;fill:#fff}
.faixa-tg b{font-size:16px;display:block}.faixa-tg span{color:#6b7280;font-size:14px}.faixa-tg a.bt{margin-left:auto}
.conf{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;margin-top:64px;padding:28px 0;border-top:1px solid #eef0f3}
.conf div{display:flex;gap:12px;align-items:flex-start;font-size:13px;color:#6b7280}.conf svg{flex:none;width:22px;height:22px;stroke:#111827;fill:none;stroke-width:1.6}.conf b{display:block;color:#111827;font-size:14px;margin-bottom:2px}
footer{background:#f9fafb;border-top:1px solid #eef0f3;color:#6b7280;font-size:13px;padding:44px 0 90px}footer a{color:#374151}footer a:hover{color:#111827;text-decoration:underline}
.fcol{display:grid;grid-template-columns:1.5fr 1fr 1.2fr;gap:40px}.fcol h4{color:#111827;font-size:14px;margin:0 0 12px}.fcol p{margin:0 0 8px;line-height:1.6}.fcol ul{list-style:none;margin:0;padding:0}.fcol li{margin:0 0 8px}
.flog{margin-bottom:12px}.fbx{border-top:1px solid #e5e7eb;margin-top:32px;padding-top:18px;font-size:12px;line-height:1.6;color:#9ca3af}
.barra-tg{position:fixed;left:50%;bottom:16px;z-index:40;width:min(680px,calc(100% - 24px));background:#111827;color:#fff;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 18px;border-radius:999px;box-shadow:0 10px 30px #11182733;transform:translate(-50%,160%);transition:transform .3s}
.barra-tg.on{transform:translate(-50%,0)}.barra-tg p{margin:0;font-size:14px;flex:1;color:#d1d5db}.barra-tg p b{color:#fff;font-weight:600}
.barra-tg a{background:#229ed9;color:#fff;font-weight:600;font-size:14px;padding:9px 16px;border-radius:999px;white-space:nowrap}.barra-tg button{background:none;border:0;color:#9ca3af;font-size:20px;padding:0 8px}
@media(max-width:1100px){.fila{grid-auto-columns:calc((100% - 32px)/3)}}
@media(max-width:980px){.lay{grid-template-columns:minmax(0,1fr)}.lado{display:none}.so-m{display:block}.conf{grid-template-columns:1fr 1fr}.fcol{grid-template-columns:1fr}}
@media(max-width:620px){.cont{padding:0 16px}.l1{gap:12px;height:60px}.logo b{display:none}.bt span{display:none}.bt{padding:9px 11px}.fila{grid-auto-columns:46%;gap:12px}.grid{grid-template-columns:repeat(2,1fr);gap:12px}
.intro{padding:22px 0 0}.intro h1{font-size:24px}.sh h2{font-size:17px}.seta{display:none}.pr b{font-size:16px}.c img{padding:12px}.c .b{padding:0 10px 12px}.barra-tg p{font-size:13px}.barra-tg p b{display:none}html{scroll-padding-top:110px}}
:root{--ink:#0b1220;--ink2:#152036;--am:#ffc21a;--am2:#ffd65c;--vm:#e5383b;--vd:#0f9d58;--bg:#f5f6f8;--ln:#e6e8ec;--mu:#667085}
body{background:var(--bg)}
.topo{background:rgba(255,255,255,.92);backdrop-filter:saturate(1.6) blur(10px)}
.bt.tg{background:var(--ink);color:#fff}.bt.tg:hover{background:var(--ink2)}.bt.tg svg{fill:var(--am)}
.chip.on,.chip.k1{border-bottom-color:var(--am)}
.hero2{margin-top:20px;border-radius:20px;background:radial-gradient(900px 300px at 85% -10%,rgba(255,194,26,.18),transparent 60%),linear-gradient(135deg,var(--ink) 0%,var(--ink2) 100%);color:#fff;display:grid;grid-template-columns:1.25fr 1fr;gap:32px;padding:36px 40px;overflow:hidden}
.hero2 .eb{display:inline-flex;align-items:center;gap:8px;font-size:12px;font-weight:600;letter-spacing:.3px;color:var(--am2);background:rgba(255,194,26,.1);border:1px solid rgba(255,194,26,.25);border-radius:999px;padding:5px 12px}
.hero2 .eb:before{content:'';width:7px;height:7px;border-radius:50%;background:#22c55e;box-shadow:0 0 0 3px rgba(34,197,94,.25)}
.hero2 h1{margin:16px 0 10px;font-size:38px;line-height:1.12;letter-spacing:-1px;font-weight:800}.hero2 h1 span{color:var(--am)}
.hero2 p{margin:0 0 22px;color:#b8c0d0;font-size:15px;max-width:520px}
.hero2 .acoes{display:flex;gap:10px;flex-wrap:wrap}.hero2 .b1{display:inline-flex;align-items:center;gap:9px;background:var(--am);color:var(--ink);font-weight:700;padding:12px 20px;border-radius:12px}.hero2 .b1 svg{width:18px;height:18px;fill:var(--ink)}.hero2 .b1:hover{background:var(--am2)}
.hero2 .b2{display:inline-flex;align-items:center;padding:12px 18px;border-radius:12px;border:1px solid rgba(255,255,255,.18);color:#fff;font-weight:600}.hero2 .b2:hover{background:rgba(255,255,255,.06)}
.nums{display:flex;gap:28px;margin-top:28px;flex-wrap:wrap}.nums div b{display:block;font-size:26px;font-weight:800;letter-spacing:-.5px}.nums div span{font-size:12px;color:#8f9ab0}.nums .v{color:#ff6b6e}
.dest{background:#fff;color:var(--ink);border-radius:16px;padding:18px;display:flex;flex-direction:column;box-shadow:0 20px 50px rgba(0,0,0,.35);align-self:center;position:relative}
.dest .tag{position:absolute;top:14px;left:14px;background:var(--ink);color:var(--am);font-size:11px;font-weight:700;letter-spacing:.4px;text-transform:uppercase;border-radius:6px;padding:4px 8px}
.dest .pc{position:absolute;top:14px;right:14px;background:var(--vm);color:#fff;font-weight:800;font-size:15px;border-radius:8px;padding:4px 9px}
.dest img{width:100%;height:190px;object-fit:contain;margin:22px 0 10px}.dest h3{margin:0 0 8px;font-size:15px;font-weight:600;line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.dest .pr2{display:flex;align-items:baseline;gap:10px}.dest .pr2 b{font-size:26px;font-weight:800;letter-spacing:-.5px}.dest .pr2 s{color:#98a2b3}.dest .po{color:var(--vd);font-weight:700;font-size:13px;margin-top:2px}
.dest .ver{margin-top:14px;text-align:center;background:var(--ink);color:#fff;font-weight:700;padding:11px;border-radius:10px}.dest .ver:hover{background:var(--ink2)}
.ferr{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:22px}.ferr span{font-size:13px;color:var(--mu);margin-right:4px}
.fp{border:1px solid var(--ln);background:#fff;border-radius:999px;padding:7px 14px;font-size:13px;font-weight:500;color:#344054}.fp:hover{border-color:#c5cad3}.fp.on{background:var(--ink);border-color:var(--ink);color:#fff}
.ord{margin-left:auto;border:1px solid var(--ln);background:#fff;border-radius:10px;padding:7px 10px;font:inherit;font-size:13px;color:#344054}
.c{border-color:var(--ln)}.c .bd{background:var(--vm);color:#fff}.c .po{font-size:12px;font-weight:600;color:var(--vd)}
.c .ir{margin-top:8px;text-align:center;font-size:13px;font-weight:600;color:var(--ink);border:1px solid var(--ln);border-radius:9px;padding:7px;transition:.15s}.c:hover .ir{background:var(--am);border-color:var(--am)}
.sub .tgi,.faixa-tg .tgi{background:var(--ink)}.sub .tgi svg,.faixa-tg .tgi svg{fill:var(--am)}.sub .bt.tg,.faixa-tg .bt.tg{background:var(--am);color:var(--ink)}.sub .bt.tg svg{fill:var(--ink)}.sub .bt.tg:hover,.faixa-tg .bt.tg:hover{background:var(--am2)}
.faixa-tg{background:linear-gradient(135deg,#fff8e1,#fff);border-color:#ffe7a3}
.dica{margin-top:36px;display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.dica div{background:#fff;border:1px solid var(--ln);border-radius:14px;padding:18px}.dica b{display:block;margin-bottom:6px;font-size:15px}.dica p{margin:0;font-size:13px;color:var(--mu);line-height:1.55}.dica i{font-style:normal;display:inline-flex;width:30px;height:30px;border-radius:9px;background:#fff4cc;align-items:center;justify-content:center;margin-bottom:10px;font-weight:800;color:#8a6200}
.barra-tg{background:var(--ink)}.barra-tg a{background:var(--am);color:var(--ink)}
@media(max-width:900px){.hero2{grid-template-columns:1fr;padding:26px 22px}.hero2 h1{font-size:28px}.dest{display:none}.dica{grid-template-columns:1fr}.ord{margin-left:0}}
.pop{position:fixed;inset:0;z-index:60;background:rgba(11,18,32,.62);backdrop-filter:blur(3px);display:flex;align-items:center;justify-content:center;padding:16px;opacity:0;pointer-events:none;transition:opacity .25s}
.pop.on{opacity:1;pointer-events:auto}.pop .cx3{background:#fff;border-radius:20px;max-width:440px;width:100%;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.4);transform:translateY(14px) scale(.98);transition:transform .25s}.pop.on .cx3{transform:none}
.pop .ic3{width:52px;height:52px;border-radius:14px;background:var(--am);display:flex;align-items:center;justify-content:center;margin-bottom:16px}.pop .ic3 svg{width:26px;height:26px;fill:var(--ink)}.pop h3{font-size:27px!important;margin-bottom:10px!important}.pop .tp{padding:30px 28px 24px!important;background:radial-gradient(500px 160px at 90% -20%,rgba(255,194,26,.25),transparent 60%),linear-gradient(135deg,var(--ink),var(--ink2));color:#fff;padding:24px 24px 20px;position:relative}
.pop .tp small{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.5px;text-transform:uppercase;color:var(--am);margin-bottom:8px}.pop h3{margin:0 0 6px;font-size:23px;line-height:1.2;letter-spacing:-.4px}.pop .tp p{margin:0;color:#b8c0d0;font-size:14px}
.pop .x{position:absolute;top:10px;right:12px;background:rgba(255,255,255,.1);border:0;color:#fff;width:30px;height:30px;border-radius:50%;font-size:18px;line-height:1}
.pop .lst{padding:14px 20px 4px}.pop .it{display:flex;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid #f0f1f4}.pop .it:last-child{border-bottom:0}
.pop .it img{width:46px;height:46px;object-fit:contain;flex:none}.pop .it div{flex:1;min-width:0;font-size:13px;color:#344054}.pop .it div span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pop .it b{font-size:14px;color:var(--ink)}.pop .it i{font-style:normal;background:var(--vm);color:#fff;font-weight:700;font-size:12px;border-radius:6px;padding:2px 6px}
.pop .bx{padding:14px 20px 20px}.pop .go{display:flex;align-items:center;justify-content:center;gap:9px;background:var(--am);color:var(--ink);font-weight:800;font-size:16px;padding:14px;border-radius:12px}.pop .go svg{width:18px;height:18px;fill:var(--ink)}.pop .go:hover{background:var(--am2)}
.pop .go2{display:flex;align-items:center;justify-content:center;gap:9px;margin-top:8px;border:1px solid var(--ln);color:var(--ink);font-weight:700;font-size:15px;padding:12px;border-radius:12px}.pop .go2 svg{width:18px;height:18px;fill:#1877f2}.pop .go2:hover{background:#f2f4f7}.pop .nao{display:block;width:100%;margin-top:8px;background:none;border:0;color:#98a2b3;font-size:13px;padding:6px}.pop .ok{display:flex;justify-content:center;gap:14px;margin-top:10px;font-size:12px;color:#667085}
.toast{position:fixed;left:16px;bottom:84px;z-index:45;width:min(360px,calc(100% - 32px));background:#fff;border:1px solid var(--ln);border-radius:14px;box-shadow:0 14px 40px rgba(11,18,32,.18);display:flex;gap:12px;padding:12px;align-items:center;transform:translateX(-120%);transition:transform .35s cubic-bezier(.2,.8,.2,1)}
.toast.on{transform:none}.toast img{width:52px;height:52px;object-fit:contain;flex:none}.toast .tx{flex:1;min-width:0;font-size:12px;color:#667085}.toast .tx b{display:block;color:var(--ink);font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.toast .tx em{font-style:normal;color:var(--vm);font-weight:700}.toast .tx a{display:inline-block;margin-top:5px;font-weight:700;color:var(--ink);background:var(--am);border-radius:8px;padding:4px 9px}.toast .fx{align-self:flex-start;background:none;border:0;color:#98a2b3;font-size:16px}
@media(max-width:620px){.toast{bottom:76px;left:8px;width:calc(100% - 16px)}}
.dest{padding:0}.dest .sl{display:none;flex-direction:column;padding:18px 18px 30px;position:relative;color:var(--ink)}.dest .sl.on{display:flex;animation:fd .4s ease}
@keyframes fd{from{opacity:0;transform:translateX(12px)}to{opacity:1;transform:none}}
.dest .ca{position:absolute;top:120px;width:34px;height:34px;border-radius:50%;border:1px solid var(--ln);background:#fff;color:var(--ink);font-size:20px;line-height:1;box-shadow:0 4px 12px rgba(0,0,0,.12);z-index:2}.dest .ce{left:10px}.dest .cd{right:10px}.dest .ca:hover{background:var(--am);border-color:var(--am)}
.dest .pts{position:absolute;bottom:11px;left:0;right:0;display:flex;justify-content:center;gap:6px}.dest .pts i{width:7px;height:7px;border-radius:50%;background:#d0d5dd;transition:.2s}.dest .pts i.on{background:var(--ink);width:20px;border-radius:4px}
.topo{background:var(--ink)!important;backdrop-filter:none;border-bottom:1px solid #1d2a45}
.topo .logo b{color:#fff}.topo .logo b span{color:#8f9ab0}.topo .logo svg rect{fill:var(--am)}.topo .logo svg path{fill:var(--ink)}.topo .logo svg circle{fill:var(--am)}
.topo .pq input{background:#16213a;border-color:#26355a;color:#fff}.topo .pq input::placeholder{color:#8f9ab0}.topo .pq input:focus{background:#1b2846;border-color:var(--am);box-shadow:0 0 0 3px rgba(255,194,26,.15)}.topo .pq svg{stroke:#8f9ab0}
.topo .bt.tg{background:var(--am);color:var(--ink)}.topo .bt.tg svg{fill:var(--ink)}.topo .bt.tg:hover{background:var(--am2)}.topo .bt.fb{background:transparent;border-color:#26355a;color:#fff}.topo .bt.fb svg{fill:#fff}
.topo .chip{color:#aab3c5}.topo .chip:hover{color:#fff}.topo .chip.on,.topo .chip.k1{color:#fff;border-bottom-color:var(--am)}.topo .chip.k2{color:#fff}"""

_JS = """const q=document.getElementById('q'),chips=[...document.querySelectorAll('.chip[data-cat]')],res=document.getElementById('res'),
normal=document.getElementById('normal'),todos=[...document.querySelectorAll('#todos .c')];let cat='';
const sem=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
let pm=0,dm=0;const ordS=document.getElementById('ord');
function filtrar(){const t=sem(q.value.trim());if(!t&&!cat&&!pm&&!dm&&ordS.value==='q'){res.hidden=true;normal.hidden=false;return}
normal.hidden=true;res.hidden=false;let n=0;const g=document.getElementById('resgrid');g.innerHTML='';
const o=ordS.value,lista=todos.filter(c=>(!cat||c.dataset.cat===cat)&&(!t||sem(c.dataset.t).includes(t))&&(!pm||(+c.dataset.p>0&&+c.dataset.p<=pm))&&(!dm||+c.dataset.d>=dm));
lista.sort((a,b)=>o==='d'?b.dataset.d-a.dataset.d:o==='p'?((+a.dataset.p||1e9)-(+b.dataset.p||1e9)):(b.dataset.q>a.dataset.q?1:-1));
lista.forEach(c=>{g.appendChild(c.cloneNode(true));n++});
document.getElementById('restit').textContent=(cat||(pm?'Até '+pm+' €':dm?'-'+dm+'% ou mais':'Todas as promoções'))+(t?' · "'+q.value.trim()+'"':'')+' ('+n+')';
document.getElementById('resvazio').hidden=n>0;window.scrollTo({top:0,behavior:'smooth'})}
q.addEventListener('input',filtrar);ordS.onchange=filtrar;
document.querySelectorAll('.fp').forEach(b=>b.onclick=()=>{const on=!b.classList.contains('on');document.querySelectorAll('.fp').forEach(x=>x.classList.remove('on'));pm=on?+(b.dataset.pm||0):0;dm=on?+(b.dataset.dm||0):0;if(on)b.classList.add('on');filtrar()});
function escolher(c){cat=c;chips.forEach(x=>x.classList.toggle('on',x.dataset.cat===c&&c!==''));filtrar()}
chips.forEach(b=>b.onclick=()=>escolher(b.dataset.cat));
document.querySelectorAll('[data-ir]').forEach(b=>b.onclick=()=>{q.value='';escolher('');setTimeout(()=>document.getElementById(b.dataset.ir).scrollIntoView(),50)});
document.querySelectorAll('.vt[data-cat]').forEach(b=>b.onclick=()=>escolher(b.dataset.cat));
const barra=document.getElementById('barra-tg');
window.addEventListener('scroll',()=>{barra.classList.toggle('on',scrollY>600)},{passive:true});
document.querySelectorAll('[data-fechar]').forEach(b=>b.onclick=()=>barra.classList.remove('on'));
document.querySelectorAll('.seta').forEach(b=>b.onclick=()=>{const f=document.getElementById(b.dataset.f);f.scrollBy({left:(b.dataset.d==='1'?1:-1)*f.clientWidth*.9,behavior:'smooth'})});
(function(){var pop=document.getElementById('pop');function fechar(){pop.classList.remove('on')}
document.querySelectorAll('[data-pf]').forEach(function(b){b.onclick=fechar});pop.onclick=function(e){if(e.target===pop)fechar()};document.addEventListener('keydown',function(e){if(e.key==='Escape')fechar()});
var visto=false;try{visto=!!sessionStorage.getItem('popv')}catch(e){}
if(!visto){setTimeout(function(){pop.classList.add('on');try{sessionStorage.setItem('popv','1')}catch(e){}},1000)}})();
(function(){var d=document.getElementById('dest');if(!d)return;var sl=d.querySelectorAll('.sl'),pt=d.querySelectorAll('.pts i');if(sl.length<2)return;var i=0,pausa=false;
function vai(n){sl[i].classList.remove('on');pt[i].classList.remove('on');i=(n+sl.length)%sl.length;sl[i].classList.add('on');pt[i].classList.add('on')}
d.querySelector('.ce').onclick=function(){vai(i-1)};d.querySelector('.cd').onclick=function(){vai(i+1)};pt.forEach(function(p,k){p.onclick=function(){vai(k)}});
d.onmouseenter=function(){pausa=true};d.onmouseleave=function(){pausa=false};setInterval(function(){if(!pausa&&!document.hidden)vai(i+1)},5000)})();"""


def _preco(v):
    return f"{v:.2f}".replace(".", ",") + " €"


def _img_nome(uid: str) -> str:
    return "p/" + uid.replace(":", "_") + ".jpg"


def _link_site() -> str:
    """Link de convite "Site" (para saber quantos membros vêm do site)."""
    try:
        from . import convites
        for c in convites.estado():
            if c.get("nome") == "Site" and c.get("link"):
                return c["link"]
    except Exception:
        pass
    return ""


def _antes(p) -> str:
    if p["preco"] and p["desconto"] and 0 < p["desconto"] < 95:
        return _preco(p["preco"] / (1 - p["desconto"] / 100))
    return ""


def _titulo_html(t: str) -> str:
    marca, sep, resto = (t or "").partition(" · ")
    if sep and len(marca) <= 30:
        return f"<em>{escape(marca)}</em> · {escape(resto[:110])}"
    return escape(t[:120])


LOJA = {"amazon": "Amazon.es", "aliexpress": "AliExpress"}
FB_GRUPO = "https://www.facebook.com/groups/1684188739917527"


def _cartao(p, ident: str = "") -> str:
    quando = p["publicada_em"]
    cat, _ = categoria(p["titulo"])
    loja = LOJA.get(p["uid"].split(":")[0], "Loja")
    bd = f'<span class="bd">-{p["desconto"]}%</span>' if p["desconto"] else ""
    antes = _antes(p)
    pr = (f'<div class="pr"><b>{_preco(p["preco"])}</b>' + (f"<s>{antes}</s>" if antes else "") + "</div>") if p["preco"] else '<div class="pr"><b>Ver preço</b></div>'
    poup = ""
    if p["preco"] and p["desconto"] and 0 < p["desconto"] < 95:
        v = p["preco"] / (1 - p["desconto"] / 100) - p["preco"]
        if v >= 1:
            poup = f'<span class="po">Poupas {_preco(v)}</span>'
    return (f'<a class="c" data-u="{escape(p["uid"])}" data-p="{p["preco"] or 0}" data-d="{p["desconto"] or 0}" data-q="{escape(p["publicada_em"])}" data-cat="{escape(cat)}" data-t="{escape(p["titulo"].lower())}" href="{escape(p["url"])}" '
            f'rel="sponsored nofollow noopener" target="_blank">{bd}<img loading="lazy" src="{_img_nome(p["uid"])}" alt="">'
            f'<div class="b"><span class="lj">{loja}</span><h3>{_titulo_html(p["titulo"])}</h3>{pr}'
            f'{poup}<span class="vs">Visto às {quando[11:16]} de {quando[8:10]}/{quando[5:7]}</span><span class="ir">Ver na Amazon</span></div></a>')


def _pct(t) -> str:
    return f"<i>-{t['desconto']}%</i>" if t["desconto"] else ""


def _secao(ident, icone, titulo, itens, cat="", grelha=False) -> str:
    if not itens:
        return ""
    vt = f'<button class="vt" data-cat="{escape(cat)}">Ver todas →</button>' if cat else ""
    if grelha:
        return (f'<section class="sec" id="{ident}"><div class="sh"><span class="ic">{icone}</span><h2>{escape(titulo)}</h2>{vt}</div>'
                f'<div class="grid">{"".join(_cartao(p) for p in itens)}</div></section>')
    setas = (f'<button class="seta" data-f="f-{ident}" data-d="0" aria-label="Anterior">‹</button>'
             f'<button class="seta" data-f="f-{ident}" data-d="1" aria-label="Seguinte">›</button>') if len(itens) > 4 else ""
    if not vt and setas:
        setas = setas.replace('class="seta"', 'class="seta" style="margin-left:auto"', 1)
    return (f'<section class="sec" id="{ident}"><div class="sh"><span class="ic">{icone}</span><h2>{escape(titulo)}</h2>{vt}{setas}</div>'
            f'<div class="fila" id="f-{ident}">{"".join(_cartao(p) for p in itens)}</div></section>')


def _url_cliques() -> str:
    """Endereço público do servidor (o mesmo do painel), lido da configuração do Caddy. Vazio no PC."""
    import os
    u = os.getenv("PECHINCHA_URL_CLIQUES", "")
    if u:
        return u
    try:
        for linha in open("/etc/caddy/Caddyfile", encoding="utf-8"):
            linha = linha.strip()
            if linha and not linha.startswith("#"):
                host = linha.split()[0].rstrip("{").strip()
                return f"https://{host}/c" if host else ""
    except Exception:
        pass
    return ""


def _js_cliques() -> str:
    """Conta visitas e cliques (anónimo) e, a quem vem do anúncio, troca o convite do Telegram pelo link "Anúncio Facebook"."""
    u = _url_cliques()
    if not u:
        return ""
    try:
        from . import convites
        lan = convites.link_de("Anúncio Facebook")
    except Exception:
        lan = ""
    return ("<script>(function(){var U=" + json.dumps(u) + ",LA=" + json.dumps(lan) + ",a=0;"
            "try{if(/fbclid|utm_/.test(location.search))sessionStorage.setItem('an','1');a=sessionStorage.getItem('an')?1:0}"
            "catch(e){a=/fbclid|utm_/.test(location.search)?1:0}"
            "function env(o){var d=JSON.stringify(o);try{navigator.sendBeacon?navigator.sendBeacon(U,new Blob([d],{type:'text/plain'})):"
            "fetch(U,{method:'POST',body:d,keepalive:true,mode:'no-cors'})}catch(x){}}"
            "if(a&&LA)document.querySelectorAll('a[href*=\"t.me/\"]').forEach(function(l){l.href=LA});"
            "env({u:'visita',a:a});"
            "document.addEventListener('click',function(e){var l=e.target.closest&&e.target.closest('a');if(!l)return;"
            "var u=l.getAttribute('data-u');if(!u&&/t\\.me\\//.test(l.href))u='telegram';if(!u&&/facebook\\.com\\/groups/.test(l.href))u='fbgrupo';if(!u)return;"
            "var h=l.querySelector('h3,.x div');env({u:u,t:(h?h.textContent:'').slice(0,90),a:a})},true)})()</script>")


def _pagina(pubs: list[dict], top: list[dict]) -> str:
    agora_dt = agora()
    agora_txt = agora_dt.strftime("%d/%m/%Y às %H:%M")
    hoje = agora_dt.strftime("%Y-%m-%d")
    n_hoje = sum(1 for p in pubs if p["publicada_em"][:10] == hoje)

    top_html = "".join(
        f'<a class="tt r{i}" data-u="{escape(t["uid"])}" href="{escape(t["url"])}" rel="sponsored nofollow noopener" target="_blank"><span class="n">{i}</span>'
        f'<img loading="lazy" src="{_img_nome(t["uid"])}" alt=""><span class="x"><div>{escape(t["titulo"][:80])}</div>'
        f'<small>{_preco(t["preco"]) if t["preco"] else ""}{_pct(t)}</small></span></a>'
        for i, t in enumerate(top, 1))
    top_cx = f'<div class="cx"><h3>Top {len(top)} de hoje</h3>{top_html}</div>' if top else ""

    canal = _link_site() or ("https://" + config.link_canal if not config.link_canal.startswith("http") else config.link_canal)
    fb = f"https://www.facebook.com/{config.fb_page_id}" if config.fb_page_id else ""
    ig = "https://www.instagram.com/pechinchaportugal"
    ico_tg = '<svg viewBox="0 0 24 24"><path d="M21.9 4.3 18.7 19.4c-.2 1-.9 1.3-1.8.8l-4.9-3.6-2.4 2.3c-.3.3-.5.5-1 .5l.4-5 9-8.2c.4-.4-.1-.6-.6-.2L6.3 13 1.5 11.5c-1-.3-1-1 .2-1.5l18.8-7.2c.9-.3 1.6.2 1.4 1.5z"/></svg>'
    ico_fb = '<svg viewBox="0 0 24 24"><path d="M24 12a12 12 0 1 0-13.9 11.9v-8.4H7.1V12h3V9.4c0-3 1.8-4.7 4.5-4.7 1.3 0 2.7.2 2.7.2v2.9h-1.5c-1.5 0-2 .9-2 1.9V12h3.4l-.5 3.5h-2.9v8.4A12 12 0 0 0 24 12z"/></svg>'
    bts = f'<a class="bt tg" href="{canal}">{ico_tg}<span>Receber no Telegram</span></a>'
    if fb:
        bts = f'<a class="bt fb" href="{FB_GRUPO}" target="_blank" rel="noopener" aria-label="Grupo do Facebook">{ico_fb}</a>' + bts
    sub = (f'<div class="cx sub"><span class="tgi">{ico_tg}</span><h3>Recebe as promoções no telemóvel</h3><p>Gratuito e sem registo. Avisamos-te assim que surge uma boa promoção.</p>'
           f'<a class="bt tg" href="{canal}">Entrar no canal do Telegram</a>'
           + f'<div class="ou">ou junta-te ao nosso <a href="{FB_GRUPO}" target="_blank" rel="noopener">grupo do Facebook</a></div>' + "</div>")

    hoje_p = [p for p in pubs if p["publicada_em"][:10] == hoje] or pubs
    com_d = [p["desconto"] for p in hoje_p if p["desconto"] and p["desconto"] <= 80]
    media = round(sum(com_d) / len(com_d)) if com_d else 0
    maior = max(com_d) if com_d else 0
    cand = ([p for p in hoje_p if p["preco"] and p["preco"] >= 10 and 40 <= (p["desconto"] or 0) <= 80 and " · " in p["titulo"]]
            or [p for p in hoje_p if p["preco"] and 30 <= (p["desconto"] or 0) <= 80] or pubs[:1])
    cand = sorted(cand, key=lambda p: -(p["desconto"] or 0))
    vistos_d, escolhidos = set(), []
    for p in cand:
        chave = (p["titulo"] or "")[:25]
        if chave in vistos_d:
            continue
        vistos_d.add(chave)
        escolhidos.append(p)
        if len(escolhidos) == 5:
            break
    slides = []
    for i, d in enumerate(escolhidos):
        antes_d = _antes(d)
        poup_d = f'<div class="po">Poupas {_preco(d["preco"] / (1 - d["desconto"] / 100) - d["preco"])}</div>' if antes_d else ""
        slides.append(f'<a class="sl{" on" if i == 0 else ""}" data-u="{escape(d["uid"])}" href="{escape(d["url"])}" rel="sponsored nofollow noopener" target="_blank">'
                      f'<span class="tag">Promoção do momento</span>' + (f'<span class="pc">-{d["desconto"]}%</span>' if d["desconto"] else "") +
                      f'<img src="{_img_nome(d["uid"])}" alt="" loading="{"eager" if i == 0 else "lazy"}"><h3>{escape(d["titulo"][:110])}</h3>'
                      f'<div class="pr2"><b>{_preco(d["preco"]) if d["preco"] else "Ver preço"}</b>' + (f"<s>{antes_d}</s>" if antes_d else "") + f'</div>{poup_d}'
                      f'<span class="ver">Ver promoção na Amazon</span></a>')
    dest_html = ""
    if slides:
        nav = ""
        if len(slides) > 1:
            nav = ('<button class="ca ce" aria-label="Anterior">‹</button><button class="ca cd" aria-label="Seguinte">›</button><div class="pts">'
                   + "".join(f'<i class="{"on" if i == 0 else ""}"></i>' for i in range(len(slides))) + '</div>')
        dest_html = f'<div class="dest" id="dest">{"".join(slides)}{nav}</div>'
    hero = (f'<section class="hero2"><div><span class="eb">Atualizado às {agora_dt.strftime("%H:%M")} · {n_hoje} promoções hoje</span>'
            f'<h1>As maiores descidas de preço do dia, <span>escolhidas para ti.</span></h1>'
            f'<p>Todos os dias analisamos centenas de promoções da Amazon.es com entrega em Portugal e mostramos só as que valem a pena, com o preço e a hora a que foram vistas.</p>'
            f'<div class="acoes"><a class="b1" href="{canal}">{ico_tg}Receber no Telegram</a><a class="b2" href="#descontos">Ver maiores descontos</a></div>'
            f'<div class="nums"><div><b class="v">-{maior}%</b><span>maior desconto hoje</span></div><div><b>-{media}%</b><span>desconto médio</span></div><div><b>{n_hoje}</b><span>promoções hoje</span></div></div>'
            f'</div>{dest_html}</section>')

    por_cat: dict[str, list] = {}
    for p in pubs:
        por_cat.setdefault(categoria(p["titulo"])[0], []).append(p)
    emo = {n: e for n, e, _ in CATEGORIAS} | {"Outros": "✨"}
    ordem = sorted(por_cat, key=lambda c: (c == "Outros", -len(por_cat[c])))
    chips = ('<button class="chip k1" data-ir="novas">Novidades</button><button class="chip k2" data-ir="descontos">Maiores descontos</button>'
             + "".join(f'<button class="chip" data-cat="{escape(c)}">{escape(c)}</button>' for c in ordem))
    melhores = sorted(pubs, key=lambda p: p["desconto"] or 0, reverse=True)[:12]
    blocos = "".join(_secao(f"cat{i}", emo.get(c, "✨"), c, sorted(por_cat[c], key=lambda p: p["desconto"] or 0, reverse=True)[:12], cat=c)
                     for i, c in enumerate(ordem))
    pesquisa_svg = '<svg viewBox="0 0 24 24" fill="none" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>'
    rodape = f'<a href="{canal}">Telegram</a>' + (f' · <a href="{fb}">Facebook</a>' if fb else "") + f' · <a href="{ig}">Instagram</a>'

    return f"""<!doctype html><html lang="pt-PT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pechincha PT — as melhores promoções do dia em Portugal</title>
<meta name="description" content="As melhores promoções da Amazon.es e outras lojas para Portugal, por categoria, atualizadas de hora a hora. Top 10 do dia.">
<meta property="og:title" content="Pechincha PT — promoções do dia"><meta property="og:description" content="{n_hoje} promoções novas hoje. Atualizado de hora a hora.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet"><style>{_CSS}</style></head><body>
<div class="topo"><div class="cont"><div class="l1"><a class="logo" href="./"><svg viewBox="0 0 34 34"><rect width="34" height="34" rx="9" fill="#111827"/><path d="M9 10.5c0-.8.7-1.5 1.5-1.5h6.4c.4 0 .8.2 1.1.4l7 7c.6.6.6 1.5 0 2.1l-6.4 6.4c-.6.6-1.5.6-2.1 0l-7-7c-.3-.3-.5-.7-.5-1.1z" fill="#ffcc00"/><circle cx="13" cy="13" r="1.6" fill="#111827"/></svg><b>Pechincha<span>PT</span></b></a>
<label class="pq">{pesquisa_svg}<input id="q" type="search" placeholder="Pesquisar produtos ou marcas" autocomplete="off"></label><div class="bts">{bts}</div></div>
<div class="l2">{chips}</div></div></div>
<div class="cont">
{hero}
<div class="lay"><main>
<section id="res" hidden class="sec"><div class="sh"><h2 id="restit">Resultados</h2></div><div class="grid" id="resgrid"></div>
<p class="vazio" id="resvazio" hidden>Nada encontrado agora. Chegam promoções novas ao longo do dia.</p></section>
<div class="ferr"><span>Filtrar:</span><button class="fp" data-pm="10">Até 10 €</button><button class="fp" data-pm="25">Até 25 €</button><button class="fp" data-pm="50">Até 50 €</button><button class="fp" data-dm="50">-50% ou mais</button>
<select class="ord" id="ord" aria-label="Ordenar"><option value="q">Mais recentes</option><option value="d">Maior desconto</option><option value="p">Preço mais baixo</option></select></div>
<div id="normal">
{_secao("novas", "", "Acabadas de chegar", pubs[:12])}
<div class="so-m sec">{top_cx}</div>
<div class="faixa-tg"><span class="tgi">{ico_tg}</span><div><b>As melhores promoções esgotam depressa</b><span>Recebe cada uma no telemóvel, no momento em que sai.</span></div><a class="bt tg cta-tg" href="{canal}">Entrar no canal do Telegram</a></div>
{_secao("descontos", "", "Maiores descontos", melhores)}
<div class="so-m sec">{sub}</div>
{blocos or '<p class="vazio">As promoções aparecem aqui ao longo do dia.</p>'}
</div></main>
<aside class="lado">{sub}{top_cx}</aside></div>
<div class="dica">
<div><i>1</i><b>Confirma o preço na loja</b><p>Os preços da Amazon mudam várias vezes por dia. Cada promoção mostra a hora a que a vimos: quanto mais recente, mais provável é que ainda esteja ativa.</p></div>
<div><i>2</i><b>Desconfia de "antes" inflacionados</b><p>Damos destaque a descidas reais de preço e a marcas conhecidas. Se o "antes" te parecer exagerado, compara com outras lojas antes de comprar.</p></div>
<div><i>3</i><b>As melhores esgotam depressa</b><p>As promoções de 50% ou mais costumam durar poucas horas. No Telegram recebes cada uma no momento em que sai, sem teres de vir ao site.</p></div>
</div>
<div class="conf">
<div><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><span><b>Preço com hora</b>Cada promoção mostra quando o preço foi visto.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/></svg><span><b>Compra segura</b>A compra é feita diretamente na Amazon.es.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M3 12h18M12 3v18"/><circle cx="12" cy="12" r="9"/></svg><span><b>Sem custos</b>Pagas o mesmo preço que na loja.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M4 4h16v12H8l-4 4z"/></svg><span><b>Sem registo</b>Nem email, nem conta, nem spam.</span></div>
</div>
<div id="todos" hidden>{"".join(_cartao(p) for p in pubs)}</div></div>
<footer><div class="cont"><div class="fcol">
<div><div class="flog"><a class="logo" href="./"><svg viewBox="0 0 34 34"><rect width="34" height="34" rx="9" fill="#111827"/><path d="M9 10.5c0-.8.7-1.5 1.5-1.5h6.4c.4 0 .8.2 1.1.4l7 7c.6.6.6 1.5 0 2.1l-6.4 6.4c-.6.6-1.5.6-2.1 0l-7-7c-.3-.3-.5-.7-.5-1.1z" fill="#ffcc00"/><circle cx="13" cy="13" r="1.6" fill="#111827"/></svg><b>Pechincha<span>PT</span></b></a></div><p>Projeto português que reúne todos os dias as melhores promoções online, para poupares tempo e dinheiro.</p><p>Encontraste um erro num preço? Fala connosco no <a href="{fb or canal}" target="_blank" rel="noopener">Facebook</a>.</p></div>
<div><h4>Segue-nos</h4><ul><li><a href="{canal}">Canal do Telegram</a></li>{f'<li><a href="{fb}" target="_blank" rel="noopener">Página do Facebook</a></li>' if fb else ''}<li><a href="{FB_GRUPO}" target="_blank" rel="noopener">Grupo do Facebook</a></li><li><a href="{ig}" target="_blank" rel="noopener">Instagram</a></li></ul></div>
<div><h4>Como funciona</h4><p>Quando compras através dos nossos links, a loja pode pagar-nos uma pequena comissão. O preço para ti é exatamente o mesmo, e é isso que mantém o projeto gratuito.</p></div>
</div><div class="fbx">{AVISO} Preços e disponibilidade podem mudar a qualquer momento: confirma sempre na loja antes de comprar. Última atualização: {agora_txt}.<br>© {agora_dt.year} Pechincha PT</div></div></footer>
<div class="barra-tg" id="barra-tg"><p><b>Não percas a próxima promoção.</b> Recebe-as no Telegram, grátis.</p><a href="{canal}">Entrar</a><button data-fechar="barra" aria-label="Fechar">×</button></div>
<div class="pop" id="pop" role="dialog" aria-modal="true" aria-labelledby="popT"><div class="cx3">
<div class="tp"><button class="x" data-pf aria-label="Fechar">×</button><div class="ic3">{ico_tg}</div><small>Canal grátis no Telegram</small>
<h3 id="popT">Os descontos chegam primeiro ao Telegram.</h3><p>As melhores promoções esgotam em poucas horas. No nosso canal recebes cada uma no momento em que aparece, antes de chegar ao site.</p></div>
<div class="bx"><a class="go" href="{canal}">Fica a par de tudo · Entrar no canal</a><a class="go2" href="{FB_GRUPO}" target="_blank" rel="noopener">{ico_fb}Prefiro o grupo do Facebook</a><button class="nao" data-pf>Agora não</button>
<div class="ok"><span>✓ Grátis</span><span>✓ Sem registo</span><span>✓ Sais quando quiseres</span></div></div></div></div>
<script>{_JS}</script>{_js_cliques()}</body></html>"""


# ── envio para o GitHub ─────────────────────────────────────────────

def _enviar(caminho: str, conteudo: bytes, shas: dict) -> bool:
    digest = hashlib.sha1(conteudo).hexdigest()
    if shas.get(caminho, {}).get("digest") == digest:
        return False
    url = f"{API}/repos/{config.github_repo}/contents/{caminho}"
    sha = shas.get(caminho, {}).get("sha")
    if not sha:
        r = requests.get(url, headers=_h(), timeout=20)
        if r.status_code == 200:
            sha = r.json().get("sha")
    corpo = {"message": f"Atualizar {caminho}", "content": base64.b64encode(conteudo).decode()}
    if sha:
        corpo["sha"] = sha
    r = requests.put(url, headers=_h(), json=corpo, timeout=60)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"GitHub {r.status_code}: {r.text[:150]}")
    shas[caminho] = {"sha": r.json()["content"]["sha"], "digest": digest}
    return True


def publicar(forcar: bool = False) -> dict:
    if not (config.github_token and config.github_repo):
        return {"ligado": False}
    from . import cartao, motor
    pubs = db.publicadas_desde(agora() - timedelta(days=3))
    vistos, unicos = set(), []
    import re
    def _titulo_mau(t):  # publicações antigas que ficaram com o cabeçalho do outro canal como título
        return bool(re.search(r"(mega|excelente|bom) preço!|mínimo histórico!", (t or "").lower()))
    pubs = [p for p in pubs if not _titulo_mau(p["titulo"])]
    for p in reversed(pubs):
        if p["uid"] not in vistos:
            vistos.add(p["uid"])
            unicos.append(p)
    unicos = unicos[:80]
    top = [t for t in motor.itens_top10() if not _titulo_mau(t["titulo"])]
    if len(top) < 3:   # de manhã cedo: usa as últimas 24 h
        vistos_t, top = set(), []
        for p in sorted(db.publicadas_desde(agora() - timedelta(hours=24)), key=lambda p: p["desconto"] or 0, reverse=True):
            if p["uid"] not in vistos_t and not _titulo_mau(p["titulo"]):
                vistos_t.add(p["uid"])
                top.append(p)
        top = top[:10]
    shas = json.loads(db.ler_estado("site_shas") or "{}")
    if forcar:
        shas = {k: {"sha": v.get("sha")} for k, v in shas.items()}
    enviados = 0
    com_img = list(unicos) + [t for t in top if t["uid"] not in vistos]
    for p in com_img:
        nome = _img_nome(p["uid"])
        if nome in shas and not forcar:
            continue
        try:
            o = motor._oferta_de(p)
            img = cartao.foto_produto(o)
            if img is None:
                from PIL import Image
                im = Image.open(io.BytesIO(cartao.gerar(o)))
                im.thumbnail((480, 480))
                out = io.BytesIO()
                im.save(out, "JPEG", quality=82)
                img = out.getvalue()
            enviados += _enviar(nome, img, shas)
        except Exception as e:
            log.warning("imagem do site %s: %s", p["uid"], e)
    enviados += _enviar("index.html", _pagina(unicos, top).encode(), shas)
    db.gravar_estado("site_shas", json.dumps(shas))
    db.gravar_estado("site_ultima", agora().isoformat(timespec="minutes"))
    return {"ligado": True, "enviados": enviados, "url": url_site()}


def estado() -> dict:
    return {"ligado": bool(config.github_token and config.github_repo), "url": url_site(),
            "ultima": db.ler_estado("site_ultima")}
