@echo off
REM Script para iniciar o servidor FastAPI no Windows

echo =========================================
echo Dashboard de Despesas - API Server
echo =========================================
echo.

REM Verificar se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python não está instalado ou não está no PATH
    echo Por favor, instale Python 3.8+ em https://www.python.org
    pause
    exit /b 1
)

REM Entrar na pasta api_server
cd api_server

REM Verificar se requirements.txt existe
if not exist requirements.txt (
    echo ERRO: requirements.txt não encontrado
    pause
    exit /b 1
)

REM Instalar dependências se necessário
echo.
echo Verificando dependências...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ERRO: Falha ao instalar dependências
    pause
    exit /b 1
)

REM Iniciar servidor
echo.
echo Iniciando servidor FastAPI...
echo =========================================
echo API disponível em: http://localhost:8000
echo Documentação em: http://localhost:8000/docs
echo =========================================
echo.

python main.py

pause
