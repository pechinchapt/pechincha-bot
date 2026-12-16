#!/usr/bin/env bash
# Mac / Linux / servidor
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Instala o Python 3 (https://www.python.org/downloads/)"; exit 1; }
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] || { cp .env.example .env; echo "Preenche o ficheiro .env e corre outra vez."; exit 0; }
while true; do python -m ofertas; echo "Parou. A reiniciar em 15 s..."; sleep 15; done
