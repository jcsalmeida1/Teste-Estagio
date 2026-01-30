@echo off
REM Script para executar a dashboard com fallback automatico
REM Windows PowerShell

echo.
echo =========================================================
echo.  DASHBOARD DE DESPESAS - Inicializador
echo.
echo =========================================================
echo.

REM Obter o diretorio do script
cd /d "%~dp0"

echo [1/4] Ativando ambiente virtual...
call .\.venv\Scripts\activate.bat

echo [2/4] Iniciando servidor web em background...
start "Dashboard Server" python server_web.py

echo [3/4] Aguardando inicializacao...
timeout /t 2

echo [4/4] Abrindo dashboard no navegador...
start http://localhost:5000

echo.
echo =========================================================
echo. OK! Dashboard aberta em http://localhost:5000
echo.
echo. - Se a API estiver rodando em http://localhost:8000
echo.   a dashboard usara dados reais
echo.
echo. - Se a API NAO estiver rodando
echo.   a dashboard mostrara dados de demonstracao
echo.
echo. Para iniciar a API em outro terminal:
echo.   cd api_server
echo.   python -m uvicorn main:app --reload
echo.
echo =========================================================
echo.

pause
