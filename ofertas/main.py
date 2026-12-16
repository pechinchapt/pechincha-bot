"""Linha de comandos.

  python -m ofertas               liga o bot (deixa a janela aberta)
  python -m ofertas verificar     diz o que falta configurar
  python -m ofertas meta-token    gera o token permanente da Página de Facebook + id do Instagram
  python -m ofertas exemplo       cria exemplo.jpg para veres a imagem dos posts
"""
import argparse
import getpass
import logging
import re
import sys

import requests

from .config import BASE_DIR, config, verificar


def _logs():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(BASE_DIR / "data" / "bot.log", encoding="utf-8")])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


def cmd_rodar(_):
    _logs()
    from . import painel
    painel.iniciar()
    url = painel.endereco()
    print(f"\n  Painel: {url}\n  (deixa esta janela aberta — fechar = parar o bot)\n")
    painel.abrir_no_navegador()
    if not config.bot_token:
        print("  Falta ligar o Telegram: abre o painel > Integrações.")
        import time
        while True:
            time.sleep(3600)
    from .bot import rodar
    rodar()


def cmd_verificar(_):
    falta = verificar()
    print("Tudo configurado ✅" if not falta else "Falta:\n  - " + "\n  - ".join(falta))


from .config import gravar_env as _gravar_env  # noqa: E402 (compatibilidade)


def cmd_meta_token(_):
    print("Gera o token PERMANENTE da Página (não expira) e descobre o id do Instagram.\n"
          "Precisas de: App ID e App Secret (developers.facebook.com > a tua app > Definições > Básico)\n"
          "e de um token de utilizador do Graph API Explorer com as permissões:\n"
          "pages_show_list, pages_manage_posts, pages_read_engagement, instagram_basic,\n"
          "instagram_content_publish, business_management.\n")
    v = config.graph_versao
    app_id = config.meta_app_id or input("App ID: ").strip()
    secret = config.meta_app_secret or getpass.getpass("App Secret (não aparece ao escrever): ").strip()
    curto = getpass.getpass("Token de utilizador (não aparece ao escrever): ").strip()
    r = requests.get(f"https://graph.facebook.com/{v}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret,
        "fb_exchange_token": curto}, timeout=30).json()
    if "access_token" not in r:
        raise SystemExit(f"Falhou: {r.get('error', r)}")
    contas = requests.get(f"https://graph.facebook.com/{v}/me/accounts", params={
        "fields": "id,name,access_token,instagram_business_account{id,username}",
        "access_token": r["access_token"]}, timeout=30).json().get("data", [])
    if not contas:
        raise SystemExit("Nenhuma Página encontrada — confirma que deste acesso à Página Pechincha PT.")
    for i, c in enumerate(contas, 1):
        print(f"{i}. {c['name']}")
    escolha = contas[int(input("Qual é a página? ") or 1) - 1] if len(contas) > 1 else contas[0]
    ig = escolha.get("instagram_business_account") or {}
    _gravar_env({"FACEBOOK_PAGE_ID": escolha["id"], "FACEBOOK_PAGE_TOKEN": escolha["access_token"],
                 "INSTAGRAM_USER_ID": ig.get("id", "")})
    print(f"\n✅ Guardado no .env: página «{escolha['name']}»"
          + (f" e Instagram @{ig.get('username')}" if ig else " (sem Instagram ligado à página!)"))
    print("O App Secret e o token de utilizador NÃO foram guardados.")


def cmd_exemplo(_):
    from datetime import datetime
    from . import cartao, textos
    from .config import TZ
    from .models import Oferta
    o = Oferta(plataforma="amazon", id_produto="B0EXEMPLO1",
               titulo="Auriculares Bluetooth com cancelamento de ruído e 40 h de bateria",
               url_afiliado="https://www.amazon.es/dp/B0EXEMPLO1?tag=" + config.amazon_tag,
               preco=19.99, preco_original=34.99, minimo_historico=True, cupao="PROMO5",
               visto_em=datetime.now(TZ))
    (BASE_DIR / "exemplo.jpg").write_bytes(cartao.gerar(o))
    print("Imagem: exemplo.jpg\n\n--- Telegram ---\n" + textos.telegram(o))
    print("\n--- Facebook ---\n" + textos.facebook(o))


def main():
    p = argparse.ArgumentParser(prog="ofertas")
    sub = p.add_subparsers()
    p.set_defaults(fn=cmd_rodar)
    sub.add_parser("verificar").set_defaults(fn=cmd_verificar)
    sub.add_parser("meta-token").set_defaults(fn=cmd_meta_token)
    sub.add_parser("exemplo").set_defaults(fn=cmd_exemplo)
    a = p.parse_args()
    a.fn(a)
