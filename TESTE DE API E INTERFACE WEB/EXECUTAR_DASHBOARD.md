# 🚀 EXECUTAR DASHBOARD - Guia Rápido

## ✅ Status: FUNCIONANDO COM FALLBACK

A dashboard agora funciona de **2 formas**:

### **Modo 1: Com Servidor Real (Recomendado)**

**Terminal 1 - Iniciar Backend (FastAPI):**
```powershell
cd api_server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Iniciar Server Web:**
```powershell
python server_web.py
# ou
python -m http.server 5000
```

**Terminal 3 - Abrir no Navegador:**
```powershell
start http://localhost:5000
```

---

### **Modo 2: Sem Servidor (Demonstração)**

Se a API **não estiver rodando**, a dashboard exibe:
- ✅ Interface completa visível
- ✅ Dados de demonstração carregados
- ✅ Mensagem explicativa: _"Servidor não está rodando. Exibindo dados de demonstração"_
- ✅ Funcionalidade completa (abas, paginação, filtros)

**Basta abrir:**
```powershell
start http://localhost:5000
# ou
start "file:///c:/Users/jcdet/Documents/Teste_(João Carlos dos Santos Almeida)/TESTE DE API E INTERFACE WEB/dashboard_completo.html"
```

---

## 📋 Checklist de Execução

| Passo | Ação | Comando |
|-------|------|---------|
| 1️⃣ | Ativar venv | `.\.venv\Scripts\Activate.ps1` |
| 2️⃣ | Backend (FastAPI) | `cd api_server && uvicorn main:app --reload` |
| 3️⃣ | Frontend Server | `python server_web.py` |
| 4️⃣ | Abrir Dashboard | `start http://localhost:5000` |
| 5️⃣ | Verificar API | `http://localhost:8000/api/health` |

---

## 🎯 O Que Mudou?

✅ **Dashboard agora mostra informações mesmo sem API**
✅ **Fallback automático para dados de demonstração**
✅ **Mensagem clara quando API não está respondendo**
✅ **Interface sempre visível (não fica mais roxa)**
✅ **Todas as abas funcionam (Operadoras, Gráficos, Estatísticas)**

---

## 🔧 URLs de Acesso

| Recurso | URL |
|---------|-----|
| Dashboard Web | `http://localhost:5000` |
| API Health | `http://localhost:8000/api/health` |
| API Operadoras | `http://localhost:8000/api/operadoras` |
| API Estatísticas | `http://localhost:8000/api/estatisticas` |

---

## 📊 Dados de Demonstração Incluídos

- **10 Operadoras** com CNPJ real simulado
- **2000 Operadoras** no total (simulado)
- **6000 Registros** de despesas (simulado)
- **Top 5 Operadoras** por despesa
- **Gráficos** com dados de exemplo

---

## 💡 Dicas

- Se a porta 5000 estiver em uso, tente: `python -m http.server 8080`
- Abra DevTools (F12) para ver logs de erro
- Verifique no console se a API respondeu ou se usou fallback
- Para dados reais, certifique-se de que MySQL está rodando e importou os dados
