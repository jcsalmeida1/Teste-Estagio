@echo off
REM Script para iniciar a interface web

echo =========================================
echo Dashboard de Despesas - Interface Web
echo =========================================
echo.

REM Verificar se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo AVISO: Python não está instalado
    echo Abrindo o arquivo HTML diretamente no navegador...
    timeout /t 2
    start web_interface/index.html
    exit /b 0
)

REM Entrar na pasta web_interface
cd web_interface

echo Iniciando servidor HTTP em http://localhost:8080
echo Pressione Ctrl+C para parar
echo.

REM Iniciar servidor HTTP Python
python -m http.server 8080

pause
