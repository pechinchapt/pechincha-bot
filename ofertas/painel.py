"""Painel web (a "app"): tudo se gere aqui — integrações, fila, métricas, notas…

Corre dentro do mesmo programa do bot, num servidor local:
  http://localhost:8765
No servidor (VPS) define PAINEL_HOST=0.0.0.0 e PAINEL_SENHA no .env para o abrires
de qualquer lado com palavra-passe.
"""
import asyncio
import base64
import json
import logging
import os
import secrets
import threading
import time
import webbrowser
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

from . import canais, cartao, db, marketing, motor, redes, textos
from . import site as site_web
from . import servidor
from . import subscricoes, cliques, crescimento
from . import convites
from .config import DATA_DIR, agora, config, gravar_env

log = logging.getLogger("ofertas.painel")

_BOT = None
_LOOP: asyncio.AbstractEventLoop | None = None

# chaves que o painel pode escrever no .env
_CHAVES = {
    "TELEGRAM_BOT_TOKEN": "segredo", "TELEGRAM_CHAT_ID": "texto",
    "AMAZON_TAG": "texto", "AMAZON_TAG_FACEBOOK": "texto", "AMAZON_TAG_INSTAGRAM": "texto",
    "AMAZON_CREDENTIAL_ID": "segredo", "AMAZON_CREDENTIAL_SECRET": "segredo",
    "ALIEXPRESS_APP_KEY": "segredo", "ALIEXPRESS_APP_SECRET": "segredo", "ALIEXPRESS_TRACKING_ID": "texto",
    "PAINEL_SENHA": "segredo",
}
_REINICIAR = {"TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"}
_AJUSTES = {"minutos_entre_posts": int, "pausado": bool, "redes": list, "horario_ativo": str,
            "urgencia": bool, "botao_comparar": bool, "desconto_minimo": int, "top10_ativo": bool,
            "top10_hora": str, "nao_repetir_dias": int, "palavras_bloqueadas": list,
            "ali_ativa": bool, "amazon_ativa": bool, "estilo_imagem": str, "estilo_texto": str,
            "canais_ativo": bool, "canais_seguir": list, "canais_max_hora": int, "canais_desconto_min": int,
            "fb_por_dia": int, "ig_por_dia": int, "stories_por_dia": int, "fb_nota_min": int, "ig_nota_min": int,
            "vendas_amazon": int}


def ligar_bot(bot, loop):
    global _BOT, _LOOP
    _BOT, _LOOP = bot, loop


def _correr(coro_fn, timeout=180):
    """Corre uma corrotina no ciclo do bot (ou num ciclo próprio se o bot estiver desligado)."""
    if _LOOP and _LOOP.is_running():
        return asyncio.run_coroutine_threadsafe(coro_fn(_BOT), _LOOP).result(timeout)
    return asyncio.run(coro_fn(None))


def _reiniciar_em(segundos=1.5):
    """Sai do programa; o INICIAR-WINDOWS.bat / serviço volta a arrancá-lo com a nova configuração."""
    def sair():
        log.info("A reiniciar para aplicar a nova configuração…")
        os._exit(3)
    threading.Timer(segundos, sair).start()


def _mascara(v: str) -> str:
    return ("••••" + v[-4:]) if len(v) > 8 else ("••••" if v else "")


def _oferta_json(fid, o):
    return {"id": fid, "titulo": o.titulo, "preco": o.preco, "preco_original": o.preco_original,
            "desconto": o.desconto, "plataforma": o.plataforma, "origem": o.origem,
            "url": o.url_afiliado, "visto_em": o.visto_em.isoformat() if o.visto_em else None}


def estado() -> dict:
    a = agora()
    inicio_dia = a.replace(hour=0, minute=0, second=0, microsecond=0)
    semana = db.publicadas_desde(a - timedelta(days=7))
    hoje = [p for p in semana if p["publicada_em"] >= inicio_dia.isoformat(timespec="seconds")]

    def conta(lista):
        c = {"telegram": 0, "facebook": 0, "instagram": 0}
        for p in lista:
            for r, v in json.loads(p["redes"] or "{}").items():
                if v == "ok":
                    c[r] = c.get(r, 0) + 1
        return c

    por_dia = {}
    for i in range(7):
        d = (a - timedelta(days=6 - i)).date().isoformat()
        por_dia[d] = 0
    for p in semana:
        d = p["publicada_em"][:10]
        if d in por_dia:
            por_dia[d] += 1

    fila = db.listar_fila()
    integ = {}
    for k, tipo in _CHAVES.items():
        v = os.getenv(k, "").strip()
        integ[k] = {"definido": bool(v), "valor": (v if tipo == "texto" else _mascara(v))}
    ult = db.ler_estado("ultima_pub")
    return {
        "agora": a.isoformat(timespec="seconds"),
        "bot_ligado": bool(_LOOP and _LOOP.is_running()),
        "dono": bool(config.owner_id),
        "integracoes": integ,
        "facebook": {"ligado": config.tem_facebook, "page_id": config.fb_page_id},
        "instagram": {"ligado": config.tem_instagram, "user_id": config.ig_user_id},
        "meta_app_id": config.meta_app_id,
        "ajustes": {k: getattr(config, k) for k in ("minutos_entre_posts", "pausado", "redes", "horario_ativo",
                                                    "urgencia", "botao_comparar", "desconto_minimo",
                                                    "top10_ativo", "top10_hora", "nao_repetir_dias",
                                                    "palavras_bloqueadas", "estilo_imagem", "estilo_texto",
                                                    "fb_por_dia", "ig_por_dia", "stories_por_dia",
                                                    "fb_nota_min", "ig_nota_min")}
                   | {"ali_ativa": bool(config.fonte_ali.get("ativa")),
                      "amazon_ativa": bool(config.fonte_amazon.get("ativa"))},
        "fila": [_oferta_json(fid, o) | {"sai_as": motor.hora_prevista(i).strftime("%H:%M")}
                 for i, (fid, o) in enumerate(fila, 1)],
        "publicadas": [{"titulo": p["titulo"], "preco": p["preco"], "desconto": p["desconto"],
                        "url": p["url"], "origem": p["origem"], "quando": p["publicada_em"],
                        "redes": json.loads(p["redes"] or "{}")} for p in reversed(semana[-60:])],
        "hoje": conta(hoje), "semana": conta(semana), "por_dia": por_dia,
        "total": db.total_publicadas(),
        "metricas": [{"dia": d, "tg": t, "fb": f, "ig": i} for d, t, f, i in reversed(db.metricas(30))],
        "notas": [{"id": i, "texto": t, "feita": bool(f)} for i, t, f in db.notas(incluir_feitas=True)][-40:],
        "erros": [{"quando": q, "rede": r, "mensagem": m} for q, r, m in db.erros_recentes(8)],
        "ultima_pub": ult,
        "canais": canais.estado() | {
            "max_hora": config.canais_max_hora, "desconto_min": config.canais_desconto_min},
        "prazo_amazon": motor.prazo_amazon(),
        "redes": redes.ultimo(),
        "site": site_web.estado(),
        "servidor": servidor.resumo(),
        "subscricoes": subscricoes.estado(),
        "cliques": cliques.estado(),
        "convites": convites.estado(),
        "healthcheck": bool(config.healthcheck_url),
        "marketing": marketing.estado(),
        "stories_hoje": db.contar_hoje("stories"),
        "top10": [{"titulo": p["titulo"], "desconto": p["desconto"], "preco": p["preco"]} for p in motor.itens_top10()],
    }


def ligar_meta(app_id: str, secret: str, token: str) -> dict:
    v = config.graph_versao
    r = requests.get(f"https://graph.facebook.com/{v}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret,
        "fb_exchange_token": token}, timeout=30).json()
    if "access_token" not in r:
        raise RuntimeError((r.get("error") or {}).get("message") or "a Meta recusou o token")
    contas = requests.get(f"https://graph.facebook.com/{v}/me/accounts", params={
        "fields": "id,name,access_token,instagram_business_account{id,username}",
        "access_token": r["access_token"]}, timeout=30).json().get("data", [])
    if not contas:
        raise RuntimeError("nenhuma Página encontrada — dá acesso à Página Pechincha PT quando gerares o token")
    pag = next((c for c in contas if "pechincha" in c["name"].lower()), contas[0])
    ig = pag.get("instagram_business_account") or {}
    gravar_env({"META_APP_ID": app_id, "FACEBOOK_PAGE_ID": pag["id"],
                "FACEBOOK_PAGE_TOKEN": pag["access_token"], "INSTAGRAM_USER_ID": ig.get("id", "")})
    return {"pagina": pag["name"], "instagram": ig.get("username")}


class _Handler(BaseHTTPRequestHandler):
    server_version = "PechinchaPT"

    def log_message(self, *a):
        pass

    def _auth(self) -> bool:
        if not config.painel_senha:
            return True
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                _, senha = base64.b64decode(h[6:]).decode().split(":", 1)
                if secrets.compare_digest(senha, config.painel_senha):
                    return True
            except Exception:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Pechincha PT"')
        self.end_headers()
        return False

    def _origem_ok(self) -> bool:
        """Bloqueia pedidos de outros sites (só o próprio painel pode mudar coisas)."""
        o = self.headers.get("Origin")
        if not o:
            return True
        host = self.headers.get("Host", "")
        return o.split("://", 1)[-1] == host

    def _json(self, dados, codigo=200):
        corpo = json.dumps(dados, ensure_ascii=False, default=str).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if not self._auth():
            return
        if self.path in ("/", "/index.html"):
            from .painel_html import PAGINA
            corpo = PAGINA.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/favicon.ico" or self.path == "/favicon.svg":
            svg = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" '
                   b'fill="#ffcc00"/><text x="32" y="46" font-size="40" font-family="Arial" font-weight="700" '
                   b'text-anchor="middle" fill="#12141c">P</text></svg>')
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.end_headers()
            self.wfile.write(svg)
        elif self.path == "/api/exportar":
            dados = servidor.exportar()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="pechincha-dados-{agora().strftime("%Y%m%d-%H%M")}.zip"')
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)
        elif self.path.startswith("/api/reel/ver"):
            from . import reels
            vids = sorted(reels.PASTA.glob("reel_*.mp4"))
            if not vids:
                self._json({"ok": False, "mensagem": "ainda não há Reels"})
                return
            dados = vids[-1].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)
        elif self.path == "/api/estado":
            self._json(estado())
        elif self.path.startswith("/api/registo"):
            # últimas linhas do registo (log), só da leitura de canais/publicação — para diagnóstico
            from .config import BASE_DIR
            f = BASE_DIR / "data" / "bot.log"
            linhas = []
            if f.exists():
                with open(f, "rb") as h:
                    h.seek(max(0, f.stat().st_size - 400_000))
                    txt = h.read().decode("utf-8", "replace").splitlines()
                chaves = ("Concorr", "ofertas.canais", "ofertas.motor", "ofertas.publicador", "ofertas.ocr", "ERROR", "WARNING")
                linhas = [l for l in txt if any(k in l for k in chaves) and "apscheduler" not in l][-300:]
            self._json({"linhas": linhas})
        elif self.path.startswith("/api/crescimento"):
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            self._json(crescimento.dados(int((q.get("dias") or ["30"])[0])))
        elif self.path == "/api/diagnostico":
            self._json(_correr(motor.diagnostico))
        elif self.path.startswith("/api/previa/"):
            fid = self.path.rsplit("/", 1)[-1].split(".")[0]
            item = next(((i, o) for i, o in db.listar_fila() if str(i) == fid), None)
            if not item:
                return self._json({"erro": "não está na fila"}, 404)
            img = cartao.gerar(item[1])
            self._json({"imagem": "data:image/jpeg;base64," + base64.b64encode(img).decode(),
                        "telegram": textos.telegram(item[1]), "facebook": textos.facebook(item[1]),
                        "instagram": textos.instagram(item[1])})
        else:
            self._json({"erro": "não encontrado"}, 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        if self.path == "/c":  # cliques do site: público, anónimo, sem palavra-passe
            try:
                n = min(int(self.headers.get("Content-Length") or 0), 1000)
                cliques.registar(json.loads(self.rfile.read(n) or b"{}"), self.headers.get("X-Forwarded-For", self.client_address[0]))
            except Exception:
                pass
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            return
        if not self._auth():
            return
        if not self._origem_ok():
            return self._json({"erro": "origem recusada"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            dados = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self._json({"erro": "pedido inválido"}, 400)
        try:
            self._json(self._acao(self.path, dados))
        except Exception as e:
            log.exception("painel %s", self.path)
            self._json({"erro": str(e)}, 400)

    def _acao(self, caminho: str, d: dict):
        partes = caminho.strip("/").split("/")
        if caminho == "/api/integracoes":
            novos = {k: str(v).strip() for k, v in d.items() if k in _CHAVES and str(v).strip() != ""}
            if not novos:
                raise RuntimeError("nada para guardar")
            gravar_env(novos)
            reinicia = bool(_REINICIAR & novos.keys())
            if reinicia:
                _reiniciar_em()
            return {"ok": True, "reinicia": reinicia}
        if caminho == "/api/integracoes/apagar":
            k = d.get("chave")
            if k not in _CHAVES:
                raise RuntimeError("chave desconhecida")
            gravar_env({k: ""})
            return {"ok": True}
        if caminho == "/api/meta":
            app_id = str(d.get("app_id") or config.meta_app_id).strip()
            r = ligar_meta(app_id, str(d.get("app_secret", "")).strip(), str(d.get("token", "")).strip())
            return {"ok": True, **r}
        if caminho == "/api/meta/desligar":
            gravar_env({"FACEBOOK_PAGE_TOKEN": "", "FACEBOOK_PAGE_ID": "", "INSTAGRAM_USER_ID": ""})
            return {"ok": True}
        if caminho == "/api/ajustes":
            novos = {}
            for k, tipo in _AJUSTES.items():
                if k in d:
                    v = d[k]
                    if k == "canais_seguir":
                        v = [int(x) for x in v]
                    if tipo is list and isinstance(v, str):
                        v = [x.strip() for x in v.split(",") if x.strip()]
                    novos[k] = tipo(v)
            if "minutos_entre_posts" in novos and not 0 <= novos["minutos_entre_posts"] <= 240:
                raise RuntimeError("ritmo entre 0 e 240 minutos")
            config.guardar_ajuste(**novos)
            return {"ok": True, "aviso": "A hora do Top 10 muda no próximo arranque." if "top10_hora" in novos else None}
        if caminho == "/api/links":
            return {"resultados": _correr(lambda bot: motor.adicionar_texto(bot, str(d.get("texto", "")),
                                                                           str(d.get("titulo", "")).strip()))}
        if partes[:2] == ["api", "fila"] and len(partes) == 4:
            item = next(((i, o) for i, o in db.listar_fila() if str(i) == partes[2]), None)
            if not item:
                raise RuntimeError("já não está na fila")
            if partes[3] == "preco":
                o = motor.atualizar_preco(item[0], str(d.get("texto", "")))
                return {"ok": True, "preco": o.preco, "preco_original": o.preco_original}
            if partes[3] == "tirar":
                db.tirar_da_fila(item[0])
                return {"ok": True}
            if partes[3] == "publicar":
                if not _BOT:
                    raise RuntimeError("o bot do Telegram está desligado")
                return {"resultado": _correr(lambda bot: motor.publicar_agora(bot, *item))}
        if caminho == "/api/fila/limpar":
            return {"tirados": db.limpar_fila()}
        if caminho == "/api/top10":
            if not _BOT:
                raise RuntimeError("o bot do Telegram está desligado")
            return {"mensagem": _correr(lambda bot: motor.top10(bot, forcar=True))}
        if caminho == "/api/subs":
            return subscricoes.guardar(d)
        if partes[:2] == ["api", "subs"] and len(partes) == 4:
            if partes[3] == "apagar":
                return subscricoes.apagar(partes[2])
            return subscricoes.mudar_estado(partes[2], partes[3])
        if caminho == "/api/notas":
            return {"id": db.nova_nota(str(d.get("texto", "")).strip()[:500])}
        if partes[:2] == ["api", "notas"] and len(partes) == 4 and partes[3] == "feita":
            db.marcar_feita(int(partes[2]))
            return {"ok": True}
        if caminho == "/api/metricas/atualizar":
            if not _BOT:
                raise RuntimeError("o bot do Telegram está desligado")
            return _correr(motor.recolher_metricas)
        if caminho.startswith("/api/canais/"):
            if not _BOT:
                raise RuntimeError("liga primeiro o bot do Telegram (token)")
            acao = partes[2]
            if acao == "codigo":
                return _correr(lambda bot: canais.enviar_codigo(str(d.get("api_id", "")), str(d.get("api_hash", "")),
                                                                str(d.get("telefone", ""))))
            if acao == "entrar":
                return _correr(lambda bot: canais.entrar(str(d.get("codigo", "")), str(d.get("palavra_passe", ""))))
            if acao == "sair":
                return _correr(lambda bot: canais.sair())
            if acao == "lista":
                return {"canais": _correr(lambda bot: canais.listar_canais())}
        if caminho in ("/api/story", "/api/kit", "/api/boasvindas"):
            if not _BOT:
                raise RuntimeError("o bot do Telegram está desligado")
            if caminho == "/api/story":
                return {"mensagem": _correr(lambda bot: motor.story_automatica(bot, top3=bool(d.get("top3"))))}
            if caminho == "/api/kit":
                _correr(motor.kit_story)
                return {"mensagem": "Enviado para o teu Telegram 📲"}
            return {"mensagem": _correr(motor.boas_vindas)}
        if caminho == "/api/concorrencia/medir":
            from . import canais
            return {"ok": True, "canais": _correr(lambda bot: canais.medir_concorrencia())}
        if caminho == "/api/convites/marcar-teste":
            n = convites.marcar_teste(str(d.get("dia", "")), str(d.get("link", "publico")))
            return {"ok": True, "marcadas": n, "teste_ativos": convites.teste_ativos()}
        if caminho in ("/api/convites/criar", "/api/convites/recomendados"):
            if not _BOT:
                raise RuntimeError("o bot do Telegram está desligado")
            if caminho.endswith("recomendados"):
                n = _correr(convites.criar_recomendados)
                return {"mensagem": f"{n} links criados" if n else "Os links recomendados já existem"}
            return _correr(lambda bot: convites.criar(bot, str(d.get("nome", ""))))
        if caminho == "/api/atualizar-programa":
            r = servidor.atualizar_programa()
            _reiniciar_em(2)
            return r
        if caminho == "/api/codigo/github":
            return servidor.enviar_codigo()
        if caminho == "/api/importar":
            r = servidor.importar(str(d.get("zip", "")))
            _reiniciar_em(2)
            return r
        if caminho == "/api/site/ligar":
            return site_web.ligar(str(d.get("token", "")).strip())
        if caminho == "/api/site/publicar":
            return site_web.publicar(forcar=bool(d.get("forcar")))
        if caminho == "/api/healthcheck":
            url = str(d.get("url", "")).strip()
            if url and not url.startswith("https://"):
                raise RuntimeError("o endereço tem de começar por https://")
            gravar_env({"HEALTHCHECK_URL": url})
            if url:
                import requests
                try:
                    r = requests.get(url, timeout=15)
                    return {"ok": r.ok, "mensagem": "Alerta ligado ✅ — 1.º sinal enviado" if r.ok else f"O endereço respondeu {r.status_code}"}
                except requests.RequestException as e:
                    return {"ok": False, "mensagem": f"Não consegui contactar: {e}"}
            return {"ok": True}
        if caminho == "/api/healthcheck/testar":
            if not config.healthcheck_url:
                return {"ok": False, "mensagem": "Alerta por ligar"}
            import requests
            r = requests.get(config.healthcheck_url, timeout=15)
            return {"ok": r.ok, "estado": r.status_code}
        if caminho == "/api/reel/amostra":
            from . import reels
            itens = reels.escolher()
            if len(itens) < 2:
                return {"ok": False, "mensagem": "poucas promoções hoje"}
            c, resumo = reels.gerar(itens)
            return {"ok": True, "ficheiro": c.name, "voz": bool(reels._carregar_voz()), "resumo": resumo}
        if caminho == "/api/reel/comentar":
            from . import reels
            return reels.testar_comentario()
        if caminho == "/api/reel/publicar":
            from . import reels
            return {"ok": True, "mensagem": reels.publicar_auto(forcar=True)}
        if caminho == "/api/redes/atualizar":
            return _correr(redes.recolher)
        if partes[:2] == ["api", "mk"]:
            a = partes[2] if len(partes) > 2 else ""
            if a == "marcar":
                marketing.marcar(int(d["tarefa"]), int(d["dia"]), bool(d.get("feita")))
            elif a == "tarefa":
                if not str(d.get("titulo", "")).strip():
                    raise RuntimeError("escreve a tarefa")
                marketing.nova_tarefa(int(d.get("dia", -1)), str(d.get("rede", "todas")), str(d["titulo"]).strip(),
                                      str(d.get("nota", "")).strip())
            elif a == "apagar":
                marketing.apagar_tarefa(int(d["id"]))
            elif a == "meta":
                marketing.definir_meta(str(d["chave"]), float(d["alvo"]))
            elif a == "ideia":
                if str(d.get("texto", "")).strip():
                    marketing.nova_ideia(str(d["texto"]).strip())
            elif a == "missao":
                marketing.missao_marcar(int(d["i"]), bool(d.get("feito")))
            elif a == "vendas30":
                marketing.missao_vendas(int(d.get("n", 0)))
            elif a == "apagar_ideia":
                marketing.apagar_ideia(int(d["id"]))
            else:
                raise RuntimeError("ação desconhecida")
            return {"ok": True}
        if caminho == "/api/reiniciar":
            _reiniciar_em()
            return {"ok": True}
        raise RuntimeError("ação desconhecida")


_SERVIDOR: ThreadingHTTPServer | None = None


def endereco() -> str:
    host = "localhost" if config.painel_host in ("127.0.0.1", "0.0.0.0") else config.painel_host
    return f"http://{host}:{config.painel_porta}"


def iniciar():
    global _SERVIDOR
    if config.painel_host != "127.0.0.1" and not config.painel_senha:
        log.warning("PAINEL_HOST aberto sem PAINEL_SENHA — a usar só 127.0.0.1 por segurança")
        config.painel_host = "127.0.0.1"
    for tentativa in range(10):   # depois de um reinício a porta pode demorar a libertar
        try:
            _SERVIDOR = ThreadingHTTPServer((config.painel_host, config.painel_porta), _Handler)
            break
        except OSError:
            time.sleep(1)
    else:
        log.error("Não consegui abrir o painel na porta %s (já há outro bot aberto?)", config.painel_porta)
        return
    threading.Thread(target=_SERVIDOR.serve_forever, daemon=True, name="painel").start()
    log.info("Painel em %s", endereco())


def abrir_no_navegador():
    """Abre o painel no navegador ao abrir o programa (não nos reinícios automáticos)."""
    if os.getenv("PECHINCHA_ABRIR") == "1" and config.painel_host == "127.0.0.1":
        try:
            webbrowser.open(endereco())
        except Exception:
            pass
