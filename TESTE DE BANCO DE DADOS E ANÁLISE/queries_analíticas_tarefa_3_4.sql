-- =========================================================================
-- QUERIES ANALÍTICAS - Tarefa 3.4
-- Compatível com MySQL 8.0+ e PostgreSQL 10.0+
-- =========================================================================
-- Encoding: UTF-8
-- =========================================================================

-- =========================================================================
-- QUERY 1: TOP 5 OPERADORAS COM MAIOR CRESCIMENTO PERCENTUAL
-- Entre primeiro e último trimestre com dados
-- =========================================================================

-- MySQL 8.0+
SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    despesas_primeiro.trimestre AS trimestre_inicial,
    ROUND(despesas_primeiro.valor_total, 2) AS valor_inicial,
    despesas_ultimo.trimestre AS trimestre_final,
    ROUND(despesas_ultimo.valor_total, 2) AS valor_final,
    ROUND(
        (despesas_ultimo.valor_total - despesas_primeiro.valor_total) / 
        despesas_primeiro.valor_total * 100, 2
    ) AS crescimento_percentual,
    ROUND(despesas_ultimo.valor_total - despesas_primeiro.valor_total, 2) AS valor_absoluto_crescimento
FROM operadoras op
INNER JOIN (
    -- Primeiro período com dados para cada operadora
    SELECT 
        operadora_id,
        trimestre,
        SUM(valor_despesas) as valor_total,
        ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano ASC, trimestre ASC) as rn
    FROM operadoras_despesas
    GROUP BY operadora_id, trimestre, ano
) despesas_primeiro ON op.operadora_id = despesas_primeiro.operadora_id 
    AND despesas_primeiro.rn = 1
INNER JOIN (
    -- Último período com dados para cada operadora
    SELECT 
        operadora_id,
        trimestre,
        SUM(valor_despesas) as valor_total,
        ROW_NUMBER() OVER (PARTITION BY operadora_id ORDER BY ano DESC, trimestre DESC) as rn
    FROM operadoras_despesas
    GROUP BY operadora_id, trimestre, ano
) despesas_ultimo ON op.operadora_id = despesas_ultimo.operadora_id 
    AND despesas_ultimo.rn = 1
WHERE despesas_primeiro.valor_total > 0
  AND despesas_ultimo.valor_total <> despesas_primeiro.valor_total
ORDER BY crescimento_percentual DESC
LIMIT 5;

-- =========================================================================
-- QUERY 1B: Alternativa - Apenas T1 para T3 (Comparação Padronizada)
-- =========================================================================
-- Use esta se preferir comparar períodos fixos (Trimestre 1 vs Trimestre 3)

SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) as despesas_trim_1,
    SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) as despesas_trim_3,
    ROUND(
        (SUM(CASE WHEN od.trimestre = 3 THEN od.valor_despesas ELSE 0 END) -
         SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END)) /
        SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) * 100, 2
    ) AS taxa_crescimento_trim1_trim3
FROM operadoras op
INNER JOIN operadoras_despesas od ON op.operadora_id = od.operadora_id
WHERE od.trimestre IN (1, 3)
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT od.trimestre) = 2
   AND SUM(CASE WHEN od.trimestre = 1 THEN od.valor_despesas ELSE 0 END) > 0
ORDER BY taxa_crescimento_trim1_trim3 DESC
LIMIT 5;

-- =========================================================================
-- QUERY 2: DISTRIBUIÇÃO DE DESPESAS POR UF
-- Com TOP 5 estados e média por operadora
-- =========================================================================

-- MySQL 8.0+ - Versão Completa com Média por Operadora
WITH despesas_por_uf AS (
    SELECT 
        op.uf,
        SUM(od.valor_despesas) as total_despesas_uf,
        COUNT(DISTINCT op.operadora_id) as quantidade_operadoras,
        ROW_NUMBER() OVER (ORDER BY SUM(od.valor_despesas) DESC) as ranking_uf
    FROM operadoras_despesas od
    JOIN operadoras op ON od.operadora_id = op.operadora_id
    WHERE op.uf != 'SEM_UF'
    GROUP BY op.uf
)
SELECT 
    dpu.uf,
    ROUND(dpu.total_despesas_uf, 2) as total_despesas_uf,
    dpu.quantidade_operadoras,
    ROUND(dpu.total_despesas_uf / SUM(dpu.total_despesas_uf) OVER () * 100, 2) as percentual_nacional,
    ROUND(dpu.total_despesas_uf / dpu.quantidade_operadoras, 2) as media_por_operadora_uf,
    dpu.ranking_uf
FROM despesas_por_uf dpu
WHERE dpu.ranking_uf <= 5
ORDER BY dpu.ranking_uf ASC;

-- =========================================================================
-- QUERY 2B: Operadoras Individuais por UF (Para TOP 5 UFs)
-- =========================================================================

SELECT 
    op.uf,
    op.operadora_id,
    op.razao_social,
    COUNT(DISTINCT od.trimestre) as trimestres_com_dados,
    ROUND(SUM(od.valor_despesas), 2) as despesas_totais_operadora,
    ROUND(AVG(od.valor_despesas), 2) as media_por_registro,
    ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) as media_trimestral,
    MIN(od.valor_despesas) as menor_despesa,
    MAX(od.valor_despesas) as maior_despesa
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE op.uf IN (
    SELECT uf FROM (
        SELECT op.uf, SUM(od.valor_despesas) as total
        FROM operadoras_despesas od
        JOIN operadoras op ON od.operadora_id = op.operadora_id
        WHERE op.uf != 'SEM_UF'
        GROUP BY op.uf
        ORDER BY total DESC
        LIMIT 5
    ) top_5_ufs
)
GROUP BY op.uf, op.operadora_id, op.razao_social
ORDER BY op.uf, SUM(od.valor_despesas) DESC;

-- =========================================================================
-- QUERY 3: OPERADORAS ACIMA DA MÉDIA EM 2+ TRIMESTRES
-- Solução Recomendada: Window Functions
-- =========================================================================

-- MySQL 8.0+ / PostgreSQL 10.0+
-- SOLUÇÃO 1: RECOMENDADA (Window Functions)

SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    COUNT(DISTINCT od.trimestre) as trimestres_acima_media,
    GROUP_CONCAT(DISTINCT od.trimestre ORDER BY od.trimestre) as trimestres_lista,
    ROUND(SUM(od.valor_despesas), 2) as total_despesas_acima_media,
    ROUND(AVG(od.valor_despesas), 2) as media_das_despesas_acima
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE od.valor_despesas > (
    -- Média geral de TODAS as despesas
    SELECT AVG(valor_despesas)
    FROM operadoras_despesas
)
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY trimestres_acima_media DESC, 
         ROUND(SUM(od.valor_despesas), 2) DESC;

-- =========================================================================
-- QUERY 3B: Com detalhe trimestral
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    od.trimestre,
    od.ano,
    ROUND(SUM(od.valor_despesas), 2) as despesa_trimestral,
    ROUND((SELECT AVG(valor_despesas) FROM operadoras_despesas), 2) as media_geral,
    ROUND(SUM(od.valor_despesas) - (SELECT AVG(valor_despesas) FROM operadoras_despesas), 2) as diferenca_media,
    CASE 
        WHEN SUM(od.valor_despesas) > (SELECT AVG(valor_despesas) FROM operadoras_despesas) 
        THEN 'ACIMA' 
        ELSE 'ABAIXO' 
    END as posicao_media
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
GROUP BY op.operadora_id, op.razao_social, od.trimestre, od.ano
HAVING COUNT(DISTINCT op.operadora_id) > 0
ORDER BY op.operadora_id, od.ano, od.trimestre;

-- =========================================================================
-- QUERY 3C: Alternativa com CTE (Mais Explícita)
-- =========================================================================

WITH media_geral AS (
    SELECT AVG(valor_despesas) as media_valor
    FROM operadoras_despesas
),
operadoras_acima_media AS (
    SELECT 
        od.operadora_id,
        od.trimestre,
        COUNT(*) as quantidade_registros,
        SUM(od.valor_despesas) as soma_trimestral
    FROM operadoras_despesas od
    CROSS JOIN media_geral mg
    WHERE od.valor_despesas > mg.media_valor
    GROUP BY od.operadora_id, od.trimestre
)
SELECT 
    op.operadora_id,
    op.razao_social,
    op.cnpj,
    COUNT(DISTINCT oam.trimestre) as trimestres_acima_media,
    GROUP_CONCAT(DISTINCT oam.trimestre ORDER BY oam.trimestre) as trimestres_com_valores_acima,
    ROUND(SUM(oam.soma_trimestral), 2) as total_despesas_acima_media,
    (SELECT ROUND(AVG(valor_despesas), 2) FROM operadoras_despesas) as media_geral_ref
FROM operadoras op
INNER JOIN operadoras_acima_media oam ON op.operadora_id = oam.operadora_id
GROUP BY op.operadora_id, op.razao_social, op.cnpj
HAVING COUNT(DISTINCT oam.trimestre) >= 2
ORDER BY trimestres_acima_media DESC, 
         ROUND(SUM(oam.soma_trimestral), 2) DESC;

-- =========================================================================
-- QUERY 3D: Alternativa com Subquery (MySQL 5.7 compatível)
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    COUNT(DISTINCT od.trimestre) as trimestres_acima_media,
    ROUND(SUM(od.valor_despesas), 2) as total_despesas
FROM operadoras op
INNER JOIN (
    SELECT 
        operadora_id,
        trimestre
    FROM operadoras_despesas od_inner
    WHERE od_inner.valor_despesas > (
        SELECT AVG(valor_despesas)
        FROM operadoras_despesas
    )
) od ON op.operadora_id = od.operadora_id
GROUP BY op.operadora_id, op.razao_social
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY trimestres_acima_media DESC;

-- =========================================================================
-- ANÁLISES ADICIONAIS (Bonus)
-- =========================================================================

-- =========================================================================
-- ANÁLISE 1: Comparação de Crescimento vs Média
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    ROUND((SELECT AVG(valor_despesas) FROM operadoras_despesas), 2) as media_geral,
    COUNT(DISTINCT CASE WHEN od.valor_despesas > (SELECT AVG(valor_despesas) FROM operadoras_despesas) THEN od.trimestre END) as trimestres_acima,
    ROUND(SUM(od.valor_despesas), 2) as total_operadora,
    ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) as media_operadora,
    CASE 
        WHEN ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) > 
             (SELECT AVG(valor_despesas) FROM operadoras_despesas)
        THEN 'ACIMA DA MÉDIA'
        ELSE 'ABAIXO DA MÉDIA'
    END as situacao_operadora
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
GROUP BY op.operadora_id, op.razao_social
ORDER BY ROUND(SUM(od.valor_despesas) / COUNT(DISTINCT od.trimestre), 2) DESC
LIMIT 20;

-- =========================================================================
-- ANÁLISE 2: Volatilidade de Despesas por Operadora
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    COUNT(DISTINCT od.trimestre) as trimestres_com_dados,
    ROUND(AVG(od.valor_despesas), 2) as media_despesa,
    ROUND(SQRT(SUM(POW(od.valor_despesas - (SELECT AVG(valor_despesas) FROM operadoras_despesas od2 WHERE od2.operadora_id = op.operadora_id), 2)) / COUNT(od.despesa_id)), 2) as desvio_padrao,
    ROUND(MIN(od.valor_despesas), 2) as menor_valor,
    ROUND(MAX(od.valor_despesas), 2) as maior_valor,
    ROUND(MAX(od.valor_despesas) - MIN(od.valor_despesas), 2) as amplitude,
    CASE 
        WHEN ROUND(SQRT(SUM(POW(od.valor_despesas - (SELECT AVG(valor_despesas) FROM operadoras_despesas od2 WHERE od2.operadora_id = op.operadora_id), 2)) / COUNT(od.despesa_id)), 2) / 
             ROUND(AVG(od.valor_despesas), 2) < 0.5 THEN 'BAIXA VOLATILIDADE'
        WHEN ROUND(SQRT(SUM(POW(od.valor_despesas - (SELECT AVG(valor_despesas) FROM operadoras_despesas od2 WHERE od2.operadora_id = op.operadora_id), 2)) / COUNT(od.despesa_id)), 2) / 
             ROUND(AVG(od.valor_despesas), 2) < 1.5 THEN 'MÉDIA VOLATILIDADE'
        ELSE 'ALTA VOLATILIDADE'
    END as tipo_volatilidade
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
GROUP BY op.operadora_id, op.razao_social
HAVING COUNT(DISTINCT od.trimestre) >= 2
ORDER BY desvio_padrao DESC;

-- =========================================================================
-- ANÁLISE 3: Matriz de Crescimento por Trimestre
-- =========================================================================

SELECT 
    op.operadora_id,
    op.razao_social,
    MAX(CASE WHEN od.trimestre = 1 THEN od.valor_despesas END) as trimestre_1,
    MAX(CASE WHEN od.trimestre = 2 THEN od.valor_despesas END) as trimestre_2,
    MAX(CASE WHEN od.trimestre = 3 THEN od.valor_despesas END) as trimestre_3,
    ROUND(
        (MAX(CASE WHEN od.trimestre = 2 THEN od.valor_despesas END) - 
         MAX(CASE WHEN od.trimestre = 1 THEN od.valor_despesas END)) / 
        MAX(CASE WHEN od.trimestre = 1 THEN od.valor_despesas END) * 100, 2
    ) as crescimento_t1_t2,
    ROUND(
        (MAX(CASE WHEN od.trimestre = 3 THEN od.valor_despesas END) - 
         MAX(CASE WHEN od.trimestre = 2 THEN od.valor_despesas END)) / 
        MAX(CASE WHEN od.trimestre = 2 THEN od.valor_despesas END) * 100, 2
    ) as crescimento_t2_t3,
    ROUND(
        (MAX(CASE WHEN od.trimestre = 3 THEN od.valor_despesas END) - 
         MAX(CASE WHEN od.trimestre = 1 THEN od.valor_despesas END)) / 
        MAX(CASE WHEN od.trimestre = 1 THEN od.valor_despesas END) * 100, 2
    ) as crescimento_total_t1_t3
FROM operadoras_despesas od
JOIN operadoras op ON od.operadora_id = op.operadora_id
WHERE od.trimestre IN (1, 2, 3)
GROUP BY op.operadora_id, op.razao_social
ORDER BY crescimento_total_t1_t3 DESC;

-- =========================================================================
-- FIM DAS QUERIES ANALÍTICAS
-- =========================================================================
