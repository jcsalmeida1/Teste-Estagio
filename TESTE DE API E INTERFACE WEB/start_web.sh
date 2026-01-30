#!/bin/bash

# Script para iniciar a interface web

echo "========================================="
echo "Dashboard de Despesas - Interface Web"
echo "========================================="
echo ""

# Entrar na pasta web_interface
cd web_interface

echo "Iniciando servidor HTTP em http://localhost:8080"
echo "Pressione Ctrl+C para parar"
echo ""

# Iniciar servidor HTTP Python
python3 -m http.server 8080
