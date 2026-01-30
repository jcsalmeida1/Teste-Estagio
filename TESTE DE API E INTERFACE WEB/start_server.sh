#!/bin/bash

# Script para iniciar o servidor FastAPI no Linux/macOS

echo "========================================="
echo "Dashboard de Despesas - API Server"
echo "========================================="
echo ""

# Verificar se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "ERRO: Python 3 não está instalado"
    echo "Instale Python 3.8+ em https://www.python.org"
    exit 1
fi

# Entrar na pasta api_server
cd api_server

# Verificar se requirements.txt existe
if [ ! -f requirements.txt ]; then
    echo "ERRO: requirements.txt não encontrado"
    exit 1
fi

# Instalar dependências se necessário
echo ""
echo "Verificando dependências..."
pip3 install -q -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERRO: Falha ao instalar dependências"
    exit 1
fi

# Iniciar servidor
echo ""
echo "Iniciando servidor FastAPI..."
echo "========================================="
echo "API disponível em: http://localhost:8000"
echo "Documentação em: http://localhost:8000/docs"
echo "========================================="
echo ""

python3 main.py
