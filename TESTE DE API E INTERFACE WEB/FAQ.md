# ❓ FAQ - Perguntas Frequentes

## 🚀 Instalação e Inicialização

### P: Como faço para instalar o projeto?
**R:** 
1. Tenha Python 3.8+ e MySQL 8.0+ instalados
2. Clone ou baixe os arquivos
3. Configure `.env` com suas credenciais MySQL
4. Execute `start_server.bat` (Windows) ou `./start_server.sh` (Linux/macOS)
5. Execute `start_web.bat` (Windows) ou `./start_web.sh` (Linux/macOS)
6. Abra http://localhost:8080

### P: Qual é a senha padrão do banco de dados?
**R:** Não existe. Você deve usar suas próprias credenciais MySQL configuradas em `api_server/.env`

### P: Posso usar Python 2?
**R:** Não. O projeto requer Python 3.8 ou superior. Você pode baixar em https://www.python.org

### P: O projeto precisa de Node.js?
**R:** Não. O frontend usa Vue.js via CDN, sem necessidade de build tools.

---

## 🔌 Conectividade

### P: A interface não consegue se comunicar com a API
**R:** Verifique:
1. API está rodando em `http://localhost:8000`
2. Porta 8000 não está bloqueada por firewall
3. Abra o navegador console (F12) e procure por erros CORS
4. Reinicie ambos (servidor e navegador)

### P: Erro: CORS blocked origin
**R:** A API tem CORS habilitado para qualquer origem. Se continuar:
1. Verifique se está acessando via `localhost:8080` (não IP)
2. Limpe o cache do navegador
3. Tente em outra aba/navegador

### P: Erro: Connection refused (Conexão recusada)
**R:** 
1. Verifique se o servidor FastAPI está rodando
2. Verifique se a porta 8000 está disponível
3. Try: `curl http://localhost:8000/api/health`
4. Se não responder, reinicie o servidor

### P: Como testar a API sem usar a interface web?
**R:** Use uma das opções:
1. **Swagger Docs:** Acesse http://localhost:8000/docs
2. **cURL:** `curl http://localhost:8000/api/operadoras`
3. **Postman:** Importe os exemplos de API_EXEMPLOS.md
4. **Python:** Use exemplos em API_EXEMPLOS.md

---

## 💾 Banco de Dados

### P: Erro: "Access Denied for user 'root'@'localhost'"
**R:**
1. Verifique a senha no arquivo `.env`
2. Teste localmente: `mysql -u root -p`
3. Confirme que MySQL está rodando

### P: Erro: "Unknown database 'despesas_operadoras'"
**R:**
1. Banco não foi criado ou importado
2. Execute o script SQL: `importacao_mysql_8_0_CORRIGIDA.sql`
3. Verifique: `mysql -u root -p -e "SHOW DATABASES;"`

### P: Nenhum dado aparece na interface
**R:**
1. Verifique se os dados foram importados: 
   ```bash
   mysql -u root -p despesas_operadoras -e "SELECT COUNT(*) FROM operadoras;"
   ```
2. Se retornar 0, importe o script SQL
3. Verifique os logs do servidor Python

### P: Tenho múltiplas versões de MySQL instaladas
**R:** Certifique-se de estar acessando a correta:
1. Verifique qual está rodando: `mysql --version`
2. Configure a porta em `.env` (padrão é 3306)
3. Teste a conexão: `mysql -h localhost -P 3306 -u root -p`

### P: Posso usar PostgreSQL em vez de MySQL?
**R:** Não, sem modificações. O código está escrito para MySQL. Para usar PostgreSQL:
1. Modificar `database.py` para usar `psycopg2`
2. Ajustar as queries (pequenas diferenças)
3. Usar o script SQL fornecido para PostgreSQL

---

## 🔑 Configuração e Credenciais

### P: Onde armazeno as credenciais de forma segura?
**R:** 
1. Use arquivo `.env` (já fornecido)
2. Nunca faça commit de `.env` em Git
3. Adicione `.env` ao `.gitignore`
4. Em produção, use variáveis de ambiente do sistema

### P: Posso mudar a porta da API?
**R:** Sim:
1. No arquivo `main.py`, mude `port=8000` para a porta desejada
2. Atualize a URL da API na interface (procure `apiUrl`)
3. Reinicie o servidor

### P: Posso mudar a porta da interface web?
**R:** Sim:
1. Se usar `python -m http.server`, adicione a porta: `python -m http.server 9000`
2. Acesse http://localhost:9000

---

## 🎨 Interface Web

### P: Página em branco quando carrega
**R:**
1. Abra console (F12) e procure por erros
2. Verifique se a API está rodando
3. Tente Ctrl+F5 para limpar cache
4. Verifique em outro navegador

### P: Dados carregam lentamente
**R:**
1. Verifique se o banco de dados é grande
2. Reduza o `limit` nas queries (use 5 em vez de 20)
3. Adicione filtros (ano, trimestre)
4. Considere adicionar índices no banco

### P: Botões/filtros não funcionam
**R:**
1. Abra console (F12) e procure por erros JavaScript
2. Verifique se API está respondendo
3. Tente atualizar a página
4. Limpe cache: Ctrl+Shift+Delete

### P: Formatação de números está errada
**R:** Isso é por design (formatação brasileira). Para mudar:
1. Edite `index.html`
2. Procure por `pt-BR`
3. Mude para `en-US` ou outro locale

---

## 🔧 Desenvolvimento e Debug

### P: Como ativar modo debug do FastAPI?
**R:** No arquivo `main.py`:
1. Mude `app.debug = False` para `True` (se existir)
2. Use `--reload` ao iniciar: `uvicorn main:app --reload`
3. Isso reinicia o servidor automaticamente ao salvar

### P: Como ver logs detalhados?
**R:**
1. **Backend:** Verifique a saída do terminal onde rodou `python main.py`
2. **Frontend:** Abra console (F12) e procure por logs
3. Use `console.log()` para debug
4. Use ferramentas de debug do navegador (Sources tab)

### P: Como fazer requisições personalizadas à API?
**R:** Use o Swagger em http://localhost:8000/docs ou veja exemplos em `API_EXEMPLOS.md`

### P: Posso adicionar novas rotas à API?
**R:** Sim! Edite `api_server/main.py`:
```python
@app.get("/api/novo-endpoint")
async def novo_endpoint():
    return {"mensagem": "Nova rota"}
```

---

## 📦 Dependências

### P: Erro ao instalar requirements
**R:**
1. Verifique se `pip` está atualizado: `pip install --upgrade pip`
2. Tente instalar manualmente: `pip install fastapi uvicorn mysql-connector-python`
3. Use `pip3` no Linux/macOS
4. Se permissão negada, use `--user`: `pip install --user -r requirements.txt`

### P: Qual versão do FastAPI devo usar?
**R:** A fornecida em `requirements.txt` (0.104.1). Versões mais recentes podem ter diferenças.

### P: Posso usar Anaconda em vez de pip?
**R:** Sim:
```bash
conda create -n despesas python=3.9
conda activate despesas
pip install -r requirements.txt
```

---

## 📊 Dados e Análise

### P: Dados não aparecem em "Top 5 Operadoras"
**R:**
1. Pode haver poucos registros no banco
2. Verifique se há dados em `despesas_consolidadas`
3. Confirme mapeamento de operadora_id

### P: Paginação não funciona
**R:**
1. Verifique se há dados suficientes (>10 para operadoras)
2. Confirme que API está retornando `total_pages` correto
3. Veja console para erros

### P: Filtros de ano/trimestre não funcionam
**R:**
1. Verifique se existem despesas para o período
2. Formato correto: ano=2023, trimestre=1
3. Tente sem filtros primeiro

---

## 🆘 Erros Comuns

### Erro: ModuleNotFoundError: No module named 'fastapi'
**R:** Instale dependências: `pip install -r requirements.txt`

### Erro: No module named 'mysql'
**R:** Instale: `pip install mysql-connector-python`

### Erro: Port 8000 is already in use
**R:** 
1. Encerrre outro processo usando porta 8000
2. **Windows:** `netstat -ano | findstr :8000`
3. **Linux/macOS:** `lsof -i :8000`
4. Ou mude a porta do servidor

### Erro: Unexpected keyword argument 'database'
**R:** Verifique sintaxe de conexão em `.env` e `config.py`

### Erro: 'NoneType' object is not subscriptable
**R:** Operadora não foi encontrada. Verifique CNPJ digitado.

---

## ⚡ Performance

### P: Sistema está lento
**R:**
1. Verifique tamanho do banco: `SELECT COUNT(*) FROM despesas_consolidadas;`
2. Adicione índices se necessário
3. Reduza `limit` em queries
4. Considere cache (Redis)

### P: Posso processar milhões de registros?
**R:** 
1. Com ajustes sim (paginação, índices, cache)
2. Considere background jobs para cálculos
3. Implemente rate limiting
4. Use pagination sempre

---

## 🔐 Segurança

### P: Como posso colocar em produção com segurança?
**R:**
1. Implemente autenticação (JWT/OAuth2)
2. Use HTTPS
3. Valide todas as entradas
4. Restrinja CORS
5. Use senhas fortes
6. Implemente rate limiting
7. Configure firewall

### P: Dados sensíveis estão expostos?
**R:** Sim, sem autenticação. Para produção:
1. Adicione JWT ou similar
2. Verifique permissões por usuário
3. Criptografe dados sensíveis
4. Use HTTPS

---

## 🤝 Contribuição

### P: Posso modificar o código?
**R:** Claro! O projeto é seu. Sugestões:
1. Adicione autenticação
2. Implemente gráficos
3. Adicione exportação (CSV/PDF)
4. Melhore performance

### P: Como reportar bugs?
**R:** 
1. Descreva o problema claramente
2. Incluir steps para reproduzir
3. Versões (Python, MySQL, navegador)
4. Logs de erro
5. Sugestões de solução

---

## 📞 Suporte Técnico

### P: Ainda não consegui resolver meu problema
**R:** Tente:
1. Ler `README.md` completo
2. Consultar `GUIA_RAPIDO.md`
3. Revisar `API_EXEMPLOS.md`
4. Verificar `BANCO_DE_DADOS.md`
5. Abrir issue com detalhes completos

### P: Posso contactar alguém?
**R:** Não há suporte direto. Use:
1. Documentação incluída
2. Fóruns públicos para ferramentas (FastAPI, Vue, MySQL)
3. Stack Overflow
4. GitHub Issues

---

## 📚 Recursos Adicionais

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Vue.js 3 Docs](https://vuejs.org/)
- [MySQL Docs](https://dev.mysql.com/)
- [Python Docs](https://docs.python.org/)

---

**Não encontrou sua pergunta aqui? Consulte a documentação completa em README.md!**
