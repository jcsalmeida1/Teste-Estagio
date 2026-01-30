# GUIA PRÁTICO DE IMPLEMENTAÇÃO - Scripts SQL
## Despesas de Operadoras de Saúde

**Data:** 29 de janeiro de 2025  
**Versão:** 1.0

---

## ÍNDICE

1. [Preparação do Ambiente](#1-preparação-do-ambiente)
2. [Execução dos Scripts](#2-execução-dos-scripts)
3. [Carga de Dados](#3-carga-de-dados)
4. [Validação](#4-validação)
5. [Queries de Teste](#5-queries-de-teste)
6. [Troubleshooting](#6-troubleshooting)

---

## 1. Preparação do Ambiente

### 1.1 Para MySQL 8.0

#### Verificar Instalação
```bash
mysql --version
# Esperado: mysql Ver 8.0.x
```

#### Criar Usuário para Aplicação
```sql
-- Conectar como root
mysql -u root -p

-- Dentro do MySQL:
CREATE USER 'app_saude'@'localhost' IDENTIFIED BY 'SenhaSegura123!';

GRANT ALL PRIVILEGES ON despesas_operadoras.* TO 'app_saude'@'localhost';

FLUSH PRIVILEGES;

-- Verificar
SHOW GRANTS FOR 'app_saude'@'localhost';
```

#### Habilitar LOAD DATA LOCAL INFILE
```sql
-- Verificar se está habilitado
SHOW VARIABLES LIKE 'local_infile';

-- Se não estiver, habilitar
SET GLOBAL local_infile = 1;

-- Persistir (adicionar em my.cnf):
-- [mysqld]
-- local_infile=1
```

### 1.2 Para PostgreSQL 10.0+

#### Verificar Instalação
```bash
psql --version
# Esperado: psql (PostgreSQL) 10.0 ou superior
```

#### Criar Usuário para Aplicação
```bash
# Conectar como superuser (postgres)
psql -U postgres

-- Dentro do PostgreSQL:
CREATE USER app_saude WITH PASSWORD 'SenhaSegura123!';

ALTER USER app_saude CREATEDB;

CREATE DATABASE despesas_saude OWNER app_saude;

-- Conectar como app_saude e conceder privilégios
\c despesas_saude app_saude

GRANT USAGE ON SCHEMA saude_operadoras TO app_saude;
GRANT CREATE ON SCHEMA saude_operadoras TO app_saude;
```

---

## 2. Execução dos Scripts

### 2.1 MySQL 8.0

#### Opção A: Via Linha de Comando
```bash
# Executar script completo
mysql -u app_saude -p despesas_operadoras < script_sql_mysql_normalizado.sql

# Ou conectar interativamente
mysql -u app_saude -p
> USE despesas_operadoras;
> SOURCE script_sql_mysql_normalizado.sql;
```

#### Opção B: Via Client Gráfico
```
1. MySQL Workbench
   - Abrir File → Open SQL Script
   - Selecionar: script_sql_mysql_normalizado.sql
   - Clicar: ⚡ Execute (ou Ctrl+Shift+Enter)
   - Verificar output na aba "Query Results"

2. Dbeaver
   - File → New → SQL Script
   - Colar conteúdo do script
   - Right-click → Execute (F9)
   - Verificar aba "Script" para status
```

#### Validar Criação
```sql
SHOW DATABASES;
-- Deve aparecer: despesas_operadoras

USE despesas_operadoras;
SHOW TABLES;
-- Deve aparecer:
-- operadoras
-- despesas_consolidadas
-- despesas_agregadas
-- dimensao_tempo

DESC operadoras;
DESC despesas_consolidadas;
```

### 2.2 PostgreSQL 10.0+

#### Opção A: Via Linha de Comando
```bash
# Executar script completo
psql -U app_saude -d despesas_saude -f script_sql_postgresql_normalizado.sql

# Ou conectar interativamente
psql -U app_saude -d despesas_saude
> \i script_sql_postgresql_normalizado.sql
```

#### Opção B: Via Client Gráfico
```
1. pgAdmin 4
   - Conectar ao servidor
   - Abrir: Tools → Query Tool
   - Colar conteúdo do script
   - Clicar: ▶️ Execute (ou F5)
   - Verificar Output

2. DBeaver
   - File → New → SQL Script
   - Colar conteúdo do script
   - Right-click → Execute (F9)
```

#### Validar Criação
```sql
-- Conectar ao banco
psql -U app_saude -d despesas_saude

-- Listar schema
\dn
-- Deve aparecer: saude_operadoras (quando criado)

-- Listar tabelas
\dt saude_operadoras.*
-- Deve aparecer:
-- saude_operadoras.operadoras
-- saude_operadoras.despesas_consolidadas
-- saude_operadoras.despesas_agregadas
-- saude_operadoras.dimensao_tempo

-- Descrever tabela
\d saude_operadoras.operadoras
```

---

## 3. Carga de Dados

### 3.1 Estrutura dos Arquivos CSV

#### consolidado_despesas.csv
```
CNPJ,RazaoSocial,Trimestre,Ano,ValorDespesas
477,Provisão de...,1,2025,560083569.85
515,(-) Provisão...,1,2025,48678904.64
```

**Delimitador:** Vírgula (,)  
**Encoding:** UTF-8  
**Quoting:** Não tem aspas duplas

#### Relatorio_cadop.csv
```
REGISTRO_OPERADORA;CNPJ;Razao_Social;Nome_Fantasia;...
"419761";"19541931000125";"18 DE JULHO...";...
```

**Delimitador:** Ponto-e-vírgula (;)  
**Encoding:** UTF-8  
**Quoting:** Aspas duplas (")

#### despesas_agregadas.csv
```
RazaoSocial,UF,TotalDespesas,QuantidadeRegistros,...
EVENTOS INDENIZÁVEIS...,SEM_UF,355042221085.75,749,...
```

**Delimitador:** Vírgula (,)  
**Encoding:** UTF-8  
**Quoting:** Não tem aspas duplas

### 3.2 Carga em MySQL 8.0

#### Passo 1: Carregar Operadoras
```sql
USE despesas_operadoras;

-- Verificar path absoluto do arquivo
-- Importante: MySQL requer caminho completo

LOAD DATA LOCAL INFILE 'C:/Users/jcdet/Documents/Teste_(João Carlos dos Santos Almeida)/TESTE DE BANCO DE DADOS E ANÁLISE/Relatorio_cadop.csv'
INTO TABLE operadoras
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ';'
ENCLOSED BY '"'
LINES TERMINATED BY '\r\n'
IGNORE 1 ROWS
(
    @registro_id,
    cnpj,
    razao_social,
    nome_fantasia,
    modalidade,
    logradouro,
    numero,
    complemento,
    bairro,
    cidade,
    uf,
    cep,
    ddd,
    telefone,
    fax,
    email,
    representante,
    cargo_representante,
    regiao_comercializacao,
    data_registro_ans
);

-- Verificar carga
SELECT COUNT(*) FROM operadoras;
-- Esperado: ~1100
```

#### Passo 2: Carregar Despesas Consolidadas
```sql
-- Primeiro, desabilitar constraint temporariamente
ALTER TABLE despesas_consolidadas DISABLE KEYS;

-- Usar variáveis para mapear CNPJ → operadora_id
LOAD DATA LOCAL INFILE 'C:/Users/jcdet/Documents/Teste_(João Carlos dos Santos Almeida)/TESTE DE BANCO DE DADOS E ANÁLISE/consolidado_despesas.csv'
INTO TABLE despesas_consolidadas
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
LINES TERMINATED BY '\r\n'
IGNORE 1 ROWS
(
    @cnpj,
    @descricao,
    trimestre,
    ano,
    valor_despesas
)
SET 
    cnpj = @cnpj,
    descricao_despesa = @descricao,
    operadora_id = (SELECT operadora_id FROM operadoras WHERE cnpj = @cnpj);

-- Reabilitar keys
ALTER TABLE despesas_consolidadas ENABLE KEYS;

-- Verificar carga
SELECT COUNT(*) FROM despesas_consolidadas;
-- Esperado: ~5000

-- Verificar se houve NULLs em operadora_id (erro de CNPJ)
SELECT COUNT(*) FROM despesas_consolidadas WHERE operadora_id IS NULL;
-- Esperado: 0
```

#### Passo 3: Carregar Despesas Agregadas
```sql
LOAD DATA LOCAL INFILE 'C:/Users/jcdet/Documents/Teste_(João Carlos dos Santos Almeida)/TESTE DE BANCO DE DADOS E ANÁLISE/despesas_agregadas.csv'
INTO TABLE despesas_agregadas
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
LINES TERMINATED BY '\r\n'
IGNORE 1 ROWS
(
    razao_social,
    uf,
    total_despesas,
    quantidade_registros,
    media_trimestral,
    desvio_padrao,
    menor_valor,
    maior_valor
);

-- Verificar carga
SELECT COUNT(*) FROM despesas_agregadas;
-- Esperado: ~860
```

### 3.3 Carga em PostgreSQL 10.0+

#### Passo 1: Carregar Operadoras
```sql
\connect despesas_saude app_saude

-- Usar COPY (mais rápido que INSERT)
COPY saude_operadoras.operadoras (
    cnpj,
    razao_social,
    nome_fantasia,
    modalidade,
    logradouro,
    numero,
    complemento,
    bairro,
    cidade,
    uf,
    cep,
    ddd,
    telefone,
    fax,
    email,
    representante,
    cargo_representante,
    regiao_comercializacao,
    data_registro_ans
)
FROM '/absolute/path/Relatorio_cadop.csv'
WITH (FORMAT csv, DELIMITER ';', ENCODING 'UTF8', QUOTE '"', ESCAPE '"', HEADER);

-- Verificar carga
SELECT COUNT(*) FROM saude_operadoras.operadoras;
-- Esperado: ~1100
```

#### Passo 2: Carregar Despesas Consolidadas
```sql
-- Carregar com variáveis de set
\COPY saude_operadoras.despesas_consolidadas(cnpj, descricao_despesa, trimestre, ano, valor_despesas)
FROM '/absolute/path/consolidado_despesas.csv'
WITH (FORMAT csv, DELIMITER ',', ENCODING 'UTF8', HEADER);

-- Atualizar operadora_id após carga
UPDATE saude_operadoras.despesas_consolidadas dc
SET operadora_id = o.operadora_id
FROM saude_operadoras.operadoras o
WHERE dc.cnpj = o.cnpj;

-- Verificar
SELECT COUNT(*) FROM saude_operadoras.despesas_consolidadas;
-- Esperado: ~5000

-- Verificar NULLs
SELECT COUNT(*) FROM saude_operadoras.despesas_consolidadas WHERE operadora_id IS NULL;
-- Esperado: 0
```

#### Passo 3: Carregar Despesas Agregadas
```sql
\COPY saude_operadoras.despesas_agregadas(razao_social, uf, total_despesas, quantidade_registros, media_trimestral, desvio_padrao, menor_valor, maior_valor)
FROM '/absolute/path/despesas_agregadas.csv'
WITH (FORMAT csv, DELIMITER ',', ENCODING 'UTF8', HEADER);

-- Verificar
SELECT COUNT(*) FROM saude_operadoras.despesas_agregadas;
-- Esperado: ~860
```

---

## 4. Validação

### 4.1 Verificação de Integridade - MySQL

```sql
USE despesas_operadoras;

-- Teste 1: Operadoras sem despesas (podem existir legitimamente)
SELECT o.operadora_id, o.razao_social, COUNT(dc.despesa_id) as num_despesas
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.razao_social
HAVING COUNT(dc.despesa_id) = 0
LIMIT 10;

-- Teste 2: Despesas com CNPJ inválido
SELECT COUNT(*) FROM despesas_consolidadas 
WHERE operadora_id IS NULL OR cnpj NOT IN (SELECT cnpj FROM operadoras);

-- Teste 3: Trimestres inválidos (fora de 1-4)
SELECT COUNT(*) FROM despesas_consolidadas 
WHERE trimestre NOT IN (1,2,3,4);

-- Teste 4: Anos inválidos
SELECT COUNT(*) FROM despesas_consolidadas 
WHERE ano < 1900 OR ano > 2100;

-- Teste 5: Valores negativos
SELECT COUNT(*) FROM despesas_consolidadas 
WHERE valor_despesas < 0;

-- Teste 6: Total de dados
SELECT 'operadoras' as tabela, COUNT(*) as registros FROM operadoras
UNION ALL
SELECT 'despesas_consolidadas', COUNT(*) FROM despesas_consolidadas
UNION ALL
SELECT 'despesas_agregadas', COUNT(*) FROM despesas_agregadas;
```

### 4.2 Verificação de Integridade - PostgreSQL

```sql
SET search_path TO saude_operadoras, public;

-- Teste 1: Integridade referencial
SELECT COUNT(*) as despesas_sem_operadora
FROM despesas_consolidadas dc
WHERE NOT EXISTS (SELECT 1 FROM operadoras o WHERE o.operadora_id = dc.operadora_id);
-- Esperado: 0

-- Teste 2: Violações de constraint
SELECT * FROM despesas_consolidadas 
WHERE trimestre NOT BETWEEN 1 AND 4
   OR ano < 1900 OR ano > 2100
   OR valor_despesas < 0;
-- Esperado: 0 linhas

-- Teste 3: Duplicatas em chave única
SELECT operadora_id, descricao_despesa, trimestre, ano, COUNT(*)
FROM despesas_consolidadas
GROUP BY operadora_id, descricao_despesa, trimestre, ano
HAVING COUNT(*) > 1;
-- Esperado: 0 linhas

-- Teste 4: Resumo de dados
SELECT 'operadoras'::text as tabela, COUNT(*)::text as registros FROM operadoras
UNION ALL
SELECT 'despesas_consolidadas', COUNT(*) FROM despesas_consolidadas
UNION ALL
SELECT 'despesas_agregadas', COUNT(*) FROM despesas_agregadas;
```

---

## 5. Queries de Teste

### 5.1 Queries Básicas - MySQL

```sql
USE despesas_operadoras;

-- Query 1: Operadoras com maiores despesas (top 10)
SELECT 
    o.razao_social,
    o.uf,
    o.modalidade,
    SUM(dc.valor_despesas) as total_despesas,
    COUNT(dc.despesa_id) as num_registros,
    AVG(dc.valor_despesas) as media
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.razao_social, o.uf, o.modalidade
ORDER BY total_despesas DESC
LIMIT 10;

-- Query 2: Despesas por estado e período
SELECT 
    o.uf,
    dc.ano,
    dc.trimestre,
    SUM(dc.valor_despesas) as total_periodo,
    COUNT(DISTINCT o.operadora_id) as num_operadoras
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE o.uf IS NOT NULL AND o.uf != ''
GROUP BY o.uf, dc.ano, dc.trimestre
ORDER BY dc.ano DESC, dc.trimestre DESC, o.uf;

-- Query 3: Série temporal (crescimento por período)
SELECT 
    dc.ano,
    dc.trimestre,
    SUM(dc.valor_despesas) as total,
    COUNT(dc.despesa_id) as num_despesas,
    ROUND(AVG(dc.valor_despesas), 2) as media
FROM despesas_consolidadas dc
GROUP BY dc.ano, dc.trimestre
ORDER BY dc.ano, dc.trimestre;

-- Query 4: Operadoras por modalidade
SELECT 
    o.modalidade,
    COUNT(DISTINCT o.operadora_id) as num_operadoras,
    SUM(dc.valor_despesas) as total_despesas,
    AVG(dc.valor_despesas) as valor_medio
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.modalidade
ORDER BY total_despesas DESC;

-- Query 5: Despesas acima da média
SELECT 
    o.razao_social,
    dc.descricao_despesa,
    dc.trimestre,
    dc.ano,
    dc.valor_despesas,
    (SELECT AVG(valor_despesas) FROM despesas_consolidadas) as media_geral
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE dc.valor_despesas > (SELECT AVG(valor_despesas) FROM despesas_consolidadas)
ORDER BY dc.valor_despesas DESC
LIMIT 20;
```

### 5.2 Queries Básicas - PostgreSQL

```sql
SET search_path TO saude_operadoras, public;

-- Query 1: Operadoras com maiores despesas (top 10)
SELECT 
    o.razao_social,
    o.uf,
    o.modalidade,
    SUM(dc.valor_despesas)::NUMERIC(18,2) as total_despesas,
    COUNT(dc.despesa_id)::INT as num_registros,
    AVG(dc.valor_despesas)::NUMERIC(18,2) as media
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.razao_social, o.uf, o.modalidade
ORDER BY total_despesas DESC
LIMIT 10;

-- Query 2: Despesas por estado e período
SELECT 
    o.uf,
    dc.ano,
    dc.trimestre,
    SUM(dc.valor_despesas) as total_periodo,
    COUNT(DISTINCT o.operadora_id) as num_operadoras
FROM operadoras o
JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE o.uf IS NOT NULL AND o.uf != ''
GROUP BY o.uf, dc.ano, dc.trimestre
ORDER BY dc.ano DESC, dc.trimestre DESC, o.uf;

-- Query 3: Usar View para série temporal
SELECT * FROM vw_serie_temporal_despesas
ORDER BY ano DESC, trimestre DESC;

-- Query 4: Operadoras por modalidade
SELECT 
    o.modalidade,
    COUNT(DISTINCT o.operadora_id)::INT as num_operadoras,
    SUM(dc.valor_despesas) as total_despesas,
    AVG(dc.valor_despesas)::NUMERIC(18,2) as valor_medio
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.modalidade
ORDER BY total_despesas DESC;

-- Query 5: Usar Procedure para relatório
SELECT * FROM fn_relatorio_despesas_periodo(2025, 1);
```

---

## 6. Troubleshooting

### 6.1 Problemas Comuns - MySQL

#### Problema: "Access denied for user 'app_saude'"
```sql
-- Solução: Resetar permissões
GRANT ALL PRIVILEGES ON despesas_operadoras.* TO 'app_saude'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
```

#### Problema: "local_infile disabled"
```sql
-- Solução 1: Habilitar via CLI
mysql -u root -p --local-infile

-- Solução 2: Habilitar permanentemente (em my.cnf):
[mysqld]
local_infile=1

-- Solução 3: Usar arquivo temporário local
LOAD DATA INFILE '/tmp/arquivo.csv' INTO TABLE ...;
```

#### Problema: "Incorrect datetime value: '2015-05-19'"
```sql
-- Causa: Formato de data incompatível
-- Solução: Adicionar format ao LOAD DATA

LOAD DATA LOCAL INFILE '...'
INTO TABLE operadoras
...
(data_registro_ans);

-- Se persistir, usar STR_TO_DATE:
UPDATE operadoras SET data_registro_ans = STR_TO_DATE(data_registro_ans, '%Y-%m-%d')
WHERE data_registro_ans IS NOT NULL;
```

#### Problema: "Foreign key constraint fails"
```sql
-- Causa: CNPJ não existe em operadoras
-- Solução: Verificar dados

SELECT DISTINCT cnpj FROM despesas_consolidadas 
WHERE cnpj NOT IN (SELECT cnpj FROM operadoras);

-- Limpar ou atualizar dados:
DELETE FROM despesas_consolidadas 
WHERE cnpj NOT IN (SELECT cnpj FROM operadoras);
```

### 6.2 Problemas Comuns - PostgreSQL

#### Problema: "FATAL: role 'app_saude' does not exist"
```bash
# Solução: Criar usuario
sudo -u postgres psql
CREATE USER app_saude WITH PASSWORD 'senha';
GRANT ALL ON DATABASE despesas_saude TO app_saude;
```

#### Problema: "ERROR: copy: no such file or directory"
```sql
-- Causa: Caminho relativo em \COPY
-- Solução: Usar caminho absoluto
\COPY tabela FROM '/absolute/path/file.csv' WITH (...)

-- Ou verificar permissões:
ls -la /caminho/arquivo.csv
```

#### Problema: "ERROR: invalid input syntax for integer"
```sql
-- Causa: Dados inválidos durante carga
-- Solução: Validar CSV e corrigir

-- Ver qual linha causou erro:
\COPY operadoras FROM '/path/file.csv' WITH (...)
-- Mensagem mostra linha problemática

-- Carregar com validação:
BEGIN;
\COPY operadoras FROM '/path/file.csv' WITH (...);
ROLLBACK; -- Desfaz se houver erro
```

#### Problema: "ERROR: function does not exist"
```sql
-- Causa: Procedures não foram criadas
-- Solução: Verificar se script foi executado corretamente

\df saude_operadoras.*
-- Deve listar: sp_atualizar_operadora, sp_inserir_despesa, etc

-- Re-executar script:
\i script_sql_postgresql_normalizado.sql
```

### 6.3 Verificar Performance

```sql
-- MySQL
EXPLAIN SELECT * FROM despesas_consolidadas 
WHERE trimestre = 1 AND ano = 2025;
-- Procurar por "type: range" ou "index" (não "ALL")

-- PostgreSQL
EXPLAIN ANALYZE SELECT * FROM despesas_consolidadas 
WHERE trimestre = 1 AND ano = 2025;
-- Procurar por "Index Scan" (não "Seq Scan")
```

---

## Checklist Final

- [ ] Banco de dados criado
- [ ] Tabelas criadas
- [ ] Índices criados
- [ ] Operadoras carregadas (~1100 registros)
- [ ] Despesas consolidadas carregadas (~5000 registros)
- [ ] Despesas agregadas carregadas (~860 registros)
- [ ] Testes de integridade passando
- [ ] Queries básicas retornando dados
- [ ] Views funcionando
- [ ] Procedures funcionando
- [ ] Performance aceitável (<100ms para queries)

---

**Status:** ✅ Pronto para Implementação
