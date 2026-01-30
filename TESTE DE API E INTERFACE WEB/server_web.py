#!/usr/bin/env python3
"""
Servidor HTTP simples para servir a dashboard
Execute com: python server_web.py
Acesse em: http://localhost:5000
"""

import http.server
import socketserver
import os
import sys

PORT = 5000

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Desabilitar cache para desenvolvimento
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Expires', '0')
        super().end_headers()

    def do_GET(self):
        if self.path == '/':
            self.path = '/dashboard_completo.html'
        return super().do_GET()

# Mudar para o diretório do projeto
project_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(project_dir)

try:
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print("=" * 60)
        print("🌐 SERVIDOR WEB INICIADO")
        print("=" * 60)
        print(f"✅ Dashboard disponível em: http://localhost:{PORT}")
        print(f"📂 Diretório: {project_dir}")
        print(f"\n💡 Para parar o servidor: Ctrl + C")
        print("=" * 60)
        print()
        httpd.serve_forever()
except KeyboardInterrupt:
    print("\n\n✋ Servidor parado.")
    sys.exit(0)
except OSError as e:
    print(f"\n❌ Erro: {e}")
    print(f"\n💡 A porta {PORT} pode estar em uso. Tente usar outra porta.")
    sys.exit(1)
