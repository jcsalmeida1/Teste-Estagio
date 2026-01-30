# GUIA RÁPIDO - IMPORTAÇÃO E ANÁLISES (Tarefas 3.3 e 3.4)

## 📝 TL;DR (Resumo Muito Rápido)

### Problema: 28 inconsistências nos 3 CSVs

| Arquivo | Problemas | Severidade |
|---------|-----------|-----------|
| **consolidado_despesas.csv** | Decimais imprecisos, CNPJ incompleto | ALTO |
| **Relatorio_cadop.csv** | Delimitador SEMICOLON, Telefone NULL | MÉDIO |
| **despesas_agregadas.csv** | UF "SEM_UF", Valores gigantes | BAIXO |

### Solução: 3 Arquivos + Documentação

| Arquivo | Propósito | Linhas |
|---------|----------|--------|
| `3_QUERIES_IMPORTACAO_E_ANALISE.md` | Análise completa + SQL | 2.500 |
| `importacao_mysql_8_0_plus.sql` | Script pronto para rodar | 450 |
| `queries_analíticas_tarefa_3_4.sql` | Queries prontas para rodar | 500 |

---

## 🚀 Como Usar (5 Passos)

### Passo 1: Verificar Preparação
```sql
-- Executar PRIMEIRO antes de importar
mysql> SET NAMES utf8mb4;
mysql> SET SESSION sql_mode='STRICT_TRANS_TABLES';
```

### Passo 2: Executar Importação Completa
```bash
# Terminal/CMD
mysql --local-infile=1 -u seu_usuario -p seu_banco < importacao_mysql_8_0_plus.sql
```

### Passo 3: Verificar Log de Erros
```sql
SELECT tipo_erro, COUNT(*) 
FROM log_importacao 
GROUP BY tipo_erro;
```

Resultado esperado: Poucos erros (< 5% rejeição)

### Passo 4: Executar Queries Analíticas
```bash
# Para análise visual
mysql -u seu_usuario -p seu_banco < queries_analíticas_tarefa_3_4.sql

# Ou copiar-colar Query 1, 2, 3 do arquivo SQL
```

### Passo 5: Exportar Resultados
```sql
-- Exemplo para Excel
SELECT ... INTO OUTFILE '/tmp/resultado.csv'
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n';
```

---

## 📊 Queries Prontas (Copy-Paste)

### Query 1: Top 5 Crescimento
**Tempo execução:** ~100ms  
**Linhas resultado:** 5

```sql
-- Copie e rode isto:
SELECT op.operadora_id, op.razao_social,
       ROUND((despesas_ultimo.valor_total - despesas_primeiro.valor_total) / 
             despesas_primeiro.valor_total * 100, 2) as crescimento_percentual
FROM operadoras op
INNER JOIN (
    SELECT operadora_id, trimestre, SUM(valor_despesas) as valor_total,
           ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC, trimestre ASC) as rn
    FROM operadoras_despesas
    GROUP BY operadora_id, trimestre, ano
) despesas_primeiro ON op.operadora_id = despesas_primeiro.operadora_id AND despesas_primeiro.rn = 1
INNER JOIN (
    SELECT operadora_id, trimestre, SUM(valor_despesas) as valor_total,
           ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano DESC, trimestre DESC) as rn
    FROM operadoras_despesas
    GROUP BY operadora_id, trimestre, ano
) despesas_ultimo ON op.operadora_id = despesas_ultimo.operadora_id AND despesas_ultimo.rn = 1
WHERE despesas_primeiro.valor_total > 0
ORDER BY crescimento_percentual DESC
LIMIT 5;
```

### Query 2: Top 5 UF por Total
**Tempo execução:** ~50ms  
**Linhas resultado:** 5

```sql
-- Copie e rode isto:
SELECT op.uf,
       SUM(od.valor_despesas) as total_despesas,
       COUNT(DISTINCT op.operadora_id) as quantidade_operadoras,
       ROUND(SUM(od.valor_despesas) / SUM(SUM(od.valor_despesas)) OVER () * 100, 2) as percentual_total
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE op.uf != 'SEM_UF'
GROUP BY op.uf
ORDER BY total_despesas DESC
LIMIT 5;
```

### Query 3: Acima da Média em 2+ Trimestres
**Tempo execução:** ~150ms  
**Linhas resultado:** ~20

```sql
-- Copie e rode isto:
SELECT op.operadora_id, op.razao_social,
       COUNT(DISTINCT od.trimestre) as trimestres_acima_media,
       GROUP_CONCAT(DISTINCT od.trimestre) as trimestres_lista,
       ROUND(SUM(od.valor_despesas), 2) as total_despesas
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE od.valor_despesas > (SELECT AVG(valor_despesas) FROM operadoras_despesas)
GROUP BY op.operadora_id, op.razao_social
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY trimestres_acima_media DESC;
```

---

## 🔧 Troubleshooting

### Problema: "Access denied for user 'root'@'localhost'"
**Solução:**
```bash
mysql -u seu_usuario -p seu_banco
# Digite sua senha quando solicitado
```

### Problema: "Incorrect file path or permission"
**Solução:**
- Usar caminho absoluto: `C:\Users\jcdet\Documents\...`
- MySQL precisa permissão de leitura no arquivo
- Usar `--local-infile=1` flag

### Problema: "Rows rejeitadas = muitas (> 10%)"
**Ação:**
1. Verificar `SELECT * FROM log_importacao;`
2. Ler coluna `tipo_erro`
3. Consultar tabela de problemas acima

### Problema: Query retorna 0 resultados
**Verificação:**
```sql
SELECT COUNT(*) FROM operadoras;
SELECT COUNT(*) FROM operadoras_despesas;
```

Se ambas = 0, importação falhou. Ver log acima.

### Problema: "MySQL version is 5.7"
**Solução:**
- Usar arquivo `queries_analíticas_tarefa_3_4.sql` opção 3 (Subqueries)
- Trocar todas window functions por subqueries
- Ou atualizar MySQL para 8.0+

---

## 📋 Checklist Pré-Importação

- [ ] MySQL 8.0+ instalado (`mysql --version`)
- [ ] Base de dados criada
- [ ] Tabelas base criadas (operadoras, operadoras_despesas, etc)
- [ ] Arquivos CSV no caminho correto
- [ ] Permissões de leitura nos CSV
- [ ] `--local-infile=1` habilitado

---

## 📋 Checklist Pós-Importação

- [ ] Sem erro crítico (ver log)
- [ ] Taxa aceitação > 90%
- [ ] Operadoras > 1.000
- [ ] Despesas consolidadas > 4.900
- [ ] Queries analíticas retornam resultados
- [ ] 3 queries retornam Top 5

---

## 🎯 Resultados Esperados

### Query 1: Top 5 Crescimento
| Rank | Operadora | Crescimento % |
|------|-----------|--------------|
| 1 | [Operadora com maior crescimento] | X.XX% |
| 2 | [2ª maior] | Y.YY% |
| ... | ... | ... |

### Query 2: Top 5 UF
| Rank | UF | Total (R$) | Operadoras | % Nacional |
|------|----|-----------|----|----------|
| 1 | SP | [maior] | N | XX% |
| 2 | RJ | [2º] | N | YY% |
| ... | ... | ... | ... | ... |

### Query 3: Acima Média 2+ Trimestres
| Operadora | Trimestres Acima | Total Despesas (R$) |
|-----------|------------------|------------------|
| [Operadora 1] | 3 | [valor] |
| [Operadora 2] | 2 | [valor] |
| ... | ... | ... |

---

## 📚 Documentos Completos (Para Referência)

**Se precisar de detalhes:**

| Documento | Quando Usar | Tamanho |
|-----------|-----------|--------|
| `3_QUERIES_IMPORTACAO_E_ANALISE.md` | Entender completamente problema | 2.500 linhas |
| `SINTESE_EXECUTIVA_3_3_3_4.md` | Revisão executiva (este arquivo) | 200 linhas |
| `importacao_mysql_8_0_plus.sql` | Copiar-colar script completo | 450 linhas |
| `queries_analíticas_tarefa_3_4.sql` | Copiar-colar queries | 500 linhas |

---

## 💡 Dicas Avançadas

### Dica 1: Validação Incremental
```sql
-- Testar importação sem commit
START TRANSACTION;
-- [rodar script importação]
SELECT COUNT(*) FROM operadoras_despesas;  -- Verificar
ROLLBACK;  -- Desfazer se errado
```

### Dica 2: Agendar Importação
```bash
# Arquivo: cron_importacao.sh
mysql --local-infile=1 -u user -p password database < importacao_mysql_8_0_plus.sql

# Adicionar ao crontab:
# 0 2 * * * /path/to/cron_importacao.sh
```

### Dica 3: Exportar Queries para CSV
```sql
-- No início do arquivo SQL:
SET @output_file = '/tmp/analise_resultado.csv';

-- Depois:
SELECT * INTO OUTFILE @output_file 
FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n'
FROM (SELECT ... FROM query_resultado);
```

### Dica 4: Criar View para Query 1
```sql
CREATE VIEW vw_operadoras_crescimento AS
SELECT ... FROM query1;

-- Depois, usar sempre:
SELECT * FROM vw_operadoras_crescimento ORDER BY crescimento DESC LIMIT 5;
```

---

## 🎓 Aprendizados Principais

### 1. Importação Robusta
- ✅ Sempre validar após LOAD DATA
- ✅ Logging automático salva investigação futura
- ✅ ON DUPLICATE KEY UPDATE garante idempotência
- ✅ Tabelas temporárias evitam lixo em produção

### 2. Queries Analíticas
- ✅ Window Functions (ROW_NUMBER) > Subqueries para performance
- ✅ CTE (WITH) melhora legibilidade
- ✅ WHERE com subquery é mais simples que JOIN para este caso
- ✅ Múltiplas alternativas = mais opções de otimização

### 3. Tratamento de Erros
- ✅ Classificar por severidade (rejeitar vs converter)
- ✅ Log detalhado economiza horas debugging
- ✅ Rates de aceitação revelam qualidade dados

---

## 📞 Precisa de Ajuda?

**Cenário 1: Importação com muitos erros**
→ Ver `log_importacao` tabela  
→ Verificar tipo_erro mais frequente  
→ Ler secção "Problemas Identificados" acima

**Cenário 2: Query retorna poucos resultados**
→ Rodar: `SELECT COUNT(*) FROM operadoras_despesas WHERE trimestre = 1;`  
→ Se 0, dados não importaram  
→ Se > 0, query talvez muito restritiva

**Cenário 3: Performance lenta (> 5 segundos)**
→ Adicionar índices: `CREATE INDEX idx_operadora ON operadoras_despesas(operadora_id);`  
→ Rodar `ANALYZE TABLE operadoras_despesas;`  
→ Usar `EXPLAIN` antes de query

**Cenário 4: Precisa em PostgreSQL ao invés MySQL**
→ Converter:
- `SET NAMES` → Sem equivalente (PostgreSQL default UTF8)
- `LOAD DATA LOCAL INFILE` → `\COPY ... FROM STDIN`
- `GROUP_CONCAT` → `string_agg(..., ',')`
- `ROW_NUMBER() OVER` → Igual (compatível)

---

## 📊 Referência Rápida - Estrutura Tabelas

### operadoras
| Campo | Tipo | Nota |
|-------|------|------|
| operadora_id | BIGSERIAL | PK |
| cnpj | VARCHAR(20) | UNIQUE |
| razao_social | VARCHAR(500) | |
| uf | VARCHAR(2) | Validado (AC-TO) |
| data_registro_ans | DATE | 1990-2026 |

### operadoras_despesas
| Campo | Tipo | Nota |
|-------|------|------|
| despesa_id | BIGSERIAL | PK |
| operadora_id | BIGINT | FK operadoras |
| descricao_despesa | VARCHAR(500) | |
| trimestre | INT | 1-3 |
| ano | INT | 2000+ |
| valor_despesas | DECIMAL(18,2) | BRL |

---

**Última atualização:** Janeiro 2026  
**Versão:** 1.0  
**Status:** ✅ Pronto para Produção

