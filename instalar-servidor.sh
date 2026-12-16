#!/usr/bin/env bash
# Instala/atualiza o Pechincha PT num servidor Ubuntu/Debian e deixa-o a correr 24 h.
# Uso (na consola do servidor, como root):
#   curl -sL https://raw.githubusercontent.com/<utilizador>/pechincha-bot/main/instalar-servidor.sh | bash -s -- <utilizador>/pechincha-bot
set -e
REPO="${1:?indica o repositório, ex.: vhpol/pechincha-bot}"
DEST=/opt/pechincha-bot
echo "== 1/5 A instalar o que falta =="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq git python3-venv python3-pip tesseract-ocr fonts-dejavu-core tzdata ufw caddy >/dev/null
timedatectl set-timezone Europe/Lisbon || true
# memória extra (swap) para servidores pequenos de 1-2 GB
if [ ! -f /swapfile ] && [ "$(free -m | awk '/Mem:/{print $2}')" -lt 3000 ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab || true
fi
id pechincha >/dev/null 2>&1 || useradd -r -m -s /bin/bash pechincha
echo "== 2/5 A descarregar o programa ($REPO) =="
if [ -d "$DEST/.git" ]; then sudo -u pechincha git -C "$DEST" pull -q --ff-only || git -c safe.directory="$DEST" -C "$DEST" pull -q; else git clone -q "https://github.com/$REPO.git" "$DEST"; fi
chown -R pechincha:pechincha "$DEST"
cd "$DEST"
echo "== 3/5 A preparar o Python =="
sudo -u pechincha python3 -m venv .venv
sudo -u pechincha .venv/bin/pip install -q --upgrade pip
sudo -u pechincha .venv/bin/pip install -q -r requirements.txt
[ -f .env ] || sudo -u pechincha cp .env.example .env
grep -q '^PAINEL_HOST=' .env && sed -i 's/^PAINEL_HOST=.*/PAINEL_HOST=127.0.0.1/' .env || echo 'PAINEL_HOST=127.0.0.1' >> .env
grep -q '^PECHINCHA_SERVIDOR=' .env || echo 'PECHINCHA_SERVIDOR=1' >> .env
NOVA=""
if ! grep -q '^PAINEL_SENHA=.\+' .env; then
  NOVA=$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 14)
  sed -i '/^PAINEL_SENHA=/d' .env; echo "PAINEL_SENHA=$NOVA" >> .env
fi
chown pechincha:pechincha .env; chmod 600 .env
echo "== 4/5 A criar o serviço (arranca sozinho e reinicia se cair) =="
cat > /etc/systemd/system/pechincha-bot.service <<SERV
[Unit]
Description=Pechincha PT - bot
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=$DEST
ExecStart=$DEST/.venv/bin/python -m ofertas
Restart=always
RestartSec=5
User=pechincha

[Install]
WantedBy=multi-user.target
SERV
systemctl daemon-reload
systemctl enable -q pechincha-bot
systemctl restart pechincha-bot
echo "== 5/5 Endereço seguro (HTTPS) e firewall =="
IP=$(curl -s -4 ifconfig.me || hostname -I | awk '{print $1}')
HOST="$(echo "$IP" | tr '.' '-').sslip.io"
cat > /etc/caddy/Caddyfile <<CADDY
$HOST {
    reverse_proxy 127.0.0.1:8765
}
CADDY
systemctl enable -q caddy
systemctl restart caddy
ufw allow OpenSSH >/dev/null 2>&1 || true
ufw allow 80/tcp >/dev/null 2>&1 || true
ufw allow 443/tcp >/dev/null 2>&1 || true
ufw delete allow 8765/tcp >/dev/null 2>&1 || true
yes | ufw enable >/dev/null 2>&1 || true
echo
echo "======================================================"
echo " ✅ Pechincha PT instalado e a correr"
echo "    Painel:  https://$HOST   (o cadeado pode demorar 1 minuto na 1.ª vez)"
[ -n "$NOVA" ] && echo "    Palavra-passe do painel: $NOVA   (utilizador: qualquer nome)"
echo "    Ver o que está a fazer: journalctl -u pechincha-bot -f"
echo "    Atualizar no futuro: volta a correr o mesmo comando"
echo "======================================================"
