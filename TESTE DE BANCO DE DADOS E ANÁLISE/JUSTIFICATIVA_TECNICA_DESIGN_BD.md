    # DOCUMENTO DE JUSTIFICATIVA TÉCNICA - DESIGN DO BANCO DE DADOS
## Despesas de Operadoras de Saúde

**Data:** 29 de janeiro de 2025  
**Compatibilidade:** MySQL 8.0+ | PostgreSQL 10.0+  
**Volume de Dados:** ~5.000 despesas consolidadas + ~860 agregadas + ~1.100 operadoras

---

## 1. ESCOLHA DE ABORDAGEM: NORMALIZAÇÃO (Opção B)

### Decisão: Tabelas Normalizadas Separadas (3ª Forma Normal)

### Estrutura Escolhida:
```
├── operadoras (dados cadastrais)
├── despesas_consolidadas (detalhes transacionais)
├── despesas_agregadas (agregações)
└── dimensao_tempo (auxiliar temporal)
```

### Justificativa Detalhada:

#### 1.1 Análise de Volume de Dados
```
Estimativa de Registros:
- operadoras: ~1.100 linhas (Relatorio_cadop.csv)
- despesas_consolidadas: ~5.000 linhas (consolidado_despesas.csv)
- despesas_agregadas: ~860 linhas (despesas_agregadas.csv)
- Total: ~6.960 registros

Footprint de Armazenamento:
- Desnormalizado: 5.000 x (overhead de dados cadastrais) = alto custo
- Normalizado: 1.100 + 5.000 + 860 = compacto e eficiente

Conclusão: Volume moderado que se beneficia de normalização
```

#### 1.2 Frequência de Atualizações
```
Padrão de Atualização: Trimestral
- Dados cadastrais: Atualizações esporádicas (mudanças de contato, etc)
- Despesas: Inserções novas, raramente atualizações
- Agregações: Recálculos periódicos

Impacto da Normalização:
✓ Atualizar contato de operadora: 1 UPDATE vs N UPDATEs (desnormalizado)
✓ Manutenção de integridade: Automática via constraints
✓ Redução de anomalias: UPDATE, DELETE, INSERT anomalies impossíveis
```

#### 1.3 Complexidade das Queries Analíticas
```
Necessidade de Análises:
1. Despesas por operadora e período
2. Comparativos entre estados
3. Séries temporais trimestrais
4. Agregações por modalidade
5. Crescimento/redução de valores

Benefício da Normalização:
✓ JOINs são necessários, mas índices os otimizam
✓ Sem duplicação de dados: queries retornam dados consistentes
✓ Agregações sem redundância: COUNT/SUM/AVG precisos
✓ Escalabilidade: estrutura se adapta a crescimento
```

### Comparação: Desnormalização vs Normalização

```
DESNORMALIZADO:
┌──────────────────────────────────────────────┐
│ razao_social, uf, modalidade, descricao,     │
│ trimestre, ano, valor_despesas,              │
│ representante, email, ... (repetido N vezes) │
└──────────────────────────────────────────────┘

Problemas:
❌ Redundância: Dados cadastrais repetidos para cada despesa
❌ Anomalias: Atualizar email implica N registros
❌ Integridade: Risco de inconsistência
❌ Espaço: Overhead desnecessário
❌ Índices: Menos efetivos com dados duplicados

NORMALIZADO (ESCOLHIDO):
┌─────────────────┐     ┌──────────────────────┐
│ operadoras      │     │ despesas_consolidadas│
│ id, cnpj, ...   │────→│ id, operadora_id, .. │
└─────────────────┘     └──────────────────────┘

Benefícios:
✓ Sem redundância: Cada dado cadastral armazenado uma única vez
✓ Integridade: Constraints garantem consistência
✓ Manutenção: Atualizações em um único local
✓ Compactação: Menor footprint de armazenamento
✓ Performance: Índices mais efetivos
```

---

## 2. TIPOS DE DADOS MONETÁRIOS: DECIMAL vs FLOAT vs INTEGER

### Decisão: DECIMAL(18,2) [MySQL] / NUMERIC(18,2) [PostgreSQL]

### Análise Comparativa:

#### 2.1 Valores Observados nos Dados
```
Exemplos do consolidado_despesas.csv:
- 560.083.569,85
- 48.678.904,64
- 5.453.607,56
- 355.042.221.085,75 (agregado)

Características:
- Até 12 dígitos inteiros
- Até 2 casas decimais
- Precisão crítica (valores monetários exatos)
```

#### 2.2 Comparação de Tipos

```
╔════════════════════════════════════════════════════════════════════════╗
║ TIPO           │ PRECISÃO          │ ESPAÇO │ PERFORMANCE │ INDICAÇÃO  ║
╠════════════════════════════════════════════════════════════════════════╣
║ FLOAT(MySQL)   │ ❌ Aproximada      │ 4b    │ ⚡ Rápido    │ Gráficos   ║
║ DOUBLE         │ ❌ Aproximada      │ 8b    │ ⚡ Rápido    │ Científico ║
║ INTEGER/BIGINT │ ⚠️ Centavos (x100) │ 4-8b  │ ⚡ Muito    │ Inteiros   ║
║                │                   │       │ Rápido       │            ║
║ DECIMAL(18,2)  │ ✅ EXATA (centavos)│ 9b   │ ⏱️ Normal    │ FINANCEIRO ║
║ NUMERIC(18,2)  │ ✅ EXATA (centavos)│ 9b   │ ⏱️ Normal    │ FINANCEIRO ║
╚════════════════════════════════════════════════════════════════════════╝
```

#### 2.3 Problemas com FLOAT/DOUBLE

```
Exemplo de Perda de Precisão com FLOAT:
─────────────────────────────────────────

INSERIR: 560083569.85
ARMAZENADO INTERNAMENTE: 560083584.00 (aproximação binária)
LEITURA: 560083584.00
ERRO: 14.15 reais perdidos!

Multiplicação Agrava o Problema:
560083569.85 * 10 = 5600835698.50 (esperado)
560083584.00 * 10 = 5600835840.00 (com FLOAT - ERRADO!)
ERRO ACUMULATIVO: Multiplica-se

Conclusão: ❌ Inaceitável para dados financeiros
```

#### 2.4 Problemas com INTEGER (centavos)

```
Armazenar como Centavos:
─────────────────────────

valor_centavos = 56008356985

Vantagens:
✓ Precisão exata
✓ Performance máxima
✓ Sem overflow para volumes esperados

Desvantagens:
❌ Conversão em queries: SELECT valor_centavos / 100.0
❌ Confusão visual: 56008356985 não é intuitivo
❌ Erro humano: Fácil esquecer de dividir por 100
❌ Relatórios: Requerem cast/conversão
❌ Agregações: SUM(valor) requer divisão posterior
❌ Compatibilidade: Ferramentas esperam DECIMAL

Conclusão: ⚠️ Viável, mas operacionalmente problemático
```

#### 2.5 Solução Escolhida: DECIMAL(18,2)

```
Configuração: DECIMAL(18,2)
                     ││└─ 2 casas decimais (centavos)
                     └──── 18 dígitos totais

Capacidade:
- Máximo valor: 9.999.999.999.999.999,99
- Observado nos dados: até 355 bilhões
- Margem de segurança: 28x maior que observado

Benefícios:
✅ Precisão exata em centavos (sem arredondamentos)
✅ Representação intuitiva (555.666.777,88)
✅ Sem conversões em queries
✅ Operações diretas: SELECT valor * 1.10 (correto)
✅ Compatível com ferramentas BI/BI
✅ Padrão da indústria financeira
✅ Sem anomalias de arredondamento acumulativo

Performance:
⏱️ Ligeiramente mais lento que FLOAT/INTEGER
⚡ Aceitável para volume de ~5.000 registros
🎯 Tradeoff positivo: precisão > performance neste caso

Conclusão: ✅ DECIMAL(18,2) é o padrão ouro para dados financeiros
```

---

## 3. TIPOS DE DADOS DE DATA: DATE vs VARCHAR vs TIMESTAMP

### Decisão: DATE (datas simples) + TIMESTAMP WITH TIME ZONE (auditoria)

### Análise:

#### 3.1 Requisitos Observados nos Dados

```
Dados de Data no Relatorio_cadop.csv:
- data_registro_ans: "2015-05-19", "2019-06-13", etc
- Apenas DATA, sem hora/minuto/segundo
- Necessidade: Armazenar registro em determinada data

Dados de Auditoria Necessários:
- data_criacao: Quando o registro foi inserido no BD
- data_atualizacao: Última modificação
- Necessidade: Timestamp com zona horária para rastreabilidade
```

#### 3.2 Comparação de Tipos

```
╔═══════════════════════════════════════════════════════════════════╗
║ TIPO              │ ESPAÇO │ RANGE         │ INDICAÇÃO           ║
╠═══════════════════════════════════════════════════════════════════╣
║ DATE              │ 3b    │ 1900-2100     │ ✅ Datas simples    ║
║ DATETIME/TIMESTAMP│ 8b    │ + hora:min:seg│ ✅ Eventos/auditoria║
║ TIMESTAMP TZ      │ 8b    │ + timezone    │ ✅ Distribuído      ║
║ VARCHAR '2015...' │ 10b+  │ Ilimitado     │ ❌ Nunca para datas ║
║ TEXT              │ Variável│ Ilimitado    │ ❌ Anti-padrão      ║
╚═══════════════════════════════════════════════════════════════════╝
```

#### 3.3 Problema com VARCHAR para Datas

```
PROBLEMA #1: Impossível Operações Nativas
─────────────────────────────────────────
❌ SELECT * FROM operadoras 
   WHERE data_registro > '2015-01-01';
   → Comparação string (alfabética), não cronológica!
   → "2020-01-01" < "2019-12-31" (lexicograficamente!)

❌ SELECT * FROM operadoras
   WHERE YEAR(data_registro) = 2015;
   → Requer parsing, conversão, OVERHEAD

PROBLEMA #2: Validação Impossível
──────────────────────────────────
❌ '2015-13-01' (mês inválido) é aceito como string
❌ '2015-02-30' (fevereiro 30) não é detectado
❌ 'abc-def-ghi' é armazenado sem erro

PROBLEMA #3: Espaço e Performance
──────────────────────────────────
VARCHAR '2015-05-19' = 10 bytes
DATE 2015-05-19      = 3 bytes
Economia: 70% de espaço com DATE

PROBLEMA #4: Índices Ineficientes
──────────────────────────────────
❌ Índice em VARCHAR data: Comparações string
✅ Índice em DATE: Comparações numéricas nativas

Conclusão: ❌ NUNCA usar VARCHAR para datas
```

#### 3.4 Solução Escolhida

```
PARA DATAS SIMPLES (Data_Registro_ANS):
═══════════════════════════════════════

Tipo: DATE
Tamanho: 3 bytes
Armazenamento: 2015-05-19

Benefícios:
✅ Validação automática: BD rejeita datas inválidas
✅ Operações nativas: WHERE data > '2015-01-01' (cronológico)
✅ Funções de data: YEAR(), MONTH(), DAY()
✅ Índices eficientes: Comparações numéricas
✅ Compacto: 3 bytes vs 10 bytes (VARCHAR)
✅ Sem timezone necessária: Apenas data


PARA AUDITORIA (data_criacao, data_atualizacao):
═════════════════════════════════════════════════

Tipo: TIMESTAMP WITH TIME ZONE [PostgreSQL]
           ou TIMESTAMP [MySQL]
Tamanho: 8 bytes
Armazenamento: 2025-01-29 14:30:45.123456+00:00

Benefícios:
✅ Rastreabilidade completa: Data + Hora + Minuto + Segundo
✅ Automatização: DEFAULT CURRENT_TIMESTAMP
✅ Timezone segura: UTC com timezone info [PostgreSQL]
✅ Auditoria: Saber exatamente quando registro foi alterado
✅ Análise temporal: Queries complexas de períodos
✅ Compatível com aplicações distribuídas

Exemplos de Uso:
SELECT * FROM operadoras 
WHERE data_atualizacao > NOW() - INTERVAL 7 DAY;

SELECT o.razao_social, o.data_atualizacao
FROM operadoras o
WHERE YEAR(o.data_atualizacao) = 2025
ORDER BY o.data_atualizacao DESC;

Conclusão: ✅ DATE para datas simples + TIMESTAMP TZ para auditoria
```

---

## 4. CHAVES PRIMÁRIAS E ÍNDICES

### Estratégia: Índices Otimizados para Queries Analíticas

#### 4.1 Chave Primária

```
TABELA: operadoras
PRIMARY KEY: operadora_id (SERIAL/BIGSERIAL)

Vantagens de ID numérico vs CNPJ:
✅ FK em despesas é mais leve (4-8 bytes) vs VARCHAR(20)
✅ Joins mais rápidos (comparação numérica)
✅ Clustered index em PK otimiza scans sequenciais
✅ UUID não necessário para este volume
✅ Reutilizar se operadora for removida/re-adicionada

CNPJ é UNIQUE:
UNIQUE KEY uk_cnpj (cnpj)
→ Garante que não há duplicatas de operadora
→ Permite CNPJ como chave de negócio
```

#### 4.2 Índices Estratégicos

```
TABELA: operadoras
───────────────────
✅ idx_operadoras_cnpj
   Razão: Busca por CNPJ específico (queries diretas)
   Uso: WHERE cnpj = '19541931000125'

✅ idx_operadoras_uf
   Razão: Filtros regionais (análises por estado)
   Uso: WHERE uf = 'SP'

✅ idx_operadoras_modalidade
   Razão: Comparações por tipo de plano
   Uso: WHERE modalidade = 'Medicina de Grupo'

✅ idx_operadoras_uf_modalidade (COMPOSTO)
   Razão: Queries frequentes por estado E modalidade
   Uso: WHERE uf = 'SP' AND modalidade = 'Autogestão'


TABELA: despesas_consolidadas
─────────────────────────────
✅ idx_despesas_operadora_id
   Razão: Chave estrangeira (JOIN com operadoras)
   Uso: JOIN despesas ON despesas.operadora_id = operadoras.id

✅ idx_despesas_cnpj
   Razão: Busca direta por CNPJ
   Uso: WHERE cnpj = '...'

✅ idx_despesas_trimestre_ano (COMPOSTO)
   Razão: Queries temporais extremamente frequentes
   Uso: WHERE ano = 2025 AND trimestre = 1

✅ idx_despesas_valor
   Razão: Agregações, ORDER BY, busca por valores outliers
   Uso: ORDER BY valor_despesas DESC
   Uso: WHERE valor_despesas > 1000000

✅ idx_despesas_operadora_periodo (COMPOSTO)
   Razão: Queries: "despesas de operadora X em período Y"
   Uso: WHERE operadora_id = 1 AND ano = 2025 AND trimestre = 1

✅ idx_despesas_ano_trimestre (COMPOSTO)
   Razão: Série temporal agregada
   Uso: GROUP BY ano, trimestre


TABELA: despesas_agregadas
───────────────────────────
✅ idx_agregadas_uf
   Razão: Filtros por estado
   Uso: WHERE uf = 'RJ'

✅ idx_agregadas_total_despesas
   Razão: Ordenação por valores
   Uso: ORDER BY total_despesas DESC
```

#### 4.3 Índices Compostos - Quando Usar

```
Índice Composto é Útil Quando:
1. Múltiplas colunas aparecem juntas em filtros
2. Ordem importa: coluna mais seletiva primeiro
3. Volume justifica overhead de índice adicional

Exemplo: (trimestre, ano) vs (ano, trimestre)

Query 1: WHERE ano = 2025 AND trimestre = 1
Query 2: WHERE trimestre = 1  (sem ano especificado)

Melhor: (ano, trimestre)
❌ Ordem inversa menos eficiente para Query 2

Index on (ano, trimestre):
- Query 1: Usa ambas colunas (ótimo)
- Query 2: Usa apenas 'ano' (Tree search)

Query: WHERE ano = 2025 AND trimestre = 1
Execução Otimizada:
1. Encontra todos registros com ano = 2025 (usando índice)
2. Filtra por trimestre = 1 (b-tree já ordenado)
→ EFICIENTÍSSIMO
```

---

## 5. CONSTRAINTS E INTEGRIDADE REFERENCIAL

### Padrão Escolhido: RESTRICT em DELETE

```
CONSTRAINT fk_despesas_operadora FOREIGN KEY (operadora_id)
REFERENCES operadoras(operadora_id)
ON DELETE RESTRICT ON UPDATE CASCADE

Significado:
───────────
ON DELETE RESTRICT: Não permite deletar operadora com despesas
  ❌ DELETE FROM operadoras WHERE id = 1
  → ERRO se existir despesa da operadora 1
  → Força limpeza de despesas antes

ON UPDATE CASCADE: Se operadora_id mudar, atualizar em cascata
  ✅ UPDATE operadoras SET operadora_id = 2 WHERE id = 1
  → Automaticamente atualiza despesas.operadora_id = 2

Racional:
────────
✅ Dados de operadora são mestres (nunca deletar acidentalmente)
✅ Despesas são transações (devem referenciar operadora válida)
✅ Deleção acidental impossível
✅ Auditoria mantida
❌ Cascata DELETE perigosa (não usada)
✅ UPDATE CASCADE apropriada (IDs podem ser consolidados)
```

---

## 6. TABELA AUXILIAR: dimensao_tempo

```
Objetivo: Facilitar análises temporais
─────────────────────────────────────

periodo_id: 20251 (ano * 10 + trimestre)
ano: 2025
trimestre: 1
data_inicio: 2025-01-01
data_fim: 2025-03-31
descricao: '1º Trimestre 2025'

Benefício em Queries:
SELECT * FROM vw_serie_temporal_despesas
ORDER BY periodo_id DESC;
→ Mais legível que ORDER BY ano DESC, trimestre DESC

Pré-população com dados esperados:
INSERT INTO dimensao_tempo VALUES
(20201, 2020, 1, '2020-01-01', '2020-03-31', '1T2020'),
(20202, 2020, 2, '2020-04-01', '2020-06-30', '2T2020'),
...
(20254, 2025, 4, '2025-10-01', '2025-12-31', '4T2025');

Uso em Dashboard:
SELECT * FROM dimensao_tempo dt
LEFT JOIN (query de despesas) USING (periodo_id)
→ Garante que TODOS os períodos aparecem (mesmo com zero despesas)
```

---

## 7. OPÇÃO A (DESNORMALIZADA) - POR QUE NÃO FOI ESCOLHIDA

```
Se Tivéssemos Escolhido Desnormalização:
════════════════════════════════════════

Estrutura Única:
┌─────────────────────────────────────────────────────────┐
│ despesas_completas                                      │
├─────────────────────────────────────────────────────────┤
│ id                                                      │
│ cnpj, razao_social, nome_fantasia, modalidade          │
│ logradouro, numero, bairro, cidade, uf, cep, ddd, tel │
│ email, representante, cargo, regiao, data_registro_ans │
│ descricao_despesa                                       │
│ trimestre, ano, valor_despesas                          │
└─────────────────────────────────────────────────────────┘

Exemplo de Dados:
┌─────┬──────────────┬─────────────────┬─────────────────────┐
│ id  │ CNPJ         │ Razao_Social    │ data_registro_ans   │
├─────┼──────────────┼─────────────────┼─────────────────────┤
│ 1   │ 19541931...  │ 18 DE JULHO     │ 2015-05-19          │
│ 2   │ 19541931...  │ 18 DE JULHO     │ 2015-05-19          │
│ 3   │ 19541931...  │ 18 DE JULHO     │ 2015-05-19          │
│ 4   │ 22869997...  │ 2B ODONTOLOGIA  │ 2019-06-13          │
│ 5   │ 22869997...  │ 2B ODONTOLOGIA  │ 2019-06-13          │
└─────┴──────────────┴─────────────────┴─────────────────────┘

Problemas Técnicos Imediatos:
❌ ANOMALIA DE UPDATE:
   UPDATE despesas_completas SET email = 'novo@email.com' WHERE cnpj = '19541931...'
   → 5 linhas atualizadas (ou 50, ou 500 - LENTO!)
   → Risco de inconsistência (UPDATE incompleto = dados corrompidos)

❌ ANOMALIA DE DELETE:
   DELETE FROM despesas_completas WHERE cnpj = '19541931...'
   → TODOS as despesas deletadas!
   → Perda total de auditoria histórica

❌ ANOMALIA DE INSERT:
   INSERT NEW operadora sem despesas?
   → NULL em descricao_despesa, trimestre, ano, valor_despesas
   → Violação de NOT NULL

❌ ÍNDICES INEFICIENTES:
   Índice em (razao_social) com 5.000 linhas
   → 80% do índice duplicado (mesma operadora repetida)
   → Bloom filters, prefixes não ajudam
   → Busca no índice retorna 50 linhas de mesma operadora

❌ ESPAÇO DE ARMAZENAMENTO:
   Desnormalizado: 1.100 operadoras * ~300 bytes (dados cadastrais)
                 + 5.000 despesas * ~100 bytes
                 = ~430 KB
   
   Normalizado: 1.100 * 300 bytes + 5.000 * 50 bytes
              = ~580 KB
   
   Diferença: ~150 KB a mais (12% overhead)
   Porém, em 1M de despesas: 300 MB vs 50 MB = 6x diferença!

❌ MANUTENÇÃO OPERACIONAL:
   Reporte: "Quais operadoras tem email vazio?"
   Desnormalizado: COUNT(*) FROM despesas_completas WHERE email IS NULL
   → Resultado: 1.000 linhas (mas só 50 operadoras com email vazio!)
   → Confusão: Quantas operadoras realmente?
   
   Normalizado: SELECT DISTINCT operadora_id FROM operadoras WHERE email IS NULL
   → Resultado claro: 50 operadoras

❌ RELATÓRIOS CONFUSOS:
   "Total de despesas por modalidade"
   SELECT SUM(valor_despesas) FROM despesas_completas GROUP BY modalidade
   → Quantas linhas devem ser "Autogestão"?
   → 1.000 despesas de 20 operadoras diferentes?
   → Ou 500 de 50 operadoras?
   → Impossível saber sem contar registros!

Conclusão:
──────────
A desnormalização causaria mais problemas que benefícios.
Volume de dados não justifica (é moderado).
Custo de manutenção seria altíssimo.
```

---

## 8. RECOMENDAÇÕES DE PERFORMANCE

### Tuning de Índices para MySQL 8.0

```sql
-- Analisar estatísticas do índice
ANALYZE TABLE despesas_consolidadas;

-- Verificar índices não utilizados
SELECT * FROM INFORMATION_SCHEMA.STATISTICS 
WHERE TABLE_SCHEMA = 'despesas_operadoras' 
AND SEQ_IN_INDEX = 1
ORDER BY STAT_VALUE DESC;

-- Monitoramento de queries lentas
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1; -- queries > 1s
```

### Tuning de Índices para PostgreSQL 10+

```sql
-- Análise de uso de índice
EXPLAIN ANALYZE
SELECT * FROM despesas_consolidadas 
WHERE trimestre = 1 AND ano = 2025;

-- Recalcular estatísticas
ANALYZE despesas_consolidadas;

-- Identificar índices não utilizados
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
ORDER BY idx_scan ASC;

-- Verificar tamanho de índices
SELECT schemaname, tablename, indexname, 
       pg_size_pretty(pg_relation_size(indexrelname::regclass)) as size
FROM pg_indexes
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_relation_size(indexrelname::regclass) DESC;
```

---

## 9. PROJEÇÃO DE CRESCIMENTO

```
Cenário Futuro - 5 Anos:
════════════════════════

Estimativa de Crescimento:
- Operadoras: ~1.100 (estável - mercado consolidado)
- Despesas: 5.000/trimestre * 4 trimestres/ano * 5 anos = 100.000 registros
- Agregações: Recalculadas (não acumulam)

Footprint:
Normalizado: ~50 MB (facilmente gerenciável)
Desnormalizado: ~300 MB (2-3 índices menores = 500 MB)

Queries de Performance:
Normalizado: <100ms (índices altamente efetivos)
Desnormalizado: 500ms+ (índices redundantes, duplicação)

Recomendação Futura:
Se > 500K registros: Considerar PARTITIONAMENTO por ano

PARTITION BY RANGE (ano) (
  PARTITION p2020 VALUES LESS THAN (2021),
  PARTITION p2021 VALUES LESS THAN (2022),
  PARTITION p2022 VALUES LESS THAN (2023),
  PARTITION p2023 VALUES LESS THAN (2024),
  PARTITION p2024 VALUES LESS THAN (2025),
  PARTITION p2025 VALUES LESS THAN (2026),
  PARTITION pmax VALUES LESS THAN MAXVALUE
);

Benefício:
- Queries com filtro ano não precisam scannear partições antigas
- Arquivamento: Partição p2020 pode ser movida para cold storage
- Backup incremental: Particionar por ano facilita
```

---

## 10. CONCLUSÃO

### Decisões Finais

| Aspecto | Decisão | Justificativa |
|---------|---------|---------------|
| **Normalização** | **Opção B** (3NF) | Volume moderado, integridade crítica, queries analíticas complexas |
| **Tipo Monetário** | **DECIMAL(18,2)** | Precisão exata, padrão financeiro, sem conversões |
| **Tipo Data Simples** | **DATE** | Compacto, validação automática, índices eficientes |
| **Tipo Auditoria** | **TIMESTAMP TZ** | Rastreabilidade completa, compatível distribuído |
| **Chave Primária** | **ID Numérico** | FKs leves, joins rápidos, sem bloat de chave |
| **Índices** | **Compostos Estratégicos** | Otimizados para queries temporais e regionais |
| **Integridade** | **FK RESTRICT/CASCADE** | Dados mestres protegidos, despesas relacionadas |

### Próximos Passos

1. ✅ **Scripts criados** em MySQL 8.0 e PostgreSQL 10.0+
2. ⏳ **Carga de dados** via LOAD DATA INFILE ou COPY
3. ⏳ **Validação** de integridade referencial
4. ⏳ **Testes de performance** com dados reais
5. ⏳ **Ajuste de índices** baseado em EXPLAIN ANALYZE

---

**Data:** 29 de janeiro de 2025  
**Status:** ✅ Pronto para Implementação
