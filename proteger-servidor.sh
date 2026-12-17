#!/usr/bin/env bash
# Proteções contra bloqueios por falta de memória (corre uma vez, como root):
#   sudo bash /opt/pechincha-bot/proteger-servidor.sh
set -e
echo "1/5 earlyoom: mata o processo que esgota a memória antes de o servidor bloquear"
apt-get install -y -qq earlyoom >/dev/null
sed -i 's/^EARLYOOM_ARGS=.*/EARLYOOM_ARGS="-m 8 -s 15 --prefer python"/' /etc/default/earlyoom || true
systemctl enable --now earlyoom >/dev/null

echo "2/5 menos uso do disco como memória (evita ficar lento a ponto de parar)"
echo "vm.swappiness=10" > /etc/sysctl.d/90-pechincha.conf
sysctl -q -p /etc/sysctl.d/90-pechincha.conf

echo "3/5 limites e vigilância do bot (reinicia-o sozinho se encravar ou gastar memória a mais)"
mkdir -p /etc/systemd/system/pechincha-bot.service.d
cat > /etc/systemd/system/pechincha-bot.service.d/protecao.conf <<'UNIT'
[Service]
MemoryHigh=550M
MemoryMax=700M
Restart=always
RestartSec=10
WatchdogSec=600
NotifyAccess=all
OOMScoreAdjust=300
UNIT

echo "4/5 reinício preventivo diário às 05:30 (fora do horário de publicação)"
cat > /etc/systemd/system/pechincha-reinicio.service <<'UNIT'
[Unit]
Description=Reinicio diario do Pechincha PT
[Service]
Type=oneshot
ExecStart=/bin/systemctl restart pechincha-bot
UNIT
cat > /etc/systemd/system/pechincha-reinicio.timer <<'UNIT'
[Unit]
Description=Reinicio diario do Pechincha PT as 05:30
[Timer]
OnCalendar=*-*-* 05:30:00
Persistent=false
[Install]
WantedBy=timers.target
UNIT

echo "extra: vigilância da internet (religa a rede e, se preciso, reinicia o servidor)"
cat > /usr/local/bin/pechincha-rede.sh <<'NET'
#!/usr/bin/env bash
F=/var/tmp/pechincha-rede.falhas
if curl -s -m 15 -o /dev/null https://api.telegram.org || curl -s -m 15 -o /dev/null https://1.1.1.1; then
  echo 0 > "$F"; exit 0
fi
n=$(( $(cat "$F" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$F"
logger -t pechincha-rede "sem internet ($n verificações seguidas)"
if [ "$n" -eq 2 ]; then systemctl restart systemd-networkd 2>/dev/null || netplan apply 2>/dev/null; systemctl restart pechincha-bot; fi
if [ "$n" -ge 4 ]; then echo 0 > "$F"; logger -t pechincha-rede "a reiniciar o servidor"; systemctl reboot; fi
NET
chmod +x /usr/local/bin/pechincha-rede.sh
cat > /etc/systemd/system/pechincha-rede.service <<'UNIT'
[Unit]
Description=Vigilancia da internet do Pechincha PT
[Service]
Type=oneshot
ExecStart=/usr/local/bin/pechincha-rede.sh
UNIT
cat > /etc/systemd/system/pechincha-rede.timer <<'UNIT'
[Unit]
Description=Verifica a internet de 5 em 5 minutos
[Timer]
OnBootSec=5min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT

echo "5/5 aplicar"
systemctl daemon-reload
systemctl enable --now pechincha-reinicio.timer pechincha-rede.timer >/dev/null
systemctl restart pechincha-bot
sleep 5
systemctl is-active pechincha-bot && echo "OK: proteções instaladas e bot a correr."
