# 📚 API DOCUMENTATION - Guia Completo

## ✅ URLs da Documentação

Agora você tem **3 formas** de acessar a documentação da API:

### **1️⃣ Swagger UI (Recomendado - Interativo)**
```
http://localhost:8000/docs
```
✅ Interface interativa  
✅ Teste os endpoints diretamente  
✅ Visualize responses em tempo real  
✅ Download automático do OpenAPI JSON  

---

### **2️⃣ ReDoc (Leitura)**
```
http://localhost:8000/redoc
```
✅ Documentação limpa e bem organizada  
✅ Melhor para leitura  
✅ Schema detalhado  

---

### **3️⃣ Documentação Customizada (Esta Página)**
```
http://localhost:5000/api_docs.html
```
✅ Interface personalizada  
✅ Exemplos de requisição  
✅ Botão "Testar Endpoint"  
✅ Respostas de exemplo formatadas  

---

### **4️⃣ Postman Collection**
```
./Postman_Collection_API_Operadoras.json
```
✅ Importe no Postman  
✅ Execute requests facilmente  
✅ Organize por folders  

---

## 🚀 Como Usar

### **Pré-requisito: API Rodando**
```powershell
cd api_server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **Abrir Documentação**

**Opção A: Swagger UI (Browser)**
```powershell
start http://localhost:8000/docs
```

**Opção B: Documentação Customizada**
```powershell
# Terminal 1: Iniciar servidor web
python server_web.py

# Terminal 2: Abrir
start http://localhost:5000/api_docs.html
```

---

## 📋 Endpoints Disponíveis

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/health` | Verifica se a API está funcionando |
| `GET` | `/api/operadoras` | Lista operadoras com paginação |
| `GET` | `/api/operadoras/{cnpj}` | Detalhes de uma operadora |
| `GET` | `/api/operadoras/{cnpj}/despesas` | Histórico de despesas |
| `GET` | `/api/estatisticas` | Estatísticas agregadas |

---

## 🧪 Testando a API

### **Método 1: cURL (Terminal)**
```bash
# Health check
curl http://localhost:8000/api/health

# Listar operadoras
curl "http://localhost:8000/api/operadoras?page=1&limit=10"

# Detalhes de operadora
curl "http://localhost:8000/api/operadoras/60.149.131/0001-05"

# Despesas com filtro
curl "http://localhost:8000/api/operadoras/60.149.131/0001-05/despesas?ano=2024"

# Estatísticas
curl http://localhost:8000/api/estatisticas
```

### **Método 2: Swagger UI (Browser)**
1. Abra `http://localhost:8000/docs`
2. Clique no endpoint que deseja testar
3. Preencha os parâmetros
4. Clique "Execute"
5. Veja a resposta em tempo real

### **Método 3: Postman**
1. Abra Postman
2. Importe `Postman_Collection_API_Operadoras.json`
3. Execute as requisições pré-configuradas

---

## 🔍 Exemplos de Requisições

### **1. Health Check**
```http
GET /api/health HTTP/1.1
Host: localhost:8000

Resposta:
{
  "status": "ok"
}
```

### **2. Listar Operadoras**
```http
GET /api/operadoras?page=1&limit=10 HTTP/1.1
Host: localhost:8000

Resposta:
{
  "page": 1,
  "limit": 10,
  "total": 2000,
  "total_pages": 200,
  "data": [
    {
      "operadora_id": 1,
      "cnpj": "60.149.131/0001-05",
      "razao_social": "Unimed do Brasil",
      "uf": "SP",
      "modalidade": "Seguro"
    }
  ]
}
```

### **3. Detalhes de Operadora**
```http
GET /api/operadoras/60.149.131/0001-05 HTTP/1.1
Host: localhost:8000

Resposta:
{
  "operadora_id": 1,
  "cnpj": "60.149.131/0001-05",
  "razao_social": "Unimed do Brasil",
  "uf": "SP",
  "modalidade": "Seguro",
  "estatisticas": {
    "total_despesas": 100,
    "total_gasto": 1500000.50,
    "media_despesa": 15000.00,
    "menor_despesa": 5000.00,
    "maior_despesa": 50000.00
  }
}
```

### **4. Despesas com Filtros**
```http
GET /api/operadoras/60.149.131/0001-05/despesas?ano=2024&trimestre=1 HTTP/1.1
Host: localhost:8000

Resposta:
{
  "cnpj": "60.149.131/0001-05",
  "operadora_id": 1,
  "page": 1,
  "limit": 20,
  "total": 50,
  "total_pages": 3,
  "filtros": {
    "ano": 2024,
    "trimestre": 1
  },
  "despesas": [
    {
      "despesa_id": 1,
      "descricao_despesa": "Sinistro Q1 2024",
      "trimestre": 1,
      "ano": 2024,
      "valor_despesas": 250000.00,
      "data_criacao": "2024-03-15"
    }
  ]
}
```

### **5. Estatísticas**
```http
GET /api/estatisticas HTTP/1.1
Host: localhost:8000

Resposta:
{
  "total_despesas": 15750000.50,
  "media_despesas": 7875000.25,
  "quantidade_operadoras": 2000,
  "quantidade_despesas": 6000,
  "menor_despesa": 1000.00,
  "maior_despesa": 5000000.00,
  "top_5_operadoras": [...],
  "despesas_por_estado": [...],
  "despesas_por_ano": [...]
}
```

---

## 🔧 Resolvendo Problemas

### **Problema: "Connection refused"**
✅ Certifique-se de que a API está rodando:
```powershell
cd api_server
python -m uvicorn main:app --reload
```

### **Problema: Swagger não carrega**
✅ Verifique a URL:
```
Correto: http://localhost:8000/docs
Incorreto: http://localhost:8000/docs#/...
```

### **Problema: "No data returned"**
✅ Certifique-se de que MySQL está rodando e tem dados:
```bash
mysql -u root -p
SELECT COUNT(*) FROM operadoras;
```

### **Problema: CORS errors**
✅ A API permite todos os origins (development):
```python
allow_origins=["*"]
```
Para produção, restrinja isto.

---

## 📖 Schema OpenAPI

A API gera automaticamente um schema OpenAPI 3.0 que pode ser acessado em:

```
http://localhost:8000/openapi.json
```

Este schema é usado pelo:
- ✅ Swagger UI (`/docs`)
- ✅ ReDoc (`/redoc`)
- ✅ Postman (importação)
- ✅ Outras ferramentas de API

---

## 🎯 Status Atual

| Recurso | Status | URL |
|---------|--------|-----|
| Swagger UI | ✅ Funcionando | `http://localhost:8000/docs` |
| ReDoc | ✅ Funcionando | `http://localhost:8000/redoc` |
| OpenAPI JSON | ✅ Disponível | `http://localhost:8000/openapi.json` |
| Documentação Customizada | ✅ Funcionando | `http://localhost:5000/api_docs.html` |
| Postman Collection | ✅ Disponível | `./Postman_Collection_API_Operadoras.json` |

---

## 💡 Dica

A melhor forma de testar a API é usar o **Swagger UI**:
1. Abra `http://localhost:8000/docs`
2. Cada endpoint tem um botão "Try it out"
3. Preencha os parâmetros
4. Veja a requisição e resposta em tempo real
5. Copie o cURL para outras ferramentas

**Agora você tem toda a documentação que precisa!** 🎉
