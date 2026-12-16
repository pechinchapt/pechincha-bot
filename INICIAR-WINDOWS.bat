@echo off
chcp 65001 >nul
title Pechincha PT - bot (nao feches esta janela)
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% --version >nul 2>nul || (
  echo [X] Python nao encontrado. Instala em https://www.python.org/downloads/ e marca "Add python.exe to PATH".
  pause
  exit /b 1
)
if not exist .venv (
  echo A preparar pela primeira vez, demora 1-2 minutos...
  %PY% -m venv .venv
)
call .venv\Scripts\activate.bat
echo A verificar o que e preciso instalar...
python -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo [X] Falhou a instalacao. Ve a tua ligacao a internet.
  pause
  exit /b 1
)
python -m pip install -q --disable-pip-version-check -r requirements-windows.txt >nul 2>nul || echo (aviso: leitura do preco nas imagens indisponivel)
if not exist .env copy .env.example .env >nul
echo.
echo  Pechincha PT a arrancar. O painel abre no navegador: http://localhost:8765
echo  Deixa esta janela aberta (podes minimiza-la). Fechar = parar o bot.
echo.
set PECHINCHA_ABRIR=1
:loop
python -m ofertas
set PECHINCHA_ABRIR=
echo A reiniciar em 3 segundos (fecha esta janela para parar)...
timeout /t 3 >nul
goto loop
