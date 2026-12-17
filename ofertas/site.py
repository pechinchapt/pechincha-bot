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


_CSS = """*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:130px}body{margin:0;font:15px/1.5 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f7f7f5;color:#14171f;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}button{font:inherit;cursor:pointer}.cont{max-width:1240px;margin:0 auto;padding:0 18px}
.topo{position:sticky;top:0;z-index:20;background:#fff;box-shadow:0 1px 0 #e7e9ee,0 4px 14px #0000000a}
.l1{display:flex;align-items:center;gap:16px;height:64px}.lgm{font-style:normal;background:#ffcc00;color:#14171f;border-radius:8px;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:16px}.logo{display:flex;align-items:center;gap:8px;font-weight:800;font-size:20px;white-space:nowrap}.logo i{font-style:normal;background:#ffcc00;border-radius:9px;width:32px;height:32px;display:flex;align-items:center;justify-content:center;font-size:19px}
.pq{flex:1;max-width:560px;position:relative}.pq input{width:100%;font:inherit;padding:10px 14px 10px 38px;border:1px solid #e3e5ea;border-radius:10px;background:#f3f4f6;outline:none}.pq input:focus{background:#fff;border-color:#12161f}
.pq svg{position:absolute;left:12px;top:50%;transform:translateY(-50%);width:17px;height:17px;stroke:#8a90a0}
.bts{margin-left:auto;display:flex;gap:8px}.bt{display:flex;align-items:center;gap:6px;border-radius:9px;padding:8px 12px;font-weight:700;font-size:14px;white-space:nowrap}.bt svg{width:17px;height:17px;fill:currentColor}
.bt.tg{background:#ffcc00;color:#12161f}.bt.fb{background:#1877f2;color:#fff}
.l2{display:flex;gap:6px;overflow-x:auto;padding:0 0 10px;scrollbar-width:none}.l2::-webkit-scrollbar{display:none}
.chip{flex:none;border:0;background:none;border-radius:9px;padding:7px 11px;font-size:14px;white-space:nowrap;color:#3a404d}.chip:hover{background:#f1f2f5}
.chip.on{background:#12161f;color:#ffcc00}.chip.k1{background:#ffcc00;color:#12161f;font-weight:700}.chip.k2{background:#e22323;color:#fff;font-weight:700}
.hero{margin:20px 0 6px;border-radius:20px;background:#12161f;color:#fff;padding:34px 36px;position:relative;overflow:hidden}

.hero h1{margin:0;font-size:40px;line-height:1.1;letter-spacing:-1.2px;font-weight:800;max-width:640px}.hero h1 span{color:#ffcc00}
.hero p{margin:14px 0 18px;color:#c9cdd8;max-width:520px;font-size:16px}.stats{display:flex;gap:10px;flex-wrap:wrap}.stats b{display:inline-flex;align-items:center;gap:7px;color:#c9cdd8;font-size:13px;font-weight:500;margin-right:14px}.stats b:before{content:'';width:6px;height:6px;border-radius:50%;background:#22c55e}
.lay{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:24px;align-items:start;margin-top:8px}
.sec{margin-top:26px}.sh{display:flex;align-items:center;gap:10px;margin-bottom:12px}.sh h2{margin:0;font-size:20px;font-weight:700;letter-spacing:-.4px}.sh .ic{display:none!important}.sh .ic{width:34px;height:34px;border-radius:10px;background:#fff3c2;display:flex;align-items:center;justify-content:center;font-size:17px}
.sh .vt{margin-left:auto;color:#b07800;font-weight:700;font-size:14px;background:none;border:0}.seta{width:32px;height:32px;border-radius:9px;border:1px solid #e3e5ea;background:#fff;font-size:16px;line-height:1}
.fila{display:grid;grid-auto-flow:column;grid-auto-columns:calc((100% - 36px)/4);gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;padding:2px 2px 6px}.fila::-webkit-scrollbar{display:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}
.c{background:#fff;border:1px solid #eceef2;border-radius:14px;overflow:hidden;display:flex;flex-direction:column;scroll-snap-align:start;position:relative;transition:box-shadow .15s,transform .15s}
.c:hover{box-shadow:0 8px 22px #0000001a;transform:translateY(-2px)}.c img{width:100%;aspect-ratio:1;object-fit:contain;background:#fff;padding:10px}
.c .bd{position:absolute;left:8px;top:8px;background:#e22323;color:#fff;font-weight:800;font-size:13px;border-radius:7px;padding:2px 8px}.c .bd.mh{left:auto;right:8px;background:#12161f;color:#ffcc00}
.c .b{padding:4px 12px 12px;display:flex;flex-direction:column;gap:3px;flex:1}.lj{font-size:12px;color:#8a90a0}.c h3{margin:0;font-size:14px;font-weight:500;line-height:1.35;height:38px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.c h3 em{font-style:normal;font-weight:700}
.pr{margin-top:auto;padding-top:6px;display:flex;align-items:baseline;gap:6px}.pr b{font-size:19px;letter-spacing:-.3px}.pr s{font-size:12px;color:#9aa0ac}.vs{font-size:11px;color:#a5aab5}
.lado{position:sticky;top:130px;display:flex;flex-direction:column;gap:14px;margin-top:26px}.cx{background:#fff;border:1px solid #eceef2;border-radius:16px;padding:16px}
.cont-h{text-align:center;padding:18px}.cont-h b{display:block;font-size:40px;line-height:1;color:#12161f}.cont-h span{font-size:12px;font-weight:700;letter-spacing:1px;color:#8a90a0;text-transform:uppercase}
.cx h3{margin:0 0 10px;font-size:16px}.tt{display:flex;align-items:center;gap:10px;padding:7px 0;border-top:1px solid #f1f2f5}.tt:first-of-type{border-top:0}
.tt .n{flex:none;width:24px;height:24px;border-radius:50%;background:#eef0f3;font-size:12px;font-weight:800;display:flex;align-items:center;justify-content:center}.tt.r1 .n{background:#ffcc00}.tt.r2 .n{background:#d6dae2}.tt.r3 .n{background:#e8b07a}
.tt img{flex:none;width:44px;height:44px;object-fit:contain;border-radius:8px;border:1px solid #f1f2f5;background:#fff}.tt .x{flex:1;min-width:0}.tt .x div{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tt .x small{font-weight:800;font-size:14px}.tt .x small i{font-style:normal;color:#e22323;font-size:12px;margin-left:5px}.tt:hover .x div{text-decoration:underline}
.sub{background:#12161f;color:#fff;border:0}.sub h3{font-size:18px}.sub ul{list-style:none;padding:0;margin:0 0 14px;font-size:14px;color:#d5d8e0}.sub li{margin:5px 0}.sub li:before{content:"✓";color:#ffcc00;font-weight:800;margin-right:8px}
.sub .bt{justify-content:center;padding:11px}.sub .ou{text-align:center;font-size:13px;color:#9aa0ac;margin-top:10px}.sub .ou a{color:#fff;text-decoration:underline}
.so-m{display:none}.vazio{color:#8a90a0;padding:24px 4px}
footer{margin-top:56px;background:#14171f;color:#9aa0ac;font-size:13px;padding:44px 0 26px}footer a{color:#d5d8e0}footer a:hover{color:#fff}
.fcol{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:32px}.fcol h4{color:#fff;font-size:14px;margin:0 0 12px}.fcol p{margin:0 0 8px;line-height:1.6}.fcol ul{list-style:none;margin:0;padding:0}.fcol li{margin:0 0 8px}
.flog{display:flex;align-items:center;gap:8px;color:#fff;font-weight:800;font-size:18px;margin-bottom:10px}.fbx{border-top:1px solid #262a35;margin-top:30px;padding-top:18px;font-size:12px;line-height:1.6;color:#7c8291}
.conf{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:16px}.conf div{background:#fff;border:1px solid #e6e7ea;border-radius:12px;padding:14px 16px;display:flex;gap:12px;align-items:flex-start;font-size:13px;color:#5b6170}
.conf svg{flex:none;width:22px;height:22px;stroke:#14171f;fill:none;stroke-width:1.8}.conf b{display:block;color:#14171f;font-size:14px;margin-bottom:2px}
@media(max-width:900px){.fcol{grid-template-columns:1fr}.conf{grid-template-columns:1fr 1fr}.hero h1{font-size:30px}}
.hero .cta-tg{display:inline-flex;align-items:center;gap:10px;margin-top:22px;background:#ffcc00;color:#12161f;font-weight:700;font-size:16px;padding:13px 22px;border-radius:10px;}.hero .cta-tg:hover{background:#ffd633}
.hero .cta-tg svg{width:22px;height:22px;fill:currentColor}
.faixa-tg{margin-top:26px;border-radius:18px;background:#fff;border:1px solid #e6e7ea;color:#14171f;color:#fff;padding:22px 24px;display:flex;align-items:center;gap:18px;flex-wrap:wrap}
.faixa-tg b{font-size:18px;display:block}.faixa-tg span{color:#5b6170;font-size:14px}.faixa-tg a{margin-left:auto;background:#229ed9;color:#fff;font-weight:700;padding:11px 18px;border-radius:10px;white-space:nowrap}
.barra-tg{position:fixed;left:0;right:0;bottom:0;z-index:40;background:#12161f;color:#fff;display:flex;align-items:center;gap:12px;padding:10px 16px;box-shadow:0 -6px 20px #0004;transform:translateY(110%);transition:transform .3s}
.barra-tg.on{transform:none}.barra-tg p{margin:0;font-size:14px;flex:1}.barra-tg p b{color:#ffcc00}
.barra-tg a{background:#ffcc00;color:#12161f;font-weight:800;padding:10px 16px;border-radius:10px;white-space:nowrap}.barra-tg button{background:none;border:0;color:#8a90a0;font-size:22px;padding:0 4px}
.pop-tg{position:fixed;inset:0;z-index:50;background:#0009;display:none;align-items:center;justify-content:center;padding:18px}.pop-tg.on{display:flex}
.pop-tg .cx2{background:#fff;border-radius:22px;max-width:400px;width:100%;padding:26px;text-align:center;position:relative}
.pop-tg h3{margin:6px 0 8px;font-size:24px}.pop-tg p{color:#555;margin:0 0 14px}.pop-tg ul{list-style:none;padding:0;margin:0 0 18px;text-align:left;display:inline-block}.pop-tg li{margin:6px 0}.pop-tg li:before{content:"✓";color:#16a34a;font-weight:800;margin-right:8px}
.pop-tg a.ent{display:block;background:#229ed9;color:#fff;font-weight:800;padding:15px;border-radius:14px;font-size:18px}.pop-tg .fechar{position:absolute;right:12px;top:8px;background:none;border:0;font-size:26px;color:#999}
.pop-tg small{display:block;margin-top:10px;color:#999}
footer{padding-bottom:90px}
@media(max-width:1100px){.fila{grid-auto-columns:calc((100% - 24px)/3)}}
@media(max-width:980px){.lay{grid-template-columns:1fr}.lado{display:none}.so-m{display:block}.hero h1{font-size:36px}}
@media(max-width:620px){.l1{gap:10px;height:56px}.logo b{display:none}.bt span{display:none}.bt{padding:8px 9px}.fila{grid-auto-columns:44%}.grid{grid-template-columns:repeat(2,1fr);gap:10px}
.hero{padding:24px 20px;border-radius:16px}.hero h1{font-size:30px}.hero p{font-size:14px}.sh h2{font-size:18px}.seta{display:none}.pr b{font-size:17px}html{scroll-padding-top:115px}}"""

_JS = """const q=document.getElementById('q'),chips=[...document.querySelectorAll('.chip[data-cat]')],res=document.getElementById('res'),
normal=document.getElementById('normal'),todos=[...document.querySelectorAll('#todos .c')];let cat='';
const sem=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
function filtrar(){const t=sem(q.value.trim());if(!t&&!cat){res.hidden=true;normal.hidden=false;return}
normal.hidden=true;res.hidden=false;let n=0;const g=document.getElementById('resgrid');g.innerHTML='';
todos.forEach(c=>{if((!cat||c.dataset.cat===cat)&&(!t||sem(c.dataset.t).includes(t))){g.appendChild(c.cloneNode(true));n++}});
document.getElementById('restit').textContent=(cat||'Resultados')+(t?' · "'+q.value.trim()+'"':'')+' ('+n+')';
document.getElementById('resvazio').hidden=n>0;window.scrollTo({top:0,behavior:'smooth'})}
q.addEventListener('input',filtrar);
function escolher(c){cat=c;chips.forEach(x=>x.classList.toggle('on',x.dataset.cat===c&&c!==''));filtrar()}
chips.forEach(b=>b.onclick=()=>escolher(b.dataset.cat));
document.querySelectorAll('[data-ir]').forEach(b=>b.onclick=()=>{q.value='';escolher('');setTimeout(()=>document.getElementById(b.dataset.ir).scrollIntoView(),50)});
document.querySelectorAll('.vt[data-cat]').forEach(b=>b.onclick=()=>escolher(b.dataset.cat));
const barra=document.getElementById('barra-tg');
window.addEventListener('scroll',()=>{barra.classList.toggle('on',scrollY>600)},{passive:true});
document.querySelectorAll('[data-fechar]').forEach(b=>b.onclick=()=>barra.classList.remove('on'));
document.querySelectorAll('.seta').forEach(b=>b.onclick=()=>{const f=document.getElementById(b.dataset.f);f.scrollBy({left:(b.dataset.d==='1'?1:-1)*f.clientWidth*.9,behavior:'smooth'})});"""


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


def _cartao(p, ident: str = "") -> str:
    quando = p["publicada_em"]
    cat, _ = categoria(p["titulo"])
    loja = LOJA.get(p["uid"].split(":")[0], "Loja")
    bd = f'<span class="bd">-{p["desconto"]}%</span>' if p["desconto"] else ""
    antes = _antes(p)
    pr = (f'<div class="pr"><b>{_preco(p["preco"])}</b>' + (f"<s>{antes}</s>" if antes else "") + "</div>") if p["preco"] else '<div class="pr"><b>Ver preço</b></div>'
    return (f'<a class="c" data-u="{escape(p["uid"])}" data-cat="{escape(cat)}" data-t="{escape(p["titulo"].lower())}" href="{escape(p["url"])}" '
            f'rel="sponsored nofollow noopener" target="_blank">{bd}<img loading="lazy" src="{_img_nome(p["uid"])}" alt="">'
            f'<div class="b"><span class="lj">{loja}</span><h3>{_titulo_html(p["titulo"])}</h3>{pr}'
            f'<span class="vs">Visto às {quando[11:16]} de {quando[8:10]}/{quando[5:7]}</span></div></a>')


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
    u = _url_cliques()
    if not u:
        return ""
    return ("<script>(function(){var U=" + json.dumps(u) + ",a=0;try{if(/fbclid|utm_/.test(location.search))sessionStorage.setItem('an','1');"
            "a=sessionStorage.getItem('an')?1:0}catch(e){a=/fbclid|utm_/.test(location.search)?1:0}"
            "document.addEventListener('click',function(e){var l=e.target.closest&&e.target.closest('a');if(!l)return;"
            "var u=l.getAttribute('data-u'),t='';if(!u&&/t\\.me\\//.test(l.href))u='telegram';if(!u)return;"
            "var h=l.querySelector('h3,.x div');t=h?h.textContent:'';var d=JSON.stringify({u:u,t:t.slice(0,90),a:a});"
            "try{navigator.sendBeacon?navigator.sendBeacon(U,new Blob([d],{type:'text/plain'})):fetch(U,{method:'POST',body:d,keepalive:true,mode:'no-cors'})}catch(x){}},true)})()</script>")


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
    bts = f'<a class="bt tg" href="{canal}">{ico_tg}<span>Telegram</span></a>'
    if fb:
        bts += f'<a class="bt fb" href="{fb}" target="_blank" rel="noopener">{ico_fb}<span>Facebook</span></a>'
    sub = (f'<div class="cx sub"><h3>Recebe as pechinchas no telemóvel</h3><ul><li>100% grátis</li><li>Promoções escolhidas a dedo</li>'
           f'<li>Alerta no momento em que o preço cai</li></ul><a class="bt tg" href="{canal}">{ico_tg}Entrar no canal do Telegram</a>'
           + (f'<div class="ou">ou segue no <a href="{fb}" target="_blank" rel="noopener">Facebook</a></div>' if fb else "") + "</div>")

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
<div class="topo"><div class="cont"><div class="l1"><a class="logo" href="./"><i>P</i><b>Pechincha PT</b></a>
<label class="pq">{pesquisa_svg}<input id="q" type="search" placeholder="Pesquisar promoções…" autocomplete="off"></label><div class="bts">{bts}</div></div>
<div class="l2">{chips}</div></div></div>
<div class="cont">
<div class="hero"><h1>As melhores promoções do dia, <span>num só sítio.</span></h1>
<p>Selecionamos todos os dias as maiores descidas de preço da Amazon.es com entrega em Portugal. Cada promoção mostra o preço e a hora a que foi vista.</p>
<div class="stats"><b>{n_hoje} promoções hoje</b><b>Atualizado a {agora_dt.strftime("%H:%M")}</b></div>
<a class="cta-tg" href="{canal}">{ico_tg}Receber as promoções no Telegram</a></div>
<div class="lay"><main>
<section id="res" hidden class="sec"><div class="sh"><h2 id="restit">Resultados</h2></div><div class="grid" id="resgrid"></div>
<p class="vazio" id="resvazio" hidden>Nada encontrado agora. Entra no canal do Telegram — chegam promoções novas a toda a hora.</p></section>
<div class="conf">
<div><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg><span><b>Preço com hora</b>Sabes sempre quando o preço foi visto.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/></svg><span><b>Lojas de confiança</b>Compras feitas na própria Amazon.es.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M20 12v9H4v-9M2 7h20v5H2zM12 21V7M12 7S10 3 7.5 3 5 6 7 7m5 0s2-4 4.5-4S19 6 17 7"/></svg><span><b>Sempre grátis</b>Não pagas nada a mais por usar o site.</span></div>
<div><svg viewBox="0 0 24 24"><path d="M4 4h16v12H8l-4 4z"/></svg><span><b>Sem registo</b>Nem email, nem conta, nem spam.</span></div>
</div>
<div id="normal">
{_secao("novas", "🔥", "Acabadas de chegar", pubs[:12])}
<div class="so-m sec">{top_cx}</div>
<div class="faixa-tg"><div><b>As melhores promoções esgotam em poucas horas</b><span>No Telegram recebes cada promoção no momento em que sai. Grátis, sem registo.</span></div><a href="{canal}">Entrar no canal →</a></div>
{_secao("descontos", "📉", "Maiores descontos", melhores)}
<div class="so-m sec">{sub}</div>
{blocos or '<p class="vazio">As promoções aparecem aqui ao longo do dia.</p>'}
</div></main>
<aside class="lado"><div class="cx cont-h"><b>{n_hoje}</b><span>promoções novas hoje</span></div>{top_cx}{sub}</aside></div>
<div id="todos" hidden>{"".join(_cartao(p) for p in pubs)}</div></div>
<footer><div class="cont"><div class="fcol">
<div><div class="flog"><i class="lgm">P</i>Pechincha PT</div><p>Projeto português que reúne todos os dias as melhores promoções online, para poupares tempo e dinheiro.</p><p>Encontraste um erro num preço? Fala connosco no <a href="{fb or canal}" target="_blank" rel="noopener">Facebook</a>.</p></div>
<div><h4>Segue-nos</h4><ul><li><a href="{canal}">Canal do Telegram</a></li>{f'<li><a href="{fb}" target="_blank" rel="noopener">Página do Facebook</a></li>' if fb else ''}<li><a href="{ig}" target="_blank" rel="noopener">Instagram</a></li></ul></div>
<div><h4>Como funciona</h4><p>Quando compras através dos nossos links, a loja pode pagar-nos uma pequena comissão. O preço para ti é exatamente o mesmo, e é isso que mantém o projeto gratuito.</p></div>
</div><div class="fbx">{AVISO} Preços e disponibilidade podem mudar a qualquer momento: confirma sempre na loja antes de comprar. Última atualização: {agora_txt}.<br>© {agora_dt.year} Pechincha PT</div></div></footer>
<div class="barra-tg" id="barra-tg"><p><b>Não percas a próxima promoção.</b> Recebe-as no Telegram, grátis.</p><a href="{canal}">Entrar no canal</a><button data-fechar="barra" aria-label="Fechar">×</button></div>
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
