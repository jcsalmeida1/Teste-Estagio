# 🚀 Guia Passo a Passo - Dashboard de Despesas

## ✅ Checklist de Pré-requisitos

Antes de começar, certifique-se de que você tem:

- [ ] Python 3.8+ instalado ([Download](https://www.python.org))
- [ ] MySQL 8.0+ rodando com o banco `despesas_operadoras` criado
- [ ] Git ou acesso aos arquivos do projeto
- [ ] Navegador web moderno (Chrome, Firefox, Safari, Edge)

## 📋 Passo 1: Preparar o Banco de Dados

### 1.1 Verificar se o MySQL está rodando

**Windows:**
```cmd
mysql -u root -p
```

**Linux/macOS:**
```bash
mysql -u root -p
```

### 1.2 Importar o banco de dados

Execute o script SQL fornecido:

```bash
mysql -u root -p despesas_operadoras < importacao_mysql_8_0_CORRIGIDA.sql
```

### 1.3 Verificar se os dados foram importados

```bash
mysql -u root -p despesas_operadoras
```

Dentro do MySQL:
```sql
SELECT COUNT(*) FROM operadoras;
SELECT COUNT(*) FROM despesas_consolidadas;
```

## 🔧 Passo 2: Configurar o Servidor Backend

### 2.1 Configurar as credenciais de banco de dados

Abra o arquivo `api_server/.env` e edite com suas credenciais:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=sua_senha_aqui
DB_NAME=despesas_operadoras
DB_PORT=3306
```

### 2.2 Instalar dependências Python

**Windows (Git Bash ou CMD):**
```bash
cd api_server
pip install -r requirements.txt
```

**Linux/macOS:**
```bash
cd api_server
pip3 install -r requirements.txt
```

### 2.3 Iniciar o servidor

**Windows:**
```bash
python main.py
```

**Linux/macOS:**
```bash
python3 main.py
```

**Esperado:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

✅ O servidor estará disponível em: `http://localhost:8000`

### 2.4 Testar a API (opcional)

Abra em seu navegador: `http://localhost:8000/docs`

Você verá a documentação interativa do Swagger. Teste um endpoint:
- Clique em "GET /api/estatisticas"
- Clique em "Try it out"
- Clique em "Execute"

## 🌐 Passo 3: Executar a Interface Web

### 3.1 Opção A: Usar o script de inicialização

**Windows:**
```bash
start_web.bat
```

**Linux/macOS:**
```bash
chmod +x start_web.sh
./start_web.sh
```

### 3.2 Opção B: Manual com Python

```bash
cd web_interface
python -m http.server 8080
# ou
python3 -m http.server 8080
```

### 3.3 Opção C: Abrir diretamente no navegador

Simplesmente abra o arquivo `web_interface/index.html` no seu navegador.

## 🎯 Passo 4: Acessar a Aplicação

Abra seu navegador e navegue para:

**Se usar HTTP Server:** `http://localhost:8080`

**Se abrir o arquivo direto:** A página abrirá automaticamente

## ✨ Funcionalidades Disponíveis

### Dashboard Principal
1. **Estatísticas Gerais**: Veja totais e médias
2. **Top 5 Operadoras**: Identifique os maiores gastos
3. **Gráficos por Estado**: Análise geográfica

### Lista de Operadoras
1. **Buscar**: Por CNPJ ou razão social
2. **Paginar**: 10 operadoras por página
3. **Selecionar**: Clique para ver detalhes

### Detalhes da Operadora
1. **Aba Detalhes**: Informações gerais e estatísticas
2. **Aba Despesas**: 
   - Tabela com histórico completo
   - Filtros por ano e trimestre
   - Paginação de 20 registros

## 🐛 Solução de Problemas

### Erro: "Não consegue conectar ao banco de dados"

**Solução:**
1. Verifique se MySQL está rodando
2. Teste a conexão:
   ```bash
   mysql -u root -p despesas_operadoras
   ```
3. Verifique o arquivo `.env` com as credenciais corretas

### Erro: "CORS error" ou "API não responde"

**Solução:**
1. Certifique-se de que o servidor FastAPI está rodando
2. Verifique se a porta 8000 está disponível
3. Tente acessar: `http://localhost:8000/api/health`

### Interface em branco ou sem dados

**Solução:**
1. Abra o console do navegador (F12)
2. Procure por mensagens de erro
3. Verifique se o servidor está rodando
4. Limpe o cache: Ctrl+F5 ou Cmd+Shift+R

## 📊 Fluxo de Uso Típico

```
1. Abra a aplicação web
   ↓
2. Visualize as estatísticas gerais na página inicial
   ↓
3. Navegue pela lista de operadoras
   ↓
4. Clique em uma operadora para ver detalhes
   ↓
5. Visualize histórico de despesas
   ↓
6. Use filtros para análises específicas
```

## 🔐 Segurança em Produção

Para colocar em produção, considere:

1. **Autenticação**: Implemente JWT ou OAuth2
2. **HTTPS**: Use certificados SSL/TLS
3. **CORS**: Restrinja os domínios autorizados
4. **Rate Limiting**: Proteja contra abuso
5. **Variáveis de Ambiente**: Não hardcode senhas
6. **Validação**: Valide todas as entradas
7. **Banco de Dados**: Use senhas fortes, restringir acessos

## 📞 Suporte

Se encontrar problemas:

1. Consulte o arquivo `README.md` para documentação completa
2. Verifique os logs do servidor (terminal onde rodou `main.py`)
3. Abra o console do navegador (F12) para erros client-side
4. Acesse `http://localhost:8000/docs` para testar APIs

## ✅ Verificação Final

Para garantir que tudo está funcionando:

- [ ] MySQL está rodando e banco foi importado
- [ ] Servidor FastAPI está rodando em http://localhost:8000
- [ ] Interface web carrega em http://localhost:8080
- [ ] Dashboard mostra estatísticas
- [ ] Lista de operadoras carrega dados
- [ ] Consegue selecionar uma operadora e ver detalhes
- [ ] Filtros de despesas funcionam

Se todos os itens estão marcados, parabéns! 🎉 Sua aplicação está pronta!

---

**Dúvidas?** Consulte o README.md para mais informações!
