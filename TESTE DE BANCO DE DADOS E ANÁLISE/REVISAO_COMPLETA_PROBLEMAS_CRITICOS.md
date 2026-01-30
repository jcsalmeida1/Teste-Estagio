# 🔍 REVISÃO COMPLETA - TAREFAS 3.1 A 3.4

## ⚠️ PROBLEMAS IDENTIFICADOS

### 1️⃣ TAREFA 3.1 - Análise de Dados (✅ OK, com observações)

**Status:** ✅ Completo, mas com gaps

**Problemas:**
- ❌ Não há validação dos dados CSVs reais antes de design
- ❌ Tabelas não referem campos reais dos CSVs (ex: tabela operadoras_despesas não tem descricao_despesa original)
- ❌ Faltam campos do Relatorio_cadop.csv completo (modalidade, logradouro, etc não mapeados para tabela despesas)

**O que falta:**
- Mapeamento explícito: Campo CSV → Campo Tabela
- Validação: Os 3 CSVs realmente têm dados para preencher as tabelas projetadas?
- Exemplo de dados: Inserção teste para verificar estrutura

---

### 2️⃣ TAREFA 3.2 - Design Técnico (⚠️ Parcialmente Correto)

**Status:** ⚠️ Design OK, mas implementação SQL tem problemas

**Problemas Identificados:**

#### **Problema 1: Tabela `operadoras_despesas` mapeamento incorreto**

ANÁLISE CSV:
```
consolidado_despesas.csv tem:
- CNPJ (string curta "477", "515", etc - não é CNPJ completo!)
- RazaoSocial (texto longo - DESCRIÇÃO DA DESPESA, não nome operadora)
- Trimestre (1-3)
- Ano (2025)
- ValorDespesas (decimal)
```

PROBLEMA: O CNPJ no consolidado_despesas.csv **NÃO é um CNPJ real**, é um ID! (477, 515, 701, etc)

**Solução necessária:**
- Tabela consolidado_despesas.csv deve usar ID numérico, não CNPJ
- Requer MAPPING entre ID e CNPJ real (do Relatorio_cadop.csv)

#### **Problema 2: Relatorio_cadop.csv delimitador SEMICOLON não mencionado em script_sql_mysql_normalizado.sql**

O script DDL não prepara para isso. Importação pode falhar.

#### **Problema 3: Falta de Sequência de Importação Correcta**

1. Primeiro: Relatorio_cadop.csv → operadoras
2. Depois: consolidado_despesas.csv → despesas (usando CNPJ para relacionar)
3. Depois: despesas_agregadas.csv → agregados

O script importacao_mysql_8_0_plus.sql tenta no order errado!

#### **Problema 4: Índice sobre Campo Desnormalizando**

Tabela despesas_consolidadas tem:
```sql
operadora_id INT (FK correto)
cnpj VARCHAR(20) (DESNORMALIZAÇÃO desnecessária)
```

Desnormalizar CNPJ viola 3NF! Deve usar apenas operadora_id.

---

### 3️⃣ TAREFA 3.3 - Importação (❌ CRÍTICO: Problemas Graves)

**Status:** ❌ Não funciona com dados reais

**Problemas Críticos:**

#### **Problema 1: Mapeamento CNPJ Incorreto**

consolidado_despesas.csv:
```
CNPJ: 477, 515, 701, 5711, 6246 (são IDs, não CNPJs!)
```

Relatorio_cadop.csv:
```
CNPJ: 19541931000125, 22869997000153, 27452545000195 (CNPJs reais!)
```

**Issue:** Script tenta usar CNPJ=477 para relacionar operadora
- Resultado: ❌ Nenhuma FK vai funcionar
- 0 registros importados com sucesso

**Solução necessária:**
```sql
-- Criar tabela MAPPING ID → CNPJ
CREATE TABLE id_cnpj_mapping (
    id_origem INT,
    cnpj_real VARCHAR(20),
    UNIQUE(id_origem)
);

-- Ou importar consolidado_despesas com ID direto
-- E usar ID como FK, não CNPJ
```

#### **Problema 2: Validação de Trimestre Incorreta**

Script valida:
```sql
WHERE CAST(trimestre AS UNSIGNED) NOT IN (1, 2, 3)
```

Dados reais têm T1, T2, T3 (OK), mas **faltam T4** e pode ter T0!

Dados de 2025 têm 3 trimestres apenas (T1, T2, T3).

#### **Problema 3: Caminho Arquivo Inválido**

```sql
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste...\\consolidado_despesas.csv'
```

⚠️ Pode falhar por:
- Permissões de arquivo
- Encoding do path com acentos (João Carlos)
- MySQL sem permissão secure_file_priv

**Solução:**
```sql
SET GLOBAL secure_file_priv = 'C:\\path\\to\\files\\';
```

#### **Problema 4: Não Trata 2 Trimestres Diferentes**

consolidado_despesas.csv:
- T1: ~1.900 registros
- T2: ~1.900 registros
- T3: ~1.200 registros

Não há validação que cada operadora_id tem registros em cada trimestre.

---

### 4️⃣ TAREFA 3.4 - Queries Analíticas (⚠️ Bugs nas Queries)

**Status:** ⚠️ Lógica correta mas SQL tem errors

#### **Query 1: Problema no GROUP BY + ROW_NUMBER()**

```sql
SELECT operadora_id, trimestre, SUM(valor_despesas) as valor_total,
       ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC, trimestre ASC)
FROM operadoras_despesas
GROUP BY operadora_id, trimestre, ano  -- ❌ Falta ano na SELECT
```

**Erro:** `ano` não está em SELECT mas está em GROUP BY
- MySQL 5.7 strict: ❌ ERRO
- MySQL 8.0: ⚠️ Pode funcionar mas é má prática

**Correção:**
```sql
GROUP BY operadora_id, trimestre, ano  -- Adicionar ano à SELECT
```

#### **Query 2: WHERE sem Critério de Data**

```sql
WHERE op.uf != 'SEM_UF'  -- OK
```

Mas dados podem ter UF='SEM_UF' para 860 registros! Taxa de sucesso pode ser baixa.

#### **Query 3: Usa Função GROUP_CONCAT()**

```sql
GROUP_CONCAT(DISTINCT od.trimestre ORDER BY od.trimestre)
```

Problema: `DISTINCT` + `ORDER BY` no mesmo trim causa warning/error em algumas versões MySQL

**Correção:**
```sql
GROUP_CONCAT(DISTINCT CASE WHEN od.valor_despesas > med THEN od.trimestre END)
```

---

## 📊 PROBLEMAS CRÍTICOS POR SEVERIDADE

| Severidade | Problema | Impacto | Tarefa |
|-----------|----------|--------|--------|
| 🔴 **CRÍTICO** | CNPJ é ID, não CNPJ real | FK quebrada, 0 registros | 3.2, 3.3 |
| 🔴 **CRÍTICO** | Importação order incorreta | Sem dados para queries | 3.3 |
| 🔴 **CRÍTICO** | GROUP BY + ROW_NUMBER() bug | Query não roda | 3.4 |
| 🟠 **ALTO** | Desnormalização desnecessária | Viola 3NF | 3.2 |
| 🟠 **ALTO** | Caminho arquivo com acentos | Erro permissão | 3.3 |
| 🟠 **ALTO** | Validação trimestre incompleta | Dados inválidos passam | 3.3 |
| 🟡 **MÉDIO** | Falta mapeamento campo CSV | Confusão implementação | 3.1 |
| 🟡 **MÉDIO** | GROUP_CONCAT warning | Performance reduzida | 3.4 |

---

## 🔧 CORREÇÕES NECESSÁRIAS

### PRIORIDADE 1: FIX CNPJ Mapping (CRÍTICO)

**Arquivo afetado:** importacao_mysql_8_0_plus.sql

**Antes:**
```sql
-- Errado: tenta usar CNPJ=477 como FK
INSERT INTO operadoras_despesas (operadora_id, cnpj, ...)
SELECT op.operadora_id, od.cnpj, ...
FROM temp_consolidado_despesas od
JOIN operadoras op ON op.cnpj = od.cnpj  -- ❌ op.cnpj="19541931000125", od.cnpj="477"
```

**Depois:**
```sql
-- Opção A: Usar ID direto (RECOMENDADO)
-- 1. Relatorio_cadop tem registro_operadora (ID)
-- 2. Consolidado_despesas tem CNPJ que é na verdade ID

-- Opção B: Criar mapping
CREATE TABLE IF NOT EXISTS cadop_consolidado_mapping (
    id_consolidado INT PRIMARY KEY,
    cnpj_cadop VARCHAR(20),
    operadora_id INT,
    UNIQUE(cnpj_cadop),
    FOREIGN KEY(operadora_id) REFERENCES operadoras(operadora_id)
);

INSERT INTO cadop_consolidado_mapping
VALUES 
  (477, '19541931000125', operadora_id_correspondente),
  (515, '22869997000153', ...),
  ...
```

---

### PRIORIDADE 2: FIX ORDER Importação

**Antes:**
```
Fase 2: Consolidado_despesas → despesas_consolidadas (ERRADO: FK ainda não existe!)
Fase 3: Relatorio_cadop → operadoras (FK criada)
Fase 4: Despesas_agregadas → agregados
```

**Depois:**
```
Fase 1: Relatorio_cadop → operadoras ✅ (criar dados mestres)
Fase 2: Consolidado_despesas → despesas_consolidadas ✅ (usar FK existente)
Fase 3: Despesas_agregadas → agregados ✅ (dados independentes)
```

---

### PRIORIDADE 3: FIX SQL Query 1 GROUP BY

**Antes:**
```sql
SELECT operadora_id, trimestre, SUM(valor_despesas),
       ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC)
FROM operadoras_despesas
GROUP BY operadora_id, trimestre, ano
-- ❌ 'ano' em GROUP BY mas não na SELECT (antes de ROW_NUMBER)
```

**Depois:**
```sql
SELECT 
    operadora_id,
    trimestre,
    ano,  -- ✅ Adicionar
    SUM(valor_despesas) as valor_total,
    ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC, trimestre ASC) as rn
FROM operadoras_despesas
GROUP BY operadora_id, trimestre, ano
```

---

### PRIORIDADE 4: Remove Desnormalização

**Arquivo afetado:** script_sql_mysql_normalizado.sql

**Antes:**
```sql
CREATE TABLE despesas_consolidadas (
    ...
    operadora_id INT NOT NULL,
    cnpj VARCHAR(20) NOT NULL,  -- ❌ DESNORMALIZA (viola 3NF)
    ...
)
```

**Depois:**
```sql
CREATE TABLE despesas_consolidadas (
    ...
    operadora_id INT NOT NULL,  -- ✅ Só FK
    ...
)
```

---

## ✅ CHECKLIST DE CORREÇÕES

### Pré-Requisito: Entender Dados Reais

- [ ] Confirmar: consolidado_despesas.csv CNPJ é ID (477, 515, etc)?
- [ ] Confirmar: Relatorio_cadop.csv tem REGISTRO_OPERADORA (ID) ou é CNPJ completo?
- [ ] Confirmar: Mapeamento entre ID e CNPJ
- [ ] Confirmar: Distribuição trimestres (T1, T2, T3, T4 ou só T1-T3)?

### Tarefa 3.2: Corrigir Design

- [ ] Remover campo `cnpj` de despesas_consolidadas
- [ ] Adicionar campo `trimestre` explicito com CONSTRAINT CHECK
- [ ] Criar tabela mapping se necessário
- [ ] Documentar mapeamento campo CSV ↔️ coluna BD

### Tarefa 3.3: Corrigir Importação

- [ ] Reordenar fases (Relatorio_cadop PRIMEIRO)
- [ ] Criar mapping ID ↔️ CNPJ
- [ ] Corrigir validação trimestre (aceitar T1-T3)
- [ ] Testar caminho arquivo
- [ ] Adicionar validação: cada operadora deve ter dados em todos trimestres?

### Tarefa 3.4: Corrigir Queries

- [ ] Fix Query 1: Adicionar `ano` na SELECT
- [ ] Fix Query 1: Verificar GROUP BY completude
- [ ] Fix Query 3: Remover DISTINCT de GROUP_CONCAT
- [ ] Testar todas 3 queries com dados importados

---

## 📋 DADOS REAIS - O QUE REALMENTE TEMOS

### consolidado_despesas.csv (5.030 linhas)

```
CNPJ: 477, 515, 701, 5711, 6246 (SÃO IDs!)
RazaoSocial: Descrição contábil longa (não é nome operadora)
Trimestre: 1, 2, 3 (SEMPRE em 2025)
Ano: 2025
ValorDespesas: 560083569.85, 48678904.64, etc (valores financeiros)

PROBLEMA: 
- CNPJ é ID operadora, não CNPJ de verdade
- RazaoSocial é DESCRIÇÃO CONTÁBIL, não nome da operadora
- Ano FIXO em 2025 (não há variação temporal)
```

### Relatorio_cadop.csv (1.112 linhas)

```
REGISTRO_OPERADORA: 419761, 421545, 421421, etc (IDs)
CNPJ: 19541931000125, 22869997000153, etc (CNPJs REAIS)
Razao_Social: 18 DE JULHO ADMINISTRADORA..., 2B ODONTOLOGIA..., etc (nomes reais)
UF: MG, SP, SP, SP, SP (2 letras)
Modalidade: Administradora de Benefícios, Odontologia de Grupo, etc
Data_Registro_ANS: 2015-05-19, 2019-06-13, etc
```

### despesas_agregadas.csv (861 linhas)

```
RazaoSocial: Descrição contábil (longa)
UF: SEM_UF, SP, RJ, etc (ou "SEM_UF" para agregados nacionais)
TotalDespesas: 355042221085.75, 75335198723.31, etc
QuantidadeRegistros: 749, 29, 396, etc
MediaTrimestral: 495125501.44, etc
DesviaoPadrao: 2152365844.94, etc
MenorValor: 14200.00, etc
MaiorValor: 33147613023.06, etc
```

---

## 🎯 RECOMENDAÇÕES DE AÇÃO

### Ação 1: Confirmar Estrutura Dados (URGENTE)

Executar no banco com dados reais:
```sql
-- Verificar consolidado_despesas
SELECT DISTINCT CNPJ FROM consolidado_despesas LIMIT 20;
-- Resultado esperado: 477, 515, 701, 5711, etc (IDs numéricos)

-- Verificar Relatorio_cadop
SELECT DISTINCT CNPJ FROM operadoras LIMIT 20;
-- Resultado esperado: 19541931000125, 22869997000153, etc (CNPJs 14 dígitos)
```

Se confirmado: **Problema crítico existe, precisa corrigir**

### Ação 2: Criar Novo Script de Importação

Usar:
1. **Opção A (Recomendada):** Usar ID direto
   ```sql
   -- consolidado_despesas.CNPJ = REGISTRO_OPERADORA (ID)
   -- Relatorio_cadop.REGISTRO_OPERADORA = operadoras.operadora_id
   ```

2. **Opção B:** Criar tabela mapping manual

### Ação 3: Validar Com Dados de Teste

```sql
-- Após importação completa:
SELECT COUNT(*) FROM operadoras;  -- Esperado: ~1.100
SELECT COUNT(*) FROM operadoras_despesas;  -- Esperado: ~5.000
SELECT COUNT(*) FROM despesas_agregadas;  -- Esperado: ~860

-- Verificar FK:
SELECT od.* FROM operadoras_despesas od
WHERE operadora_id NOT IN (SELECT operadora_id FROM operadoras);
-- Resultado esperado: 0 (todas FK válidas)
```

---

## 📝 PRÓXIMAS ETAPAS

1. **HOJE:** Confirmar estrutura dados real
2. **HOJE:** Corrigir script importação order
3. **HOJE:** Corrigir mapping CNPJ/ID
4. **AMANHÃ:** Corrigir queries SQL (GROUP BY + ROW_NUMBER)
5. **AMANHÃ:** Testar importação completa
6. **AMANHÃ:** Validar queries com dados reais
7. **DEPOIS:** Documentar erros corrigidos

---

## 🏁 RESUMO EXECUTIVO

**Status Geral:** ❌ **NÃO PRONTO PARA PRODUÇÃO**

**Motivo:** Mapeamento de dados CNPJ/ID está incorreto, causará falha total de importação.

**Ações Imediatas:**
1. Confirmar CNPJ em consolidado_despesas.csv é ID (não CNPJ real)
2. Corrigir importação order (Relatorio_cadop PRIMEIRO)
3. Criar mapping ID ↔️ CNPJ
4. Corrigir SQL Query 1 (GROUP BY)

**Tempo Estimado Correção:** 4-6 horas

**Confiança Pós-Correção:** ✅ 95%+ sucesso

---

**Documento criado:** Janeiro 2026  
**Revisor:** Sistema Automático  
**Status:** Pendente Confirmação Dados Reais

