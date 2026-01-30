# 🚀 GUIA PRÁTICO DE IMPLEMENTAÇÃO - BANCO DE DADOS DESPESAS SAÚDE

## ⚡ INÍCIO RÁPIDO (5 minutos)

Se você já tem MySQL instalado:

```bash
# 1. Criar banco
mysql -u root -p -e "CREATE DATABASE despesas_saude;"

# 2. Executar DDL
mysql -u root -p despesas_saude < script_sql_mysql_normalizado.sql

# 3. Executar importação CORRIGIDA
mysql -u root -p despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql

# 4. Executar queries analíticas CORRIGIDAS
mysql -u root -p despesas_saude < queries_analíticas_CORRIGIDAS.sql

# 5. Verificar resultado
mysql -u root -p -e "SELECT COUNT(*) FROM despesas_saude.operadoras; SELECT COUNT(*) FROM despesas_saude.despesas_consolidadas;"
```

---

## 📋 PRÉ-REQUISITOS

- [ ] MySQL 8.0+ instalado
- [ ] 3 arquivos CSV no diretório correto:
  - `consolidado_despesas.csv` (5.030 registros)
  - `Relatorio_cadop.csv` (1.112 registros)  
  - `despesas_agregadas.csv` (861 registros)
- [ ] 4 arquivos SQL na pasta atual:
  - `script_sql_mysql_normalizado.sql`
  - `importacao_mysql_8_0_CORRIGIDA.sql`
  - `queries_analíticas_CORRIGIDAS.sql`
  - `REVISAO_COMPLETA_E_CORRECOES.md` (este guia)

**Localização Recomendada:**
```
C:\mysql_project\
├── consolidado_despesas.csv
├── Relatorio_cadop.csv
├── despesas_agregadas.csv
├── script_sql_mysql_normalizado.sql
├── importacao_mysql_8_0_CORRIGIDA.sql
├── queries_analíticas_CORRIGIDAS.sql
└── REVISAO_COMPLETA_E_CORRECOES.md
```

---

## 🔧 PASSO 1: PREPARAR CSVs

### Opção A: Sem Acentos no Caminho (RECOMENDADO)
```bash
# Windows PowerShell
mkdir C:\mysql_project\data
Copy-Item "C:\Users\jcdet\Documents\Teste_(João Carlos dos Santos Almeida)\TESTE DE BANCO DE DADOS E ANÁLISE\*.csv" -Destination "C:\mysql_project\data\"
```

### Opção B: Com Acentos (Se Necessário)
```bash
# Editar importacao_mysql_8_0_CORRIGIDA.sql
# Substituir todas ocorrências de caminho
# De:  'C:/mysql_project/data/consolidado_despesas.csv'
# Para: 'C:/Users/jcdet/Documents/Teste_(João Carlos dos Santos Almeida)/TESTE DE BANCO DE DADOS E ANÁLISE/consolidado_despesas.csv'
```

⚠️ **ATENÇÃO ACENTOS:**
MySQL pode ter problema com acentos em caminhos. Se erro ocorrer:
```sql
-- Verificar diretório seguro MySQL
SHOW VARIABLES LIKE 'secure_file_priv';
-- Copiar CSVs para este diretório
```

---

## 📝 PASSO 2: CRIAR BANCO DE DADOS

### Via CLI (Terminal/PowerShell):
```bash
mysql -u root -p

# Dentro do MySQL:
CREATE DATABASE despesas_saude CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE despesas_saude;
EXIT;
```

### Verificar criação:
```bash
mysql -u root -p -e "SHOW DATABASES;" | grep despesas_saude
```

---

## 🗂️ PASSO 3: CARREGAR SCHEMA DDL

### Opção A: Arquivo SQL Completo
```bash
mysql -u root -p despesas_saude < script_sql_mysql_normalizado.sql
```

### Opção B: Linha por linha (DEBUG)
```bash
mysql -u root -p despesas_saude
# Cole o conteúdo de script_sql_mysql_normalizado.sql aqui
```

### Verificar Criação das Tabelas:
```bash
mysql -u root -p -e "DESCRIBE despesas_saude.operadoras;"
mysql -u root -p -e "DESCRIBE despesas_saude.despesas_consolidadas;"
mysql -u root -p -e "DESCRIBE despesas_saude.despesas_agregadas;"
mysql -u root -p -e "DESCRIBE despesas_saude.id_consolidado_mapping;"
```

Expected Output (sample):
```
+---------------+-------------+
| Field         | Type        |
+---------------+-------------+
| operadora_id  | int         |
| razao_social  | varchar(255)|
| cnpj          | varchar(20) |
| ...           | ...         |
+---------------+-------------+
```

---

## 📥 PASSO 4: IMPORTAR DADOS (CORRIGIDO)

### Executar Script de Importação:
```bash
mysql -u root -p despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql
```

### ⚠️ Se Receber Erro de Caminho:

**Erro Típico:**
```
ERROR 1290 (HY000): The MySQL server is not configured to allow local file uploads
```

**Solução:**
```sql
-- No MySQL:
SET GLOBAL local_infile = 1;
SET GLOBAL secure_file_priv = '';

-- Depois tentar novamente
mysql -u root -p despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql
```

### Verificar Counts Após Import:
```bash
mysql -u root -p -e "
SELECT 
  'operadoras' as tabela, COUNT(*) as registros FROM despesas_saude.operadoras
UNION ALL
SELECT 
  'despesas_consolidadas' as tabela, COUNT(*) as registros FROM despesas_saude.despesas_consolidadas
UNION ALL
SELECT 
  'despesas_agregadas' as tabela, COUNT(*) as registros FROM despesas_saude.despesas_agregadas
UNION ALL
SELECT 
  'id_consolidado_mapping' as tabela, COUNT(*) as registros FROM despesas_saude.id_consolidado_mapping;
"
```

**Expected Resultado:**
```
+------------------------+----------+
| tabela                 | registros|
+------------------------+----------+
| operadoras             |    1,112 |
| despesas_consolidadas  |    5,030 |
| despesas_agregadas     |      861 |
| id_consolidado_mapping |    5,030 |
+------------------------+----------+
```

---

## 🔍 PASSO 5: VALIDAR INTEGRIDADE

### 1. Verificar Foreign Keys Válidas:
```bash
mysql -u root -p -e "
SELECT 
  COUNT(*) as registros_sem_fk_valida
FROM despesas_saude.despesas_consolidadas dc
WHERE dc.operadora_id NOT IN (SELECT operadora_id FROM despesas_saude.operadoras);
"
```
✅ Deve retornar: **0** (zero)

### 2. Verificar Trimestres Válidos:
```bash
mysql -u root -p -e "
SELECT 
  DISTINCT trimestre
FROM despesas_saude.despesas_consolidadas
ORDER BY trimestre;
"
```
✅ Deve retornar: **1, 2, 3** apenas

### 3. Verificar Campos Obrigatórios:
```bash
mysql -u root -p -e "
SELECT 
  'operadora_id NULL' as verificacao, COUNT(*) as quantidade
FROM despesas_saude.despesas_consolidadas WHERE operadora_id IS NULL
UNION ALL
SELECT 
  'trimestre NULL' as verificacao, COUNT(*) as quantidade
FROM despesas_saude.despesas_consolidadas WHERE trimestre IS NULL
UNION ALL
SELECT 
  'valor_despesas NULL' as verificacao, COUNT(*) as quantidade
FROM despesas_saude.despesas_consolidadas WHERE valor_despesas IS NULL;
"
```
✅ Todas as linhas devem retornar: **0**

### 4. Verificar Valores Negativos/Inválidos:
```bash
mysql -u root -p -e "
SELECT 
  COUNT(*) as registros_com_valor_negativo
FROM despesas_saude.despesas_consolidadas
WHERE valor_despesas < 0;
"
```
⚠️ Pode retornar > 0 (são ajustes legítimos do dataset)

---

## 📊 PASSO 6: EXECUTAR QUERIES ANALÍTICAS

### Opção A: Executar Todas as Queries:
```bash
mysql -u root -p despesas_saude < queries_analíticas_CORRIGIDAS.sql
```

### Opção B: Executar Query Individual:
```bash
mysql -u root -p -e "
USE despesas_saude;
-- Cole conteúdo da Query aqui
SELECT ...
"
```

### 🎯 Queries Principais (Esperadas):

**Query 1: TOP 5 Crescimento**
```bash
mysql -u root -p -e "
USE despesas_saude;
-- Copiar e colar a Query 1 daqui: queries_analíticas_CORRIGIDAS.sql
-- (linhas 1-50 aproximadamente)
"
```
✅ Deve retornar 5-10 registros com crescimento percentual

**Query 2: Distribuição UF**
```bash
mysql -u root -p -e "
USE despesas_saude;
-- Copiar e colar a Query 2
"
```
✅ Deve retornar 5-27 registros (UFs com dados)

**Query 3: Operadoras Acima da Média**
```bash
mysql -u root -p -e "
USE despesas_saude;
-- Copiar e colar a Query 3
"
```
✅ Deve retornar operadoras com 2+ trimestres acima média

---

## 🐛 TROUBLESHOOTING - PROBLEMAS COMUNS

### ❌ Erro: "Table doesn't exist"
```
ERROR 1146 (42S02): Table 'despesas_saude.operadoras' doesn't exist
```
**Solução:**
```bash
# Executar novamente o script DDL
mysql -u root -p despesas_saude < script_sql_mysql_normalizado.sql
```

---

### ❌ Erro: "Cannot open file"
```
ERROR 29 (HY000): File '/path/file.csv' not found
```
**Solução:**
```bash
# 1. Verificar caminho exato
ls -la C:\mysql_project\data\

# 2. Editar importacao_mysql_8_0_CORRIGIDA.sql com caminho correto
# 3. Ou copiar CSVs para local correto
```

---

### ❌ Erro: "Illegal mix of collations"
```
ERROR 1267 (HY000): Illegal mix of collations for operation
```
**Solução:**
```bash
# Recriar banco com UTF-8
mysql -u root -p -e "DROP DATABASE despesas_saude;"
mysql -u root -p -e "CREATE DATABASE despesas_saude CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

---

### ❌ Erro: "Duplicate entry for key"
```
ERROR 1062 (23000): Duplicate entry '123' for key 'PRIMARY'
```
**Solução:**
```bash
# Limpar tabelas e reimportar
mysql -u root -p -e "
USE despesas_saude;
TRUNCATE TABLE operadoras;
TRUNCATE TABLE despesas_consolidadas;
TRUNCATE TABLE despesas_agregadas;
TRUNCATE TABLE id_consolidado_mapping;
"

# Depois reimportar
mysql -u root -p despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql
```

---

### ❌ Erro: "Out of memory"
```
ERROR 1317 (HY000): Query execution was interrupted
```
**Solução:**
```bash
# Aumentar memória MySQL
# Editar /etc/mysql/my.cnf (Linux) ou MySQL ini file (Windows)
# Adicionar: max_allowed_packet = 256M
# Reiniciar MySQL
```

---

## 📈 PASSO 7: OTIMIZAÇÃO (OPCIONAL)

### Criar Índices para Performance:
```sql
USE despesas_saude;

-- Índices na tabela despesas_consolidadas
CREATE INDEX idx_operadora_id ON despesas_consolidadas(operadora_id);
CREATE INDEX idx_trimestre ON despesas_consolidadas(trimestre);
CREATE INDEX idx_ano ON despesas_consolidadas(ano);
CREATE INDEX idx_operadora_trimestre_ano ON despesas_consolidadas(operadora_id, trimestre, ano);

-- Verificar índices criados
SHOW INDEXES FROM despesas_consolidadas;
```

### Medir Tempo de Query:
```sql
-- Ativar profiling
SET profiling = 1;

-- Executar query
SELECT COUNT(*) FROM despesas_consolidadas WHERE operadora_id = 1;

-- Ver tempo
SHOW PROFILES;
```

---

## 💾 PASSO 8: BACKUP (IMPORTANTE!)

### Backup do Banco Inteiro:
```bash
# Linux/Mac
mysqldump -u root -p despesas_saude > backup_despesas_saude_$(date +%Y%m%d).sql

# Windows PowerShell
mysqldump -u root -p despesas_saude | Out-File backup_despesas_$(Get-Date -Format yyyyMMdd).sql
```

### Backup de Tabela Específica:
```bash
mysqldump -u root -p despesas_saude operadoras > backup_operadoras.sql
```

### Restaurar de Backup:
```bash
mysql -u root -p despesas_saude < backup_despesas_saude_20250101.sql
```

---

## 🧪 PASSO 9: TESTES FINAIS

### Checklist de Validação:

```bash
# 1. Banco existe?
mysql -u root -p -e "SHOW DATABASES LIKE 'despesas_saude';"

# 2. Tabelas criadas?
mysql -u root -p -e "SHOW TABLES FROM despesas_saude;"

# 3. Dados importados?
mysql -u root -p -e "SELECT COUNT(*) FROM despesas_saude.despesas_consolidadas;"

# 4. FK válidas?
mysql -u root -p -e "SELECT COUNT(*) FROM despesas_saude.despesas_consolidadas WHERE operadora_id NOT IN (SELECT operadora_id FROM despesas_saude.operadoras);"

# 5. Queries executam sem erro?
mysql -u root -p despesas_saude < queries_analíticas_CORRIGIDAS.sql 2>&1 | grep -i "error"

# Se não houver erros, tudo OK!
echo "✅ SUCESSO - Todos os testes passaram!"
```

---

## 📞 SUPORTE

### Se algo der errado:

1. **Verificar log de erros MySQL:**
   ```bash
   # Windows
   tail -100 "C:\ProgramData\MySQL\MySQL Server 8.0\Data\COMPUTERNAME.err"
   
   # Linux
   tail -100 /var/log/mysql/error.log
   ```

2. **Reimportar com verbosidade:**
   ```bash
   mysql -u root -p -v -v -v despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql
   ```

3. **Executar script linha por linha:**
   - Abrir `importacao_mysql_8_0_CORRIGIDA.sql` em editor
   - Copiar seções e executar no MySQL uma por uma
   - Identificar linha exata do erro

---

## ✅ PRÓXIMAS ETAPAS

Após conclusão bem-sucedida:

1. **Criar dashboards/relatórios** com os dados importados
2. **Automatizar importação** (cron job / Windows Task Scheduler)
3. **Documentar insights** obtidos das queries analíticas
4. **Realizar backups periódicos** (diário/semanal)

---

**Versão:** 2.0 (Corrigida)  
**Data:** 2025  
**Status:** ✅ Pronto para Uso

