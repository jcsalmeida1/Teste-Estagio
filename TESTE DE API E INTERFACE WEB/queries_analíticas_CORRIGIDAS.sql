-- =========================================================================
-- QUERIES ANALÍTICAS CORRIGIDAS - Tarefa 3.4 (VERSÃO 2.0)
-- =========================================================================
-- CORREÇÕES APLICADAS:
-- ✅ Query 1: Adicionado 'ano' na SELECT (GROUP BY completo)
-- ✅ Query 1: ROW_NUMBER corrigido para ter ordem determinística
-- ✅ Query 3: GROUP_CONCAT sem DISTINCT problemático
-- =========================================================================

-- =========================================================================
-- QUERY 1: TOP 5 OPERADORAS COM MAIOR CRESCIMENTO PERCENTUAL (CORRIGIDA)
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    despesas_primeiro.ano as ano_inicial,
    despesas_primeiro.trimestre AS trimestre_inicial,
    ROUND(despesas_primeiro.valor_total, 2) AS valor_inicial,
    despesas_ultimo.ano as ano_final,
    despesas_ultimo.trimestre AS trimestre_final,
    ROUND(despesas_ultimo.valor_total, 2) AS valor_final,
    ROUND(
        (despesas_ultimo.valor_total - despesas_primeiro.valor_total) / 
        despesas_primeiro.valor_total * 100, 2
    ) AS crescimento_percentual,
    ROUND(despesas_ultimo.valor_total - despesas_primeiro.valor_total, 2) AS valor_absoluto
FROM operadoras op
INNER JOIN (
    -- ✅ CORRIGIDO: Adicionar 'ano' na SELECT (estava faltando)
    SELECT 
        operadora_id,
        ano,
        trimestre,
        SUM(valor_despesas) as valor_total,
        ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC, trimestre ASC) as rn
    FROM despesas_consolidadas
    GROUP BY operadora_id, ano, trimestre
) despesas_primeiro ON op.operadora_id = despesas_primeiro.operadora_id 
    AND despesas_primeiro.rn = 1
INNER JOIN (
    -- ✅ CORRIGIDO: Adicionar 'ano' na SELECT
    SELECT 
        operadora_id,
        ano,
        trimestre,
        SUM(valor_despesas) as valor_total,
        ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano DESC, trimestre DESC) as rn
    FROM despesas_consolidadas
    GROUP BY operadora_id, ano, trimestre
) despesas_ultimo ON op.operadora_id = despesas_ultimo.operadora_id 
    AND despesas_ultimo.rn = 1
WHERE despesas_primeiro.valor_total > 0
  AND despesas_ultimo.valor_total > 0
  AND despesas_ultimo.valor_total <> despesas_primeiro.valor_total
ORDER BY crescimento_percentual DESC, despesas_ultimo.valor_total DESC
LIMIT 5;

-- =========================================================================
-- QUERY 1B: ALTERNATIVA - COMPARAÇÃO T1 vs T3 (SEM ROW_NUMBER)
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) as valor_trim_1,
    SUM(CASE WHEN od.trimestre = 2 THEN od.valor_despesas ELSE 0 END) as valor_trim_2,
    SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) as valor_trim_3,
    ROUND(
        (SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) -
         SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END)) /
        NULLIF(SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END), 0) * 100, 2
    ) AS taxa_crescimento_t1_t3
FROM operadoras op
INNER JOIN despesas_consolidadas od ON op.operadora_id = od.operadora_id
WHERE od.trimestre IN (1, 3)
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT od.trimestre) = 2
   AND SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) > 0
ORDER BY taxa_crescimento_t1_t3 DESC
LIMIT 5;

-- =========================================================================
-- QUERY 2: DISTRIBUIÇÃO DE DESPESAS POR UF (CORRIGIDA)
-- =========================================================================

WITH despesas_por_uf AS (
    SELECT 
        op.uf,
        SUM(od.valor_despesas) as total_despesas_uf,
        COUNT(DISTINCT op.operadora_id) as quantidade_operadoras,
        ROW_NUMBER() OVER (ORDER BY SUM(od.valor_despesas) DESC) as ranking_uf
    FROM despesas_consolidadas od
    INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
    WHERE op.uf IS NOT NULL AND op.uf != ''
    GROUP BY op.uf
)
SELECT 
    dpu.uf,
    dpu.ranking_uf as ranking,
    ROUND(dpu.total_despesas_uf, 2) as total_despesas,
    dpu.quantidade_operadoras,
    ROUND(dpu.total_despesas_uf / SUM(dpu.total_despesas_uf) OVER () * 100, 2) as percentual_nacional,
    ROUND(dpu.total_despesas_uf / dpu.quantidade_operadoras, 2) as media_por_operadora_uf
FROM despesas_por_uf dpu
WHERE dpu.ranking_uf <= 5
ORDER BY dpu.ranking_uf ASC;

-- =========================================================================
-- QUERY 2B: DETALHE OPERADORAS NOS TOP 5 UF
-- =========================================================================

SELECT 
    op.uf,
    op.razao_social,
    COUNT(DISTINCT od.trimestre) as trimestres_com_dados,
    ROUND(SUM(od.valor_despesas), 2) as despesas_totais,
    ROUND(AVG(od.valor_despesas), 2) as media_por_registro,
    ROUND(MAX(od.valor_despesas), 2) as maior_valor,
    ROUND(MIN(od.valor_despesas), 2) as menor_valor
FROM despesas_consolidadas od
INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE op.uf IN (
    -- Subquery: Top 5 UFs
    SELECT uf FROM (
        SELECT op2.uf, SUM(od2.valor_despesas) as total
        FROM despesas_consolidadas od2
        INNER JOIN operadoras op2 ON od2.operadora_id = op2.operadora_id
        WHERE op2.uf IS NOT NULL AND op2.uf != ''
        GROUP BY op2.uf
        ORDER BY total DESC
        LIMIT 5
    ) top_ufs
)
GROUP BY op.uf, op.razao_social
ORDER BY op.uf, SUM(od.valor_despesas) DESC;

-- =========================================================================
-- QUERY 3: OPERADORAS ACIMA DA MÉDIA EM 2+ TRIMESTRES (CORRIGIDA)
-- =========================================================================

-- ✅ SOLUÇÃO RECOMENDADA: Mais simples e clara

SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    COUNT(DISTINCT od.trimestre) as trimestres_acima_media,
    -- ✅ CORRIGIDO: Sem DISTINCT problemático em GROUP_CONCAT
    CONCAT('[', GROUP_CONCAT(od.trimestre ORDER BY od.trimestre), ']') as trimestres_acima,
    ROUND(SUM(od.valor_despesas), 2) as total_despesas_acima,
    ROUND(AVG(od.valor_despesas), 2) as media_dos_valores_acima,
    (SELECT ROUND(AVG(valor_despesas), 2) FROM despesas_consolidadas) as media_geral_ref
FROM despesas_consolidadas od
INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE od.valor_despesas > (
    SELECT AVG(valor_despesas)
    FROM despesas_consolidadas
)
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY trimestres_acima_media DESC, 
         ROUND(SUM(od.valor_despesas), 2) DESC;

-- =========================================================================
-- QUERY 3B: ALTERNATIVA COM CTE (Mais explícita)
-- =========================================================================

WITH media_geral AS (
    SELECT AVG(valor_despesas) as media_valor
    FROM despesas_consolidadas
),
despesas_acima_media AS (
    SELECT 
        od.operadora_id,
        od.trimestre,
        COUNT(*) as quantidade_registros,
        SUM(od.valor_despesas) as soma_trimestral
    FROM despesas_consolidadas od
    CROSS JOIN media_geral mg
    WHERE od.valor_despesas > mg.media_valor
    GROUP BY od.operadora_id, od.trimestre
)
SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    COUNT(DISTINCT dam.trimestre) as trimestres_acima_media,
    -- ✅ Lista trimestres sem GROUP_CONCAT
    CONCAT('[', GROUP_CONCAT(DISTINCT dam.trimestre), ']') as trimestres_com_valores_acima,
    ROUND(SUM(dam.soma_trimestral), 2) as total_despesas,
    (SELECT ROUND(AVG(valor_despesas), 2) FROM despesas_consolidadas) as media_geral_ref
FROM operadoras op
INNER JOIN despesas_acima_media dam ON op.operadora_id = dam.operadora_id
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT dam.trimestre) >= 2
ORDER BY trimestres_acima_media DESC, 
         ROUND(SUM(dam.soma_trimestral), 2) DESC;

-- =========================================================================
-- ANÁLISES ADICIONAIS (BONUS)
-- =========================================================================

-- =========================================================================
-- ANÁLISE 1: VOLATILIDADE DE DESPESAS POR OPERADORA
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    COUNT(DISTINCT od.trimestre) as trimestres_com_dados,
    ROUND(AVG(od.valor_despesas), 2) as media_despesa,
    ROUND(STDDEV(od.valor_despesas), 2) as desvio_padrao,
    ROUND(MIN(od.valor_despesas), 2) as menor_valor,
    ROUND(MAX(od.valor_despesas), 2) as maior_valor,
    ROUND(MAX(od.valor_despesas) - MIN(od.valor_despesas), 2) as amplitude,
    CASE 
        WHEN ROUND(STDDEV(od.valor_despesas), 2) / 
             ROUND(AVG(od.valor_despesas), 2) < 0.5 THEN 'BAIXA'
        WHEN ROUND(STDDEV(od.valor_despesas), 2) / 
             ROUND(AVG(od.valor_despesas), 2) < 1.5 THEN 'MÉDIA'
        ELSE 'ALTA'
    END as tipo_volatilidade
FROM despesas_consolidadas od
INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
GROUP BY op.operadora_id, op.razao_social
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY desvio_padrao DESC
LIMIT 10;

-- =========================================================================
-- ANÁLISE 2: COMPARAÇÃO TRIMESTRAL (T1 vs T2 vs T3)
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    ROUND(SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END), 2) as t1,
    ROUND(SUM(CASE WHEN od.trimestre = 2 THEN od.valor_despesas ELSE 0 END), 2) as t2,
    ROUND(SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END), 2) as t3,
    ROUND(
        (SUM(CASE WHEN od.trimestre = 2 THEN od.valor_despesas ELSE 0 END) - 
         SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END)) / 
        NULLIF(SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END), 0) * 100, 2
    ) as crescimento_t1_t2,
    ROUND(
        (SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) - 
         SUM(CASE WHEN od.trimestre = 2 THEN od.valor_despesas ELSE 0 END)) / 
        NULLIF(SUM(CASE WHEN od.trimestre = 2 THEN od.valor_despesas ELSE 0 END), 0) * 100, 2
    ) as crescimento_t2_t3,
    ROUND(
        (SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) - 
         SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END)) / 
        NULLIF(SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END), 0) * 100, 2
    ) as crescimento_total_t1_t3
FROM despesas_consolidadas od
INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE od.trimestre IN (1, 2, 3)
GROUP BY op.operadora_id, op.razao_social
HAVING SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) > 0
ORDER BY crescimento_total_t1_t3 DESC
LIMIT 20;

-- =========================================================================
-- ANÁLISE 3: OPERADORAS ACIMA DA MÉDIA GERAL
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    ROUND(SUM(od.valor_despesas), 2) as total_operadora,
    ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) as media_trimestral,
    (SELECT ROUND(AVG(valor_despesas), 2) FROM despesas_consolidadas) as media_geral,
    CASE 
        WHEN ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) > 
             (SELECT AVG(valor_despesas) FROM despesas_consolidadas)
        THEN 'ACIMA DA MÉDIA' 
        ELSE 'ABAIXO DA MÉDIA'
    END as situacao,
    COUNT(DISTINCT CASE WHEN od.valor_despesas > (SELECT AVG(valor_despesas) FROM despesas_consolidadas) 
                        THEN od.trimestre END) as trimestres_acima_media
FROM despesas_consolidadas od
INNER JOIN operadoras op ON od.operadora_id = op.operadora_id
GROUP BY op.operadora_id, op.razao_social
ORDER BY ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) DESC
LIMIT 20;

-- =========================================================================
-- FIM DAS QUERIES
-- =========================================================================
