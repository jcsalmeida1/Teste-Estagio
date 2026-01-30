# 📡 Exemplos de Uso da API

Este arquivo contém exemplos de como usar a API de despesas de operadoras.

## 🔗 URL Base

```
http://localhost:8000
```

## 📚 Documentação Interativa

Acesse a documentação Swagger em:
```
http://localhost:8000/docs
```

---

## 1️⃣ Health Check

Verifica se a API está respondendo.

### Request
```bash
curl -X GET "http://localhost:8000/api/health"
```

### Response
```json
{
  "status": "ok"
}
```

---

## 2️⃣ GET /api/operadoras - Lista Operadoras

Lista todas as operadoras com paginação.

### Request
```bash
# Primeira página com 10 registros
curl -X GET "http://localhost:8000/api/operadoras?page=1&limit=10"

# Segunda página com 20 registros
curl -X GET "http://localhost:8000/api/operadoras?page=2&limit=20"

# Última página
curl -X GET "http://localhost:8000/api/operadoras?page=5&limit=10"
```

### Parameters
| Parâmetro | Tipo | Padrão | Descrição |
|-----------|------|--------|-----------|
| page | integer | 1 | Número da página |
| limit | integer | 10 | Registros por página (máximo 100) |

### Response
```json
{
  "page": 1,
  "limit": 10,
  "total": 150,
  "total_pages": 15,
  "data": [
    {
      "operadora_id": 1,
      "cnpj": "12345678000190",
      "razao_social": "Operadora X LTDA",
      "modalidade": "Seguro Saúde",
      "uf": "SP",
      "data_criacao": "2023-01-15T10:30:00"
    },
    {
      "operadora_id": 2,
      "cnpj": "98765432000101",
      "razao_social": "Operadora Y LTDA",
      "modalidade": "Plano de Saúde",
      "uf": "RJ",
      "data_criacao": "2023-01-16T11:45:00"
    }
  ]
}
```

---

## 2️⃣ GET /api/operadoras/{cnpj} - Detalhes da Operadora

Retorna informações detalhadas de uma operadora específica.

### Request
```bash
# Buscar operadora por CNPJ
curl -X GET "http://localhost:8000/api/operadoras/12345678000190"
```

### Parameters
| Parâmetro | Tipo | Descrição |
|-----------|------|-----------|
| cnpj | string | CNPJ da operadora |

### Response
```json
{
  "operadora_id": 1,
  "cnpj": "12345678000190",
  "razao_social": "Operadora X LTDA",
  "modalidade": "Seguro Saúde",
  "uf": "SP",
  "data_criacao": "2023-01-15T10:30:00",
  "estatisticas": {
    "total_despesas": 150,
    "total_gasto": 7500000.50,
    "media_despesa": 50000.00,
    "menor_despesa": 5000.00,
    "maior_despesa": 250000.00
  }
}
```

### Error Response
```json
{
  "error": "Operadora não encontrada",
  "cnpj": "00000000000000"
}
```

---

## 3️⃣ GET /api/operadoras/{cnpj}/despesas - Histórico de Despesas

Retorna o histórico de despesas de uma operadora com filtros opcionais.

### Request
```bash
# Todas as despesas
curl -X GET "http://localhost:8000/api/operadoras/12345678000190/despesas?page=1&limit=20"

# Despesas de um ano específico
curl -X GET "http://localhost:8000/api/operadoras/12345678000190/despesas?ano=2023&page=1"

# Despesas de um trimestre específico
curl -X GET "http://localhost:8000/api/operadoras/12345678000190/despesas?trimestre=1&page=1"

# Despesas de ano e trimestre específicos
curl -X GET "http://localhost:8000/api/operadoras/12345678000190/despesas?ano=2023&trimestre=1&page=1&limit=50"
```

### Parameters
| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|-------------|-----------|
| cnpj | string | Sim | CNPJ da operadora (na URL) |
| ano | integer | Não | Filtrar por ano (ex: 2023) |
| trimestre | integer | Não | Filtrar por trimestre (1, 2 ou 3) |
| page | integer | Não | Número da página (padrão: 1) |
| limit | integer | Não | Registros por página (padrão: 20, máximo: 100) |

### Response
```json
{
  "cnpj": "12345678000190",
  "operadora_id": 1,
  "page": 1,
  "limit": 20,
  "total": 45,
  "total_pages": 3,
  "filtros": {
    "ano": 2023,
    "trimestre": 1
  },
  "despesas": [
    {
      "despesa_id": 123,
      "descricao_despesa": "Despesas Administrativas",
      "trimestre": 1,
      "ano": 2023,
      "valor_despesas": 50000.00,
      "data_criacao": "2023-01-20T12:00:00"
    },
    {
      "despesa_id": 124,
      "descricao_despesa": "Despesas Operacionais",
      "trimestre": 1,
      "ano": 2023,
      "valor_despesas": 75000.00,
      "data_criacao": "2023-01-21T14:30:00"
    }
  ]
}
```

---

## 4️⃣ GET /api/estatisticas - Estatísticas Agregadas

Retorna estatísticas gerais do sistema.

### Request
```bash
curl -X GET "http://localhost:8000/api/estatisticas"
```

### Response
```json
{
  "total_despesas": 150000000.00,
  "media_despesas": 75000.00,
  "quantidade_operadoras": 150,
  "quantidade_despesas": 2000,
  "menor_despesa": 1000.00,
  "maior_despesa": 500000.00,
  "top_5_operadoras": [
    {
      "operadora_id": 5,
      "cnpj": "98765432000101",
      "razao_social": "Operadora Y LTDA",
      "uf": "RJ",
      "quantidade_despesas": 150,
      "total_despesas": 8000000.00,
      "media_despesa": 53333.33
    },
    {
      "operadora_id": 3,
      "cnpj": "55555555000100",
      "razao_social": "Operadora Z LTDA",
      "uf": "MG",
      "quantidade_despesas": 120,
      "total_despesas": 6500000.00,
      "media_despesa": 54166.67
    }
  ],
  "despesas_por_estado": [
    {
      "uf": "SP",
      "quantidade_operadoras": 45,
      "quantidade_despesas": 600,
      "total_despesas": 45000000.00,
      "media_despesa": 75000.00
    },
    {
      "uf": "RJ",
      "quantidade_operadoras": 35,
      "quantidade_despesas": 450,
      "total_despesas": 33000000.00,
      "media_despesa": 73333.33
    }
  ],
  "despesas_por_ano": [
    {
      "ano": 2023,
      "quantidade_operadoras": 140,
      "quantidade_despesas": 1800,
      "total_despesas": 135000000.00,
      "media_despesa": 75000.00
    },
    {
      "ano": 2022,
      "quantidade_operadoras": 125,
      "quantidade_despesas": 1200,
      "total_despesas": 90000000.00,
      "media_despesa": 75000.00
    }
  ]
}
```

---

## 🧪 Exemplos com cURL

### Exemplo 1: Buscar primeira página de operadoras
```bash
curl -X GET \
  "http://localhost:8000/api/operadoras?page=1&limit=10" \
  -H "Accept: application/json"
```

### Exemplo 2: Buscar detalhes de uma operadora
```bash
curl -X GET \
  "http://localhost:8000/api/operadoras/12345678000190" \
  -H "Accept: application/json"
```

### Exemplo 3: Buscar despesas de um ano específico
```bash
curl -X GET \
  "http://localhost:8000/api/operadoras/12345678000190/despesas?ano=2023&page=1&limit=50" \
  -H "Accept: application/json"
```

### Exemplo 4: Buscar estatísticas gerais
```bash
curl -X GET \
  "http://localhost:8000/api/estatisticas" \
  -H "Accept: application/json"
```

---

## 🔄 Exemplos com JavaScript/Fetch

### Exemplo 1: Buscar operadoras
```javascript
fetch('http://localhost:8000/api/operadoras?page=1&limit=10')
  .then(response => response.json())
  .then(data => console.log(data))
  .catch(error => console.error('Erro:', error));
```

### Exemplo 2: Buscar detalhes de operadora
```javascript
const cnpj = '12345678000190';
fetch(`http://localhost:8000/api/operadoras/${cnpj}`)
  .then(response => response.json())
  .then(data => console.log(data))
  .catch(error => console.error('Erro:', error));
```

### Exemplo 3: Buscar despesas com filtros
```javascript
const cnpj = '12345678000190';
const params = new URLSearchParams({
  ano: 2023,
  trimestre: 1,
  page: 1,
  limit: 20
});

fetch(`http://localhost:8000/api/operadoras/${cnpj}/despesas?${params}`)
  .then(response => response.json())
  .then(data => console.log(data))
  .catch(error => console.error('Erro:', error));
```

---

## 🧪 Exemplos com Python

### Exemplo 1: Buscar operadoras
```python
import requests

response = requests.get('http://localhost:8000/api/operadoras', params={
    'page': 1,
    'limit': 10
})

print(response.json())
```

### Exemplo 2: Buscar detalhes com tratamento de erro
```python
import requests

cnpj = '12345678000190'
response = requests.get(f'http://localhost:8000/api/operadoras/{cnpj}')

if response.status_code == 200:
    data = response.json()
    print(f"Operadora: {data['razao_social']}")
    print(f"Total gasto: R$ {data['estatisticas']['total_gasto']:.2f}")
else:
    print(f"Erro: {response.status_code}")
```

### Exemplo 3: Buscar despesas com filtros
```python
import requests

cnpj = '12345678000190'
response = requests.get(
    f'http://localhost:8000/api/operadoras/{cnpj}/despesas',
    params={
        'ano': 2023,
        'trimestre': 1,
        'page': 1,
        'limit': 50
    }
)

data = response.json()
print(f"Total de despesas encontradas: {data['total']}")
for despesa in data['despesas']:
    print(f"  - {despesa['descricao_despesa']}: R$ {despesa['valor_despesas']:.2f}")
```

---

## 🔌 Exemplos com Postman

### Importar Collection

1. Abra o Postman
2. Clique em "Import"
3. Crie as requisições manualmente seguindo os exemplos acima

### Variáveis Úteis

Você pode usar variáveis no Postman para facilitar:

```
Base URL: {{base_url}} = http://localhost:8000
CNPJ Operadora: {{cnpj}} = 12345678000190
```

---

## ⚠️ Tratamento de Erros

### Erro 404 - Operadora não encontrada

**Request:**
```bash
curl -X GET "http://localhost:8000/api/operadoras/00000000000000"
```

**Response:**
```json
{
  "error": "Operadora não encontrada",
  "cnpj": "00000000000000"
}
```

### Erro 500 - Erro interno do servidor

Se receber erro 500:
1. Verifique se o banco de dados está rodando
2. Verifique as credenciais em `.env`
3. Consulte os logs do servidor

---

## 📊 Dicas de Performance

1. **Limite apropriado**: Use `limit=50` em vez de `limit=100` para respostas mais rápidas
2. **Filtros específicos**: Use ano/trimestre para reduzir dados retornados
3. **Paginação**: Não carregue todas as páginas de uma vez
4. **Cache**: Implemente cache no cliente para dados que não mudam frequentemente

---

## 🔐 Segurança

Atualmente, a API NÃO possui autenticação. Em produção:

1. Implemente JWT ou OAuth2
2. Adicione rate limiting
3. Valide todas as entradas
4. Use HTTPS em vez de HTTP
5. Restrinja CORS aos domínios autorizados

---

**Última atualização:** 2024
