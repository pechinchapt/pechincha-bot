"""Configuração: segredos no .env, preferências no config.yaml e ajustes feitos
pelo Telegram (ritmo, pausa…) em data/ajustes.json — estes ganham ao config.yaml."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
AJUSTES = DATA_DIR / "ajustes.json"

load_dotenv(BASE_DIR / ".env")
TZ = ZoneInfo("Europe/Lisbon")


def agora() -> datetime:
    """Hora de Portugal, mesmo que o servidor esteja noutro fuso."""
    return datetime.now(TZ)


def _ler_yaml() -> dict:
    caminho = BASE_DIR / "config.yaml"
    if not caminho.exists():
        return {}
    with open(caminho, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _env(nome: str) -> str:
    return os.getenv(nome, "").strip()


class Config:
    def __init__(self):
        self.recarregar()

    def recarregar(self):
        load_dotenv(BASE_DIR / ".env", override=True)
        y = _ler_yaml()
        geral = y.get("geral") or {}
        filtros = y.get("filtros") or {}
        texto = y.get("texto") or {}
        top = y.get("top10") or {}
        fontes = y.get("fontes") or {}

        # ── .env (segredos) ──
        self.bot_token = _env("TELEGRAM_BOT_TOKEN")
        self.chat_id = _env("TELEGRAM_CHAT_ID") or "@pechinchapt"
        self.owner_id = int(_env("TELEGRAM_OWNER_ID") or 0)
        self.amazon_tag = _env("AMAZON_TAG") or "pechinchapt-21"
        # tags diferentes por rede = saber no relatório da Amazon que rede vende mais
        self.amazon_tag_fb = _env("AMAZON_TAG_FACEBOOK") or self.amazon_tag
        self.amazon_tag_ig = _env("AMAZON_TAG_INSTAGRAM") or self.amazon_tag
        self.amazon_credential_id = _env("AMAZON_CREDENTIAL_ID")
        self.amazon_credential_secret = _env("AMAZON_CREDENTIAL_SECRET")
        self.ali_app_key = _env("ALIEXPRESS_APP_KEY")
        self.ali_app_secret = _env("ALIEXPRESS_APP_SECRET")
        self.ali_tracking_id = _env("ALIEXPRESS_TRACKING_ID")
        self.fb_page_id = _env("FACEBOOK_PAGE_ID")
        self.fb_page_token = _env("FACEBOOK_PAGE_TOKEN")
        self.ig_user_id = _env("INSTAGRAM_USER_ID")
        self.meta_app_id = _env("META_APP_ID")
        self.meta_app_secret = _env("META_APP_SECRET")
        self.graph_versao = _env("META_GRAPH_VERSION") or "v25.0"
        self.healthcheck_url = _env("HEALTHCHECK_URL")
        self.github_token = _env("GITHUB_TOKEN")
        self.github_repo = _env("GITHUB_REPO")
        self.tg_api_id = _env("TELEGRAM_API_ID")
        self.tg_api_hash = _env("TELEGRAM_API_HASH")
        self.painel_porta = int(_env("PAINEL_PORTA") or 8765)
        self.painel_host = _env("PAINEL_HOST") or "127.0.0.1"
        self.painel_senha = _env("PAINEL_SENHA")

        # ── config.yaml ──
        self.redes = [r for r in (geral.get("redes") or ["telegram", "facebook", "instagram"])]
        self.minutos_entre_posts = int(geral.get("minutos_entre_posts", 4))
        self.intervalo_busca_minutos = int(geral.get("intervalo_busca_minutos", 60))
        self.max_posts_por_busca = int(geral.get("max_posts_por_busca", 3))
        self.nao_repetir_dias = int(geral.get("nao_repetir_dias", 7))
        self.horario_ativo = str(geral.get("horario_ativo") or "").strip()
        self.max_idade_preco_horas = float(geral.get("max_idade_preco_horas", 6))
        self.max_idade_reencaminhada_min = int(geral.get("max_idade_reencaminhada_min", 60))

        self.desconto_minimo = int(filtros.get("desconto_minimo", 0))
        self.preco_minimo = float(filtros.get("preco_minimo", 0))
        self.preco_maximo = float(filtros.get("preco_maximo", 0))
        self.palavras_bloqueadas = [str(p).lower() for p in (filtros.get("palavras_bloqueadas") or [])]

        self.nome_canal = str(texto.get("nome_canal") or "Pechincha PT")
        self.link_canal = str(texto.get("link_canal") or "t.me/pechinchapt")
        self.urgencia = bool(texto.get("urgencia", True))
        self.botao_comparar = bool(texto.get("botao_comparar", False))
        self.estilo_imagem = str(texto.get("estilo_imagem") or "pechincha")
        self.estilo_texto = str(texto.get("estilo_texto") or "dibbs")

        self.top10_ativo = bool(top.get("ativo", True))
        self.top10_hora = str(top.get("hora") or "21:30")
        self.top10_fixar = bool(top.get("fixar", True))

        self.fonte_amazon = fontes.get("amazon") or {"ativa": False}
        self.fonte_ali = fontes.get("aliexpress") or {"ativa": False}

        self.amazon_inicio = str((y.get("amazon") or {}).get("inicio") or "2026-12-15")
        self.vendas_amazon = 0
        lim = y.get("limites") or {}
        self.fb_por_dia = int(lim.get("facebook_por_dia", 15))
        self.ig_por_dia = int(lim.get("instagram_por_dia", 6))
        self.stories_por_dia = int(lim.get("stories_por_dia", 4))
        self.fb_nota_min = int(lim.get("facebook_nota_minima", 30))
        self.ig_nota_min = int(lim.get("instagram_nota_minima", 40))
        self.stories_horas = [str(h) for h in (lim.get("stories_horas") or ["11:30", "13:30", "18:30", "21:00"])]
        self.kit_story_hora = str(lim.get("kit_story_hora") or "19:00")

        canais = y.get("canais") or {}
        self.canais_ativo = bool(canais.get("ativo", True))
        self.canais_seguir = [int(c) for c in (canais.get("seguir") or [])]
        self.canais_max_hora = int(canais.get("max_por_hora", 6))
        self.canais_desconto_min = int(canais.get("desconto_minimo", 20))

        # ── ajustes feitos pelo Telegram (/ritmo, /pausa …) ──
        self.pausado = False
        try:
            aj = json.loads(AJUSTES.read_text(encoding="utf-8"))
            self.minutos_entre_posts = int(aj.get("minutos_entre_posts", self.minutos_entre_posts))
            self.pausado = bool(aj.get("pausado", False))
            self.redes = aj.get("redes", self.redes)
            self.horario_ativo = str(aj.get("horario_ativo", self.horario_ativo))
            self.urgencia = bool(aj.get("urgencia", self.urgencia))
            self.botao_comparar = bool(aj.get("botao_comparar", self.botao_comparar))
            self.estilo_imagem = str(aj.get("estilo_imagem", self.estilo_imagem))
            self.estilo_texto = str(aj.get("estilo_texto", self.estilo_texto))
            self.desconto_minimo = int(aj.get("desconto_minimo", self.desconto_minimo))
            self.top10_ativo = bool(aj.get("top10_ativo", self.top10_ativo))
            self.top10_hora = str(aj.get("top10_hora", self.top10_hora))
            self.nao_repetir_dias = int(aj.get("nao_repetir_dias", self.nao_repetir_dias))
            self.palavras_bloqueadas = [str(p).lower() for p in aj.get("palavras_bloqueadas", self.palavras_bloqueadas)]
            self.canais_ativo = bool(aj.get("canais_ativo", self.canais_ativo))
            self.canais_seguir = [int(c) for c in aj.get("canais_seguir", self.canais_seguir)]
            self.canais_max_hora = int(aj.get("canais_max_hora", self.canais_max_hora))
            self.canais_desconto_min = int(aj.get("canais_desconto_min", self.canais_desconto_min))
            for k in ("fb_por_dia", "ig_por_dia", "stories_por_dia", "fb_nota_min", "ig_nota_min", "vendas_amazon"):
                if k in aj:
                    setattr(self, k, int(aj[k]))
            if "ali_ativa" in aj:
                self.fonte_ali = {**self.fonte_ali, "ativa": bool(aj["ali_ativa"])}
            if "amazon_ativa" in aj:
                self.fonte_amazon = {**self.fonte_amazon, "ativa": bool(aj["amazon_ativa"])}
        except (FileNotFoundError, ValueError):
            pass

    def guardar_ajuste(self, **valores):
        try:
            aj = json.loads(AJUSTES.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            aj = {}
        aj.update(valores)
        AJUSTES.write_text(json.dumps(aj, ensure_ascii=False, indent=1), encoding="utf-8")
        self.recarregar()

    @property
    def tem_facebook(self) -> bool:
        return bool(self.fb_page_id and self.fb_page_token)

    @property
    def tem_instagram(self) -> bool:
        return bool(self.tem_facebook and self.ig_user_id)


def gravar_env(valores: dict) -> None:
    """Escreve/atualiza chaves no .env (sem mexer nas outras) e recarrega a config."""
    import re
    env = BASE_DIR / ".env"
    texto = env.read_text(encoding="utf-8") if env.exists() else ""
    for k, v in valores.items():
        v = str(v).strip().replace("\n", "")
        if re.search(rf"^{k}=.*$", texto, re.M):
            texto = re.sub(rf"^{k}=.*$", lambda _m: f"{k}={v}", texto, flags=re.M)
        else:
            texto = texto.rstrip("\n") + f"\n{k}={v}\n"
        os.environ[k] = v
    env.write_text(texto, encoding="utf-8")
    config.recarregar()


config = Config()


def dentro_do_horario(momento: datetime | None = None) -> bool:
    """True se a hora (de Portugal) está dentro de geral.horario_ativo; aceita janela a virar a noite."""
    if not config.horario_ativo:
        return True
    try:
        inicio, fim = config.horario_ativo.split("-")
        h1, m1 = (int(x) for x in inicio.strip().split(":"))
        h2, m2 = (int(x) for x in fim.strip().split(":"))
    except ValueError:
        return True
    momento = momento or agora()
    t, a, b = momento.hour * 60 + momento.minute, h1 * 60 + m1, h2 * 60 + m2
    return a <= t < b if a <= b else (t >= a or t < b)


def verificar() -> list[str]:
    """O que ainda falta configurar (aparece no arranque e no /diagnostico)."""
    falta = []
    if not config.bot_token:
        falta.append("TELEGRAM_BOT_TOKEN — o token do @BotFather")
    if not config.owner_id:
        falta.append("TELEGRAM_OWNER_ID — manda /id ao bot e copia o teu número")
    if "facebook" in config.redes and not config.tem_facebook:
        falta.append("FACEBOOK_PAGE_ID / FACEBOOK_PAGE_TOKEN — corre: python -m ofertas meta-token")
    if "instagram" in config.redes and not config.ig_user_id:
        falta.append("INSTAGRAM_USER_ID — corre: python -m ofertas meta-token")
    if config.fonte_ali.get("ativa") and not (config.ali_app_key and config.ali_app_secret and config.ali_tracking_id):
        falta.append("ALIEXPRESS_APP_KEY / APP_SECRET / TRACKING_ID (portals.aliexpress.com)")
    if config.fonte_amazon.get("ativa") and not (config.amazon_credential_id and config.amazon_credential_secret):
        falta.append("AMAZON_CREDENTIAL_ID / SECRET — só existe depois de 10 vendas em 30 dias")
    return falta
