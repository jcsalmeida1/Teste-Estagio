# ✅ CHECKLIST FINAL - VALIDAÇÃO E TESTES

## 📋 ANTES DE COMEÇAR

- [ ] MySQL 8.0+ instalado
- [ ] 3 arquivos CSV disponíveis
- [ ] 4 arquivos SQL preparados
- [ ] Diretório de trabalho criado
- [ ] Permissões de arquivo configuradas

---

## 🔧 FASE 1: PREPARAÇÃO DOS DADOS

### CSVs
- [ ] `consolidado_despesas.csv` existe no diretório
- [ ] `Relatorio_cadop.csv` existe no diretório
- [ ] `despesas_agregadas.csv` existe no diretório
- [ ] Todos os CSVs estão acessíveis (permissões OK)
- [ ] Nenhum CSV está aberto em outro programa

### SQL Scripts
- [ ] `script_sql_mysql_normalizado.sql` existe
- [ ] `importacao_mysql_8_0_CORRIGIDA.sql` existe
- [ ] `queries_analíticas_CORRIGIDAS.sql` existe
- [ ] Todos podem ser lidos (permissões OK)

### Documentação
- [ ] `REVISAO_COMPLETA_E_CORRECOES.md` lido
- [ ] `GUIA_IMPLEMENTACAO_PRATICA.md` disponível
- [ ] `RESUMO_EXECUTIVO.md` consultado

---

## 🗄️ FASE 2: CRIAÇÃO DO BANCO

```bash
mysql -u root -p < script_sql_mysql_normalizado.sql
```

### Validações Após Execução
- [ ] Comando executado sem erros
- [ ] Banco `despesas_saude` criado

### Verificar Tabelas Criadas
```bash
mysql -u root -p -e "SHOW TABLES FROM despesas_saude;"
```

- [ ] ✅ `operadoras` existe
- [ ] ✅ `despesas_consolidadas` existe
- [ ] ✅ `despesas_agregadas` existe
- [ ] ✅ `id_consolidado_mapping` existe

### Verificar Estrutura
```bash
mysql -u root -p -e "DESCRIBE despesas_saude.operadoras;"
mysql -u root -p -e "DESCRIBE despesas_saude.despesas_consolidadas;"
mysql -u root -p -e "DESCRIBE despesas_saude.despesas_agregadas;"
mysql -u root -p -e "DESCRIBE despesas_saude.id_consolidado_mapping;"
```

- [ ] ✅ `operadoras`: operadora_id, razao_social, cnpj, uf, data_registro
- [ ] ✅ `despesas_consolidadas`: id_despesa, operadora_id, trimestre, ano, valor_despesas
- [ ] ✅ `despesas_agregadas`: id_despesa_agg, descricao, trimestre, ano, valor
- [ ] ✅ `id_consolidado_mapping`: id_consolidado, operadora_id, cnpj_referencia

---

## 📥 FASE 3: IMPORTAÇÃO DE DADOS

```bash
mysql -u root -p despesas_saude < importacao_mysql_8_0_CORRIGIDA.sql
```

### Verificação Imediata
- [ ] Script executou sem erros
- [ ] Nenhuma exceção de FK gerada
- [ ] Nenhuma exceção de arquivo gerada

### Contar Registros Importados
```bash
mysql -u root -p -e "
SELECT 
  'operadoras' as tabela, COUNT(*) as total FROM despesas_saude.operadoras
UNION ALL
SELECT 
  'despesas_consolidadas', COUNT(*) FROM despesas_saude.despesas_consolidadas
UNION ALL
SELECT 
  'despesas_agregadas', COUNT(*) FROM despesas_saude.despesas_agregadas
UNION ALL
SELECT 
  'id_consolidado_mapping', COUNT(*) FROM despesas_saude.id_consolidado_mapping;
"
```

- [ ] ✅ operadoras: ~1.112 registros
- [ ] ✅ despesas_consolidadas: ~5.030 registros
- [ ] ✅ despesas_agregadas: ~861 registros
- [ ] ✅ id_consolidado_mapping: ~5.030 registros

**Valores Esperados:**
```
+------------------------+-------+
| tabela                 | total |
+------------------------+-------+
| operadoras             | 1112  |
| despesas_consolidadas  | 5030  |
| despesas_agregadas     |  861  |
| id_consolidado_mapping | 5030  |
+------------------------+-------+
```

---

## 🔍 FASE 4: VALIDAÇÃO DE INTEGRIDADE

### Foreign Keys Válidas
```bash
mysql -u root -p -e "
SELECT COUNT(*) as registros_FK_invalida
FROM despesas_saude.despesas_consolidadas dc
WHERE dc.operadora_id NOT IN (SELECT operadora_id FROM despesas_saude.operadoras);
"
```
- [ ] ✅ Resultado: 0 (zero - todas as FKs são válidas)

### Trimestres Válidos
```bash
mysql -u root -p -e "
SELECT DISTINCT trimestre FROM despesas_saude.despesas_consolidadas
ORDER BY trimestre;
"
```
- [ ] ✅ Resultado: 1, 2, 3 (apenas estes valores)

### Campos Obrigatórios Preenchidos
```bash
mysql -u root -p -e "
SELECT 
  'operadora_id' as campo, COUNT(*) as nulos
FROM despesas_saude.despesas_consolidadas WHERE operadora_id IS NULL
UNION ALL
SELECT 
  'trimestre', COUNT(*)
FROM despesas_saude.despesas_consolidadas WHERE trimestre IS NULL
UNION ALL
SELECT 
  'valor_despesas', COUNT(*)
FROM despesas_saude.despesas_consolidadas WHERE valor_despesas IS NULL;
"
```
- [ ] ✅ operadora_id: 0 nulos
- [ ] ✅ trimestre: 0 nulos
- [ ] ✅ valor_despesas: 0 nulos

### Campos de Operadoras
```bash
mysql -u root -p -e "
SELECT 
  'razao_social' as campo, COUNT(*) as nulos
FROM despesas_saude.operadoras WHERE razao_social IS NULL
UNION ALL
SELECT 
  'cnpj', COUNT(*)
FROM despesas_saude.operadoras WHERE cnpj IS NULL;
"
```
- [ ] ✅ razao_social: 0 ou poucos nulos
- [ ] ✅ cnpj: 0 ou poucos nulos

### Valores Numéricos Válidos
```bash
mysql -u root -p -e "
SELECT 
  COUNT(*) as valores_negativos
FROM despesas_saude.despesas_consolidadas
WHERE valor_despesas < 0;
"
```
- [ ] ⚠️ Resultado: > 0 É ESPERADO (são ajustes legítimos)
- [ ] ✅ Valores negativos não devem ser removidos

### Distribuição Trimestral
```bash
mysql -u root -p -e "
SELECT 
  trimestre, COUNT(*) as quantidade
FROM despesas_saude.despesas_consolidadas
GROUP BY trimestre
ORDER BY trimestre;
"
```
- [ ] ✅ Trimestre 1: ~1.600+ registros
- [ ] ✅ Trimestre 2: ~1.700+ registros
- [ ] ✅ Trimestre 3: ~1.700+ registros

---

## 📊 FASE 5: QUERIES ANALÍTICAS

```bash
mysql -u root -p despesas_saude < queries_analíticas_CORRIGIDAS.sql
```

### Verificação de Erros
- [ ] Nenhum erro SQL durante execução
- [ ] Nenhuma exceção de sintaxe
- [ ] Todas as queries retornam resultados

### Query 1 - Top 5 Crescimento
```bash
mysql -u root -p -e "
USE despesas_saude;
[COPIAR QUERY 1 DAQUI: queries_analíticas_CORRIGIDAS.sql linhas 1-50]
"
```
- [ ] ✅ Retorna 5-10 linhas
- [ ] ✅ Coluna operadora_id: valores INT
- [ ] ✅ Coluna razao_social: texto
- [ ] ✅ Coluna crescimento_percentual: números (% crescimento)
- [ ] ✅ Sem erro de sintaxe

### Query 2 - Distribuição UF
```bash
mysql -u root -p -e "
USE despesas_saude;
[COPIAR QUERY 2 DAQUI: queries_analíticas_CORRIGIDAS.sql linhas 70-130]
"
```
- [ ] ✅ Retorna múltiplas linhas (1 por UF)
- [ ] ✅ Coluna uf: valores válidos (SP, RJ, MG, etc.)
- [ ] ✅ Coluna ranking_uf: números 1-5
- [ ] ✅ Coluna total_despesas: valores numéricos
- [ ] ✅ Coluna percentual_nacional: percentuais somando ~100%

### Query 3 - Acima da Média
```bash
mysql -u root -p -e "
USE despesas_saude;
[COPIAR QUERY 3 DAQUI: queries_analíticas_CORRIGIDAS.sql linhas 150-210]
"
```
- [ ] ✅ Retorna múltiplas linhas
- [ ] ✅ Coluna operadora_id: valores INT
- [ ] ✅ Coluna razao_social: texto
- [ ] ✅ Coluna trimestres_acima_media: >= 2
- [ ] ✅ Coluna trimestres_acima: formato [1,2,3]
- [ ] ✅ Sem erro de sintaxe

### Bonus Queries (Opcional)
```bash
# Execute todas as query bonus
mysql -u root -p despesas_saude < queries_analíticas_CORRIGIDAS.sql 2>&1 | tee query_output.log
```
- [ ] ✅ Query 1B: Retorna resultados
- [ ] ✅ Query 2B: Retorna detalhes operadoras
- [ ] ✅ Query 3B: Alternativa CTE funciona
- [ ] ✅ Análise 1 (Volatilidade): Retorna top 10
- [ ] ✅ Análise 2 (Trimestral): Retorna comparações
- [ ] ✅ Análise 3 (Acima Média): Retorna operadoras

---

## 🧪 FASE 6: TESTES DE STRESS (OPCIONAL)

### Performance - Query Mais Pesada
```bash
mysql -u root -p -e "
SELECT SQL_CALC_FOUND_ROWS *
FROM despesas_saude.despesas_consolidadas
LIMIT 1000;
SELECT FOUND_ROWS();
" | time -p
```
- [ ] ✅ Executa em < 1 segundo

### Índices
```bash
mysql -u root -p -e "
SHOW INDEXES FROM despesas_saude.despesas_consolidadas;
"
```
- [ ] ✅ operadora_id tem índice
- [ ] ✅ Ou: criar manualmente se necessário performance
  ```sql
  CREATE INDEX idx_operadora_id ON despesas_consolidadas(operadora_id);
  ```

### Aggregações Grandes
```bash
mysql -u root -p -e "
SELECT 
  operadora_id,
  COUNT(*) as qtd,
  SUM(valor_despesas) as total,
  AVG(valor_despesas) as media
FROM despesas_saude.despesas_consolidadas
GROUP BY operadora_id
LIMIT 5;
"
```
- [ ] ✅ Executa em < 1 segundo
- [ ] ✅ Retorna ~1.000+ operadoras

---

## 💾 FASE 7: BACKUP

### Criar Backup Inicial
```bash
mysqldump -u root -p despesas_saude > backup_inicial_$(date +%Y%m%d_%H%M%S).sql
```
- [ ] ✅ Arquivo backup criado
- [ ] ✅ Tamanho > 1MB (confirmação de dados)

### Testar Restauração (em banco teste)
```bash
mysql -u root -p -e "CREATE DATABASE despesas_saude_teste;"
mysql -u root -p despesas_saude_teste < backup_inicial_20250115_120000.sql
mysql -u root -p -e "SELECT COUNT(*) FROM despesas_saude_teste.despesas_consolidadas;"
```
- [ ] ✅ Banco teste criado
- [ ] ✅ Dados restaurados corretamente
- [ ] ✅ Contagem coincide com original

---

## 📈 FASE 8: DOCUMENTAÇÃO DE RESULTADOS

### Capturar Saída das Queries
```bash
# Query 1 output
mysql -u root -p despesas_saude -e "[Query 1]" > query1_output.csv

# Query 2 output
mysql -u root -p despesas_saude -e "[Query 2]" > query2_output.csv

# Query 3 output
mysql -u root -p despesas_saude -e "[Query 3]" > query3_output.csv
```

### Documentar Insights
- [ ] Query 1: Identidade TOP 5 operadoras crescimento
- [ ] Query 2: UF com maior concentração de despesas
- [ ] Query 3: Operadoras mais consistentes acima da média

### Criar Relatório
- [ ] Incluir screenshots das queries
- [ ] Documentar contagens finais
- [ ] Listar insights principais
- [ ] Arquivo: `RELATORIO_RESULTADOS_FINAIS.md`

---

## ✨ FASE 9: OTIMIZAÇÕES (OPCIONAL)

### Índices Recomendados
```sql
CREATE INDEX idx_operadora_id ON despesas_consolidadas(operadora_id);
CREATE INDEX idx_trimestre ON despesas_consolidadas(trimestre);
CREATE INDEX idx_ano ON despesas_consolidadas(ano);
CREATE INDEX idx_operadora_trimestre_ano 
  ON despesas_consolidadas(operadora_id, trimestre, ano);
```
- [ ] ✅ Índices criados (se necessário)
- [ ] ✅ Queries executam mais rápido

### Compressão (Backup Comprimido)
```bash
mysqldump -u root -p despesas_saude | gzip > backup_comprimido.sql.gz
```
- [ ] ✅ Backup comprimido criado (reduz ~80% do tamanho)

---

## 🎉 FASE 10: ASSINATURA FINAL

### Todos os Testes Passaram?

- [ ] ✅ DDL criado com sucesso
- [ ] ✅ Dados importados corretamente (5.030+ registros)
- [ ] ✅ FKs validadas (0 inválidas)
- [ ] ✅ Trimestres validados (1, 2, 3 apenas)
- [ ] ✅ Todas as queries executam
- [ ] ✅ Queries retornam resultados esperados
- [ ] ✅ Backup funcionando
- [ ] ✅ Documentação completa

### ✅ APROVADO PARA PRODUÇÃO

```
Data: _______________
Responsável: _______________
Observações: _______________

Status Final: [ ] PRONTO [ ] NÃO PRONTO
```

---

## 🚨 PROBLEMAS ENCONTRADOS?

Se algo não passou:

1. **Consulte:** `GUIA_IMPLEMENTACAO_PRATICA.md` → Seção TROUBLESHOOTING
2. **Verifique:** Arquivo de log de erros MySQL
3. **Releia:** `REVISAO_COMPLETA_E_CORRECOES.md` → Seção FAQ
4. **Tente novamente:** Limpar dados e reimportar

---

## 📞 SUPORTE RÁPIDO

| Problema | Solução Rápida |
|----------|---|
| Tabela não existe | Execute `script_sql_mysql_normalizado.sql` novamente |
| Arquivo não encontrado | Verificar caminho dos CSVs no script importação |
| FK inválida | Reexecutar `importacao_mysql_8_0_CORRIGIDA.sql` |
| Query erro | Verificar sintaxe em `queries_analíticas_CORRIGIDAS.sql` |
| Memória insuficiente | Aumentar `max_allowed_packet` em MySQL config |

---

**Versão:** 1.0  
**Data:** 2025  
**Última Atualização:** [Data de hoje]  
✅ **Status: PRONTO PARA USAR**

