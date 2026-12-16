"""Passar o bot do PC para um servidor (e fazer cópias completas).

No PC (app › Integrações › Servidor):
  1. "Enviar código para o GitHub" — põe o programa (sem segredos) no repositório
     <utilizador>/pechincha-bot, de onde o servidor o descarrega.
  2. "Exportar dados" — descarrega um .zip com .env, sessão de leitura de canais,
     base de dados e definições (SECRETO: não partilhes).
No servidor (depois do instalar-servidor.sh):
  3. Abre o painel do servidor › Integrações › Servidor › "Importar dados" e escolhe o .zip.
"""
import base64
import io
import json
import os
import zipfile

import requests

from .config import BASE_DIR, DATA_DIR, config

API = "https://api.github.com"
_INCLUIR = ["ofertas", "fontes", "requirements.txt", "requirements-windows.txt", "config.yaml", ".env.example",
            "INICIAR-WINDOWS.bat", "iniciar.sh", "instalar-servidor.sh", "Dockerfile", "LEIA-ME.md",
            "pechincha-bot.service"]
_DADOS_IGNORAR = {"copias", "imagens"}


def _ficheiros_codigo() -> dict[str, bytes]:
    out = {}
    for nome in _INCLUIR:
        p = BASE_DIR / nome
        if p.is_file():
            out[nome] = p.read_bytes()
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and "__pycache__" not in f.parts:
                    out[str(f.relative_to(BASE_DIR)).replace("\\", "/")] = f.read_bytes()
    return out


def enviar_codigo() -> dict:
    """Envia o código para <utilizador>/pechincha-bot num só commit (API de árvores do GitHub)."""
    if not config.github_token:
        raise RuntimeError("liga primeiro o GitHub (cartão Site automático)")
    h = {"Authorization": f"Bearer {config.github_token}", "Accept": "application/vnd.github+json"}
    user = requests.get(f"{API}/user", headers=h, timeout=20).json().get("login")
    if not user:
        raise RuntimeError("o GitHub recusou o token")
    repo = f"{user}/pechincha-bot"
    r = requests.get(f"{API}/repos/{repo}", headers=h, timeout=20)
    if r.status_code == 404:
        c = requests.post(f"{API}/user/repos", headers=h, timeout=30,
                          json={"name": "pechincha-bot", "private": False, "auto_init": True,
                                "description": "Pechincha PT — bot (sem segredos)"})
        if c.status_code not in (200, 201):
            raise RuntimeError(f"não consegui criar o repositório: {c.text[:150]}")
    ref = requests.get(f"{API}/repos/{repo}/git/ref/heads/main", headers=h, timeout=20).json()
    base = ref["object"]["sha"]
    arvore = []
    for caminho, dados in _ficheiros_codigo().items():
        b = requests.post(f"{API}/repos/{repo}/git/blobs", headers=h, timeout=60,
                          json={"content": base64.b64encode(dados).decode(), "encoding": "base64"}).json()
        modo = "100755" if caminho.endswith(".sh") else "100644"
        arvore.append({"path": caminho, "mode": modo, "type": "blob", "sha": b["sha"]})
    t = requests.post(f"{API}/repos/{repo}/git/trees", headers=h, timeout=60, json={"tree": arvore}).json()
    cm = requests.post(f"{API}/repos/{repo}/git/commits", headers=h, timeout=30,
                       json={"message": "Atualizar o Pechincha PT", "tree": t["sha"], "parents": [base]}).json()
    requests.patch(f"{API}/repos/{repo}/git/refs/heads/main", headers=h, timeout=30,
                   json={"sha": cm["sha"], "force": True}).raise_for_status()
    comando = (f"curl -sL https://raw.githubusercontent.com/{repo}/main/instalar-servidor.sh"
               f" | sudo bash -s -- {repo}")
    return {"repo": repo, "ficheiros": len(arvore), "comando": comando}


def exportar() -> bytes:
    """Zip com .env + data/ (sem cópias nem imagens). SECRETO."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        env = BASE_DIR / ".env"
        if env.exists():
            z.write(env, ".env")
        for f in DATA_DIR.rglob("*"):
            rel = f.relative_to(DATA_DIR)
            if f.is_file() and rel.parts[0] not in _DADOS_IGNORAR and not f.name.endswith(".log") \
                    and not f.name.endswith("-journal"):
                z.write(f, "data/" + str(rel).replace("\\", "/"))
    return out.getvalue()


def importar(zip_b64: str) -> dict:
    """Repõe .env e data/ a partir do zip exportado no PC. Mantém PAINEL_HOST/SENHA do servidor."""
    dados = base64.b64decode(zip_b64)
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        nomes = z.namelist()
        if ".env" not in nomes:
            raise RuntimeError("este ficheiro não parece uma exportação do Pechincha PT")
        for n in nomes:
            if ".." in n or n.startswith("/"):
                raise RuntimeError("ficheiro inválido")
        import os
        manter = {k: getattr(config, a) for k, a in (("PAINEL_HOST", "painel_host"), ("PAINEL_SENHA", "painel_senha"),
                                                    ("PAINEL_PORTA", "painel_porta"))}
        if os.getenv("PECHINCHA_SERVIDOR"):
            manter["PECHINCHA_SERVIDOR"] = "1"
        for n in nomes:
            if n == ".env":
                (BASE_DIR / ".env").write_bytes(z.read(n))
            elif n.startswith("data/") and not n.endswith("/"):
                destino = BASE_DIR / n
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(z.read(n))
    from .config import gravar_env
    gravar_env({k: str(v) for k, v in manter.items() if v})
    return {"ok": True, "ficheiros": len(nomes)}


def resumo() -> dict:
    import os
    return {"github": bool(config.github_token),
            "no_servidor": os.getenv("PECHINCHA_SERVIDOR") == "1" or config.painel_host != "127.0.0.1"}


def atualizar_programa() -> dict:
    """No servidor: vai buscar a versão mais recente ao GitHub (git pull) e instala o que faltar.
    Depois o painel reinicia o bot (o serviço systemd volta a arrancá-lo sozinho)."""
    import subprocess
    import sys
    from pathlib import Path
    if os.getenv("PECHINCHA_SERVIDOR") != "1":
        raise RuntimeError("isto só funciona no servidor — no PC as atualizações chegam pelo Claude")
    raiz = Path(__file__).resolve().parent.parent
    r = subprocess.run(["git", "-C", str(raiz), "pull", "-q", "--ff-only"], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError("git pull falhou: " + (r.stderr or r.stdout)[-300:])
    p = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(raiz / "requirements.txt")],
                       capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        raise RuntimeError("instalação de pacotes falhou: " + p.stderr[-300:])
    v = subprocess.run(["git", "-C", str(raiz), "log", "-1", "--format=%cd", "--date=format:%d/%m %H:%M"],
                       capture_output=True, text=True).stdout.strip()
    return {"ok": True, "mensagem": f"Programa atualizado (versão de {v}). A reiniciar…"}
