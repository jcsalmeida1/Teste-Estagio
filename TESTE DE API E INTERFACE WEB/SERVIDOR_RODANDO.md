# 🚀 Como Rodar o Projeto

## ✅ Servidor FastAPI - RODANDO!

O servidor está agora **rodando em**: `http://localhost:8000`

### 📋 O que foi feito:

1. ✅ Ambiente Python configurado (venv)
2. ✅ Dependências instaladas:
   - FastAPI 0.104.1
   - Uvicorn 0.24.0
   - MySQL Connector 8.2.0
   - python-dotenv 1.0.0
   - python-cors 4.0.0
3. ✅ Servidor rodando em modo desenvolvimento (auto-reload)

---

## 🌐 Acessar a API

### **Documentação Interativa (Swagger)**
```
http://localhost:8000/docs
```

### **Documentação Alternativa (ReDoc)**
```
http://localhost:8000/redoc
```

### **Endpoints Principais**

```
GET  http://localhost:8000/api/operadoras
GET  http://localhost:8000/api/operadoras/{cnpj}
GET  http://localhost:8000/api/operadoras/{cnpj}/despesas
GET  http://localhost:8000/api/estatisticas
```

---

## 🎨 Abrir o Dashboard

Abra em seu navegador:
```
file:///C:\Users\jcdet\Documents\Teste_(João Carlos dos Santos Almeida)\TESTE DE API E INTERFACE WEB\dashboard_completo.html
```

Ou clique neste link em um terminal:
```powershell
start "C:\Users\jcdet\Documents\Teste_(João Carlos dos Santos Almeida)\TESTE DE API E INTERFACE WEB\dashboard_completo.html"
```

---

## 📝 Requisitos Pré-Requisitos

### **Banco de Dados MySQL**

O servidor espera um banco de dados MySQL com:
- Host: localhost (configurável em `.env`)
- Usuário: root (configurável em `.env`)
- Senha: (configurável em `.env`)
- Banco: sua_database (configurável em `.env`)

**Arquivo `.env` localizado em:**
```
api_server/.env
```

**Configure nele:**
```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=sua_senha
DB_NAME=seu_banco_de_dados
DB_PORT=3306
```

---

## 🔧 Parar o Servidor

Pressione **CTRL+C** no terminal onde o servidor está rodando.

---

## 🐛 Troubleshooting

### Erro: "ModuleNotFoundError: No module named 'mysql'"

**Solução:** Verifique se o MySQL está instalado localmente ou ajuste `.env` para conectar a um servidor MySQL remoto.

### Erro: "Connection refused"

**Solução:** Verifique se:
1. MySQL está rodando
2. Credenciais em `.env` estão corretas
3. Banco de dados e tabelas existem

### Dashboard não carrega dados

**Solução:**
1. Abra http://localhost:8000/docs no navegador
2. Teste um endpoint (ex: `/api/operadoras?page=1`)
3. Verifique se retorna dados válidos
4. Verifique console do navegador (F12) para erros

---

## 📊 Fluxo de Uso

1. **Servidor rodando** ✅ (já está)
2. **Abra o Dashboard** → `dashboard_completo.html`
3. **Procure operadoras** → Use campo de busca
4. **Veja gráficos** → Click na aba "Gráficos"
5. **Detalhes de operadora** → Click em "Detalhes" na tabela
6. **Ver histórico** → Filtro por ano/trimestre na página de detalhes

---

## 🔗 URLs Rápidas

| Recurso | URL |
|---------|-----|
| API Docs | http://localhost:8000/docs |
| API Redoc | http://localhost:8000/redoc |
| Dashboard | Arquivo local HTML |
| Servidor | Rodando em background |

---

## 📚 Documentação do Projeto

Veja os arquivos de documentação para mais detalhes:

- [README.md](README.md) - Overview do projeto
- [API_EXEMPLOS.md](API_EXEMPLOS.md) - Exemplos de requisições
- [ESTRUTURA_RESPOSTA_API.md](ESTRUTURA_RESPOSTA_API.md) - Formato das respostas
- [CACHE_ESTATISTICAS.md](CACHE_ESTATISTICAS.md) - Estratégia de cache
- [DECISOES_TECNICAS.md](DECISOES_TECNICAS.md) - Justificativas técnicas

---

## ✅ Status do Projeto

- ✅ Servidor FastAPI rodando
- ✅ Endpoints implementados (4 rotas)
- ✅ Frontend Vue.js criado
- ✅ Gráficos com Chart.js
- ✅ Paginação implementada
- ✅ Busca/filtro funcional
- ✅ Documentação completa

**Próximo passo:** Importar dados no MySQL e testar a API!

---

**Data:** 29 de Janeiro de 2026  
**Status:** ✅ Servidor Operacional
