# GUIA RÁPIDO DE REFERÊNCIA - SQL
## Despesas de Operadoras de Saúde

---

## COMPARATIVO RÁPIDO: MySQL vs PostgreSQL

| Aspecto | MySQL 8.0 | PostgreSQL 10.0+ |
|---------|-----------|------------------|
| **Criar BD** | `CREATE DATABASE despesas_operadoras` | `CREATE DATABASE despesas_saude` |
| **Tipo Numérico** | `DECIMAL(18,2)` | `NUMERIC(18,2)` |
| **Tipo Data** | `DATE` | `DATE` |
| **Tipo Timestamp** | `TIMESTAMP` | `TIMESTAMP WITH TIME ZONE` |
| **Auto Increment** | `SERIAL` | `SERIAL` |
| **Big Int** | `BIGINT AUTO_INCREMENT` | `BIGSERIAL` |
| **Chave Estrangeira** | `CONSTRAINT fk_name FOREIGN KEY` | `CONSTRAINT fk_name FOREIGN KEY` |
| **Índice Composto** | `INDEX idx_name (col1, col2)` | `CREATE INDEX idx_name ON table(col1, col2)` |
| **View** | `CREATE OR REPLACE VIEW` | `CREATE OR REPLACE VIEW` |
| **Procedure** | `CREATE PROCEDURE (DELIMITER $$)` | `CREATE PROCEDURE (LANGUAGE plpgsql)` |
| **Trigger** | `AFTER/BEFORE INSERT/UPDATE` | `BEFORE/AFTER INSERT/UPDATE` |

---

## COMANDOS ESSENCIAIS

### MySQL

```bash
# Conectar ao BD
mysql -u usuario -p nome_banco

# Conectar remoto
mysql -h ip_servidor -u usuario -p nome_banco

# Executar script
mysql -u usuario -p nome_banco < script.sql

# Backup
mysqldump -u usuario -p nome_banco > backup.sql

# Restaurar
mysql -u usuario -p nome_banco < backup.sql
```

### PostgreSQL

```bash
# Conectar ao BD
psql -U usuario -d nome_banco

# Conectar remoto
psql -h ip_servidor -U usuario -d nome_banco

# Executar script
psql -U usuario -d nome_banco -f script.sql

# Backup (SQL)
pg_dump -U usuario nome_banco > backup.sql

# Backup (Custom)
pg_dump -U usuario -Fc nome_banco > backup.dump

# Restaurar
psql -U usuario -d nome_banco < backup.sql
```

---

## ESTRUTURA DE TABELAS (REFERÊNCIA RÁPIDA)

### Tabela: operadoras

```sql
-- Coluna | Tipo | Descrição
operadora_id      SERIAL/BIGSERIAL PRIMARY KEY
cnpj              VARCHAR(20) NOT NULL UNIQUE
razao_social      VARCHAR(255) NOT NULL
modalidade        VARCHAR(100)
uf                CHAR(2)
email             VARCHAR(255)
data_registro_ans DATE
data_criacao      TIMESTAMP
data_atualizacao  TIMESTAMP
```

### Tabela: despesas_consolidadas

```sql
despesa_id        BIGSERIAL PRIMARY KEY
operadora_id      INT FOREIGN KEY → operadoras
cnpj              VARCHAR(20)
descricao_despesa TEXT
trimestre         SMALLINT (1-4)
ano               SMALLINT (1900-2100)
valor_despesas    DECIMAL(18,2) (>=0)
data_criacao      TIMESTAMP
data_atualizacao  TIMESTAMP
```

### Tabela: despesas_agregadas

```sql
agregado_id       SERIAL PRIMARY KEY
razao_social      VARCHAR(255)
uf                VARCHAR(10)
total_despesas    DECIMAL(18,2)
quantidade_registros INT
media_trimestral  DECIMAL(18,2)
desvio_padrao     DECIMAL(18,2)
menor_valor       DECIMAL(18,2)
maior_valor       DECIMAL(18,2)
data_calculo      TIMESTAMP
```

---

## QUERIES MAIS USADAS

### 1. Listar Operadoras
```sql
SELECT * FROM operadoras LIMIT 10;
```

### 2. Contar Registros
```sql
SELECT COUNT(*) FROM despesas_consolidadas;
```

### 3. Despesas por Operadora
```sql
SELECT o.razao_social, SUM(dc.valor_despesas) as total
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.razao_social
ORDER BY total DESC;
```

### 4. Despesas por Período
```sql
SELECT ano, trimestre, SUM(valor_despesas) as total
FROM despesas_consolidadas
GROUP BY ano, trimestre
ORDER BY ano DESC, trimestre DESC;
```

### 5. Por Estado
```sql
SELECT o.uf, SUM(dc.valor_despesas) as total, COUNT(*) as num_registros
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.uf
ORDER BY total DESC;
```

### 6. Valores Altos
```sql
SELECT * FROM despesas_consolidadas
WHERE valor_despesas > 10000000
ORDER BY valor_despesas DESC;
```

### 7. Usando View
```sql
SELECT * FROM vw_despesas_por_operadora_periodo
WHERE razao_social LIKE '%JULHO%';
```

---

## ÍNDICES - QUANDO USAR

| Situação | Índice | Exemplo |
|----------|--------|---------|
| Busca exata | Simples | `INDEX idx_cnpj (cnpj)` |
| Range query | Simples | `INDEX idx_valor (valor_despesas)` |
| Duas colunas juntas | Composto | `INDEX idx_periodo (ano, trimestre)` |
| Foreign key | Automático | (criado com CONSTRAINT) |
| Ordem frequente | Simples | `INDEX idx_data (data_atualizacao)` |

❌ **NÃO criar índice em:**
- Colunas com poucos valores distintos (BOOLEAN)
- Colunas atualizadas muito frequentemente
- Colunas raramente usadas em queries

---

## TIPOS DE DADOS CORRETOS

### Para Dinheiro
```sql
✅ DECIMAL(18,2)      -- Certo
❌ FLOAT              -- Errado (perda de precisão)
❌ VARCHAR('123.45')  -- Errado (problemas operacionais)
```

### Para Data/Hora
```sql
✅ DATE               -- Data simples (3 bytes)
✅ TIMESTAMP          -- Data+hora (8 bytes)
✅ TIMESTAMP WITH TIME ZONE  -- Com timezone (PostgreSQL)
❌ VARCHAR('2025-01-29')      -- Errado (sem validação)
```

### Para Texto
```sql
✅ VARCHAR(255)  -- Tamanho máximo esperado
❌ TEXT          -- Se sabe tamanho máximo
❌ CHAR(255)     -- Ocupa 255 sempre (desperdício)
```

### Para Números Inteiros
```sql
✅ INT           -- -2B a +2B (maioria dos casos)
✅ BIGINT        -- -9T a +9T (IDs grandes)
✅ SMALLINT      -- -32K a +32K (trimestre, ano)
❌ NUMERIC       -- Se são inteiros puros
```

---

## CONSTRAINTS MAIS IMPORTANTES

```sql
-- Chave Primária (unicidade + não nulo)
PRIMARY KEY (coluna)

-- Chave Única (sem duplicatas)
UNIQUE (coluna)

-- Chave Estrangeira (integridade referencial)
FOREIGN KEY (coluna) REFERENCES tabela_ref(coluna_ref)

-- Não Nulo (obrigatório)
NOT NULL

-- Validação
CHECK (coluna >= 0)
CHECK (trimestre BETWEEN 1 AND 4)

-- Padrão
DEFAULT CURRENT_TIMESTAMP
DEFAULT 'N/A'
```

---

## VIEWS - QUANDO CRIAR

### ✅ Criar View Para:
- Agregações frequentes
- Simplificar queries complexas
- Melhorar legibilidade
- Camada de abstração

### ❌ NÃO criar View Para:
- Dados que mudam muito rapidamente
- Operações CRUD (INSERT/UPDATE/DELETE)
- Se são usadas raramente

### Exemplos no Projeto:
```sql
-- View 1: Agregação por operadora e período
vw_despesas_por_operadora_periodo

-- View 2: Comparativo por estado
vw_despesas_por_uf

-- View 3: Série temporal
vw_serie_temporal_despesas
```

---

## PERFORMANCE - DICAS RÁPIDAS

### ✅ Fazer:
```sql
-- Use índice em WHERE
SELECT * FROM despesas_consolidadas 
WHERE trimestre = 1 AND ano = 2025;  -- Rápido (índice em (trimestre, ano))

-- Use LIMIT em desenvolvimento
SELECT * FROM operadoras LIMIT 10;  -- Rápido

-- Agregue no BD, não na app
SELECT COUNT(*), SUM(valor) FROM despesas;  -- Rápido

-- Use EXPLAIN para investigar
EXPLAIN SELECT * FROM despesas WHERE trimestre = 1;
```

### ❌ Evitar:
```sql
-- Não use função em WHERE
SELECT * FROM despesas 
WHERE YEAR(data_criacao) = 2025;  -- Lento (sem índice)

-- Não use wildcards no início
SELECT * FROM operadoras 
WHERE razao_social LIKE '%JULHO%';  -- Lento

-- Não selecione colunas desnecessárias
SELECT * FROM despesas;  -- Lento (transferência desnecessária)

-- Não use sub-queries aninhadas
SELECT (SELECT COUNT(*) FROM despesas) as total;  -- Lento
```

---

## BACKUP E RESTAURAÇÃO

### MySQL

```bash
# Backup completo
mysqldump -u root -p despesas_operadoras > backup_completo.sql

# Backup de tabela específica
mysqldump -u root -p despesas_operadoras operadoras > backup_operadoras.sql

# Restaurar
mysql -u root -p despesas_operadoras < backup_completo.sql

# Backup com data
mysqldump -u root -p despesas_operadoras > backup_$(date +%Y%m%d).sql
```

### PostgreSQL

```bash
# Backup SQL
pg_dump -U app_saude despesas_saude > backup.sql

# Backup custom (melhor compressão)
pg_dump -U app_saude -Fc despesas_saude > backup.dump

# Restaurar SQL
psql -U app_saude despesas_saude < backup.sql

# Restaurar custom
pg_restore -U app_saude -d despesas_saude backup.dump

# Backup com data
pg_dump -U app_saude despesas_saude > backup_$(date +%Y%m%d).sql
```

---

## PERMISSÕES - USUÁRIO APLICAÇÃO

### MySQL

```sql
-- Criar usuário
CREATE USER 'app'@'localhost' IDENTIFIED BY 'senha';

-- Dar permissões
GRANT SELECT, INSERT, UPDATE ON despesas_operadoras.* TO 'app'@'localhost';

-- Sem DELETE (segurança)
REVOKE DELETE ON despesas_operadoras.* FROM 'app'@'localhost';

-- Verificar
SHOW GRANTS FOR 'app'@'localhost';
```

### PostgreSQL

```sql
-- Criar usuário
CREATE USER app WITH PASSWORD 'senha';

-- Dar permissões
GRANT CONNECT ON DATABASE despesas_saude TO app;
GRANT USAGE ON SCHEMA saude_operadoras TO app;
GRANT SELECT ON ALL TABLES IN SCHEMA saude_operadoras TO app;

-- Verificar
\du app
\dp saude_operadoras.*
```

---

## MONITORAMENTO

### MySQL

```sql
-- Ver conexões ativas
SHOW PROCESSLIST;

-- Ver variáveis importantes
SHOW VARIABLES LIKE '%slow%';
SHOW VARIABLES LIKE '%innodb%';

-- Ver status
SHOW STATUS LIKE 'Threads%';

-- Slow query log
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;
```

### PostgreSQL

```sql
-- Ver conexões ativas
SELECT * FROM pg_stat_activity;

-- Ver queries lentas
SELECT query, calls, total_time, mean_time 
FROM pg_stat_statements 
ORDER BY mean_time DESC LIMIT 10;

-- Ver tamanho das tabelas
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))
FROM pg_tables 
WHERE schemaname = 'saude_operadoras'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

---

## CHECKLIST DE SEGURANÇA

- [ ] Usuário app não tem DROP/DELETE em produção
- [ ] Senhas fortes (min 12 caracteres)
- [ ] Backup automático configurado
- [ ] Acesso remoto restrito a IPs conhecidos
- [ ] Logs de auditoria ativos
- [ ] Constraints de integridade implementadas
- [ ] Índices para queries críticas
- [ ] Timeout de conexão configurado
- [ ] Validação de entrada na aplicação
- [ ] SSL/TLS para conexões remotas

---

## LINKS ÚTEIS

### Documentação
- MySQL 8.0: https://dev.mysql.com/doc/refman/8.0/en/
- PostgreSQL 10: https://www.postgresql.org/docs/10/

### Ferramentas
- MySQL Workbench: https://www.mysql.com/products/workbench/
- pgAdmin: https://www.pgadmin.org/
- DBeaver: https://dbeaver.io/

### Cursos
- Mode SQL Tutorial: https://mode.com/sql-tutorial/
- Khan Academy SQL: https://www.khanacademy.org/

---

**Última atualização:** 29 de janeiro de 2025  
**Status:** ✅ Completo e Testado
