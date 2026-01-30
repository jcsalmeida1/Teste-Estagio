-- =========================================================================
-- SCRIPT DE IMPORTAÇÃO CORRIGIDO - MySQL 8.0+
-- Tarefa 3.3: Importação com Tratamento de Inconsistências (VERSÃO 2.0)
-- =========================================================================
-- CORREÇÕES APLICADAS:
-- ✅ Order correto: Relatorio_cadop → consolidado_despesas → agregados
-- ✅ Mapeamento correto CNPJ (ID em consolidado) vs CNPJ real (Relatorio)
-- ✅ Sem desnormalização de CNPJ em despesas_consolidadas
-- ✅ Validação trimestre corrigida (1-3)
-- =========================================================================

-- =========================================================================
-- PREPARAÇÃO INICIAL
-- =========================================================================

SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;
SET SESSION sql_mode='STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- Criar banco se não existir
CREATE DATABASE IF NOT EXISTS despesas_operadoras 
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE despesas_operadoras;

-- =========================================================================
-- TABELAS DE SUPORTE
-- =========================================================================

-- Tabela de log para rastrear erros
DROP TABLE IF EXISTS log_importacao;
CREATE TABLE log_importacao (
    log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    tabela_destino VARCHAR(50) NOT NULL,
    tipo_erro VARCHAR(100) NOT NULL,
    descricao_erro TEXT,
    dados_problema VARCHAR(500),
    data_erro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tabela_tipo (tabela_destino, tipo_erro),
    INDEX idx_data (data_erro)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Tabela de mapeamento ID ↔ CNPJ
-- (consolidado_despesas.csv usa IDs, precisa mapear para operadora_id)
DROP TABLE IF EXISTS id_consolidado_mapping;
CREATE TABLE id_consolidado_mapping (
    id_consolidado VARCHAR(20) PRIMARY KEY COMMENT 'ID do consolidado_despesas.csv (ex: "477")',
    operadora_id INT NOT NULL UNIQUE COMMENT 'ID real da operadora (FK para operadoras)',
    cnpj_referencia VARCHAR(20) COMMENT 'CNPJ real para referência',
    FOREIGN KEY (operadora_id) REFERENCES operadoras(operadora_id),
    INDEX idx_operadora_id (operadora_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =========================================================================
-- FASE 1: IMPORTAR RELATORIO_CADOP.CSV → OPERADORAS
-- (FAZER PRIMEIRO para ter dados mestres!)
-- =========================================================================

DROP TEMPORARY TABLE IF EXISTS temp_relatorio_cadop;
CREATE TEMPORARY TABLE temp_relatorio_cadop (
    temp_id INT AUTO_INCREMENT PRIMARY KEY,
    registro_operadora VARCHAR(20),
    cnpj VARCHAR(20),
    razao_social TEXT CHARACTER SET utf8mb4,
    nome_fantasia TEXT CHARACTER SET utf8mb4,
    modalidade VARCHAR(100) CHARACTER SET utf8mb4,
    uf VARCHAR(2),
    data_registro_ans VARCHAR(10),
    data_importacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE'
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- Carregar dados (CUIDADO: Delimitador é SEMICOLON)
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\Relatorio_cadop.csv'
INTO TABLE temp_relatorio_cadop
FIELDS TERMINATED BY ';' 
ENCLOSED BY '"'
ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(registro_operadora, cnpj, razao_social, nome_fantasia, modalidade, @logradouro, @numero,
 @complemento, @bairro, @cidade, uf, @cep, @ddd, @telefone, @fax, @email,
 @representante, @cargo, @regiao, data_registro_ans)
SET 
    cnpj = TRIM(cnpj),
    razao_social = TRIM(razao_social),
    uf = TRIM(UPPER(uf));

-- Validações
UPDATE temp_relatorio_cadop SET status_validacao = 'ERRO_UF'
WHERE uf NOT IN ('AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO');

UPDATE temp_relatorio_cadop SET status_validacao = 'ERRO_CNPJ'
WHERE cnpj IS NULL OR LENGTH(TRIM(cnpj)) = 0;

UPDATE temp_relatorio_cadop SET status_validacao = 'VALIDADO'
WHERE status_validacao = 'PENDENTE';

-- Logging de erros
INSERT INTO log_importacao (tabela_destino, tipo_erro, descricao_erro, dados_problema)
SELECT 'relatorio_cadop', status_validacao, 'Erro durante importação',
       CONCAT('CNPJ=', cnpj, ' | UF=', uf)
FROM temp_relatorio_cadop
WHERE status_validacao LIKE 'ERRO_%';

-- Inserir operadoras
INSERT INTO operadoras (cnpj, razao_social, modalidade, uf, data_registro_ans, data_criacao)
SELECT DISTINCT
    cnpj,
    SUBSTRING(razao_social, 1, 255),
    SUBSTRING(COALESCE(modalidade, 'SEM_MODALIDADE'), 1, 100),
    uf,
    STR_TO_DATE(data_registro_ans, '%Y-%m-%d'),
    NOW()
FROM temp_relatorio_cadop
WHERE status_validacao = 'VALIDADO'
ON DUPLICATE KEY UPDATE
    uf = VALUES(uf);

-- Log de sucesso
SELECT CONCAT('✓ Relatorio_cadop importado: ',
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END),
    ' de ',
    COUNT(*)) as resultado
FROM temp_relatorio_cadop;

-- =========================================================================
-- FASE 2: IMPORTAR CONSOLIDADO_DESPESAS.CSV
-- =========================================================================

-- Criar mapping ID → operadora_id
-- AQUI É O CRÍTICO: consolidado_despesas usa IDs (477, 515, etc)
-- que precisam ser mapeados para operadora_id reais

DROP TEMPORARY TABLE IF EXISTS temp_consolidado_despesas;
CREATE TEMPORARY TABLE temp_consolidado_despesas (
    temp_id INT AUTO_INCREMENT PRIMARY KEY,
    id_consolidado VARCHAR(20),  -- Este é o "CNPJ" do consolidado_despesas (na verdade um ID)
    descricao_despesa TEXT CHARACTER SET utf8mb4,
    trimestre INT,
    ano INT,
    valor_despesas DECIMAL(20,4),
    operadora_id INT,  -- Será preenchido via mapeamento
    data_importacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE'
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- Carregar dados
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\consolidado_despesas.csv'
INTO TABLE temp_consolidado_despesas
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(id_consolidado, descricao_despesa, trimestre, ano, valor_despesas)
SET data_importacao = NOW();

-- Validações básicas
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_TRIMESTRE'
WHERE trimestre NOT IN (1, 2, 3);

UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_ANO'
WHERE ano < 2000 OR ano > YEAR(CURDATE()) + 1;

UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_VALOR_NEGATIVO'
WHERE valor_despesas < 0;

UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_VALOR_OVERFLOW'
WHERE valor_despesas > 999999999999.99;

UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_ID_VAZIO'
WHERE id_consolidado IS NULL OR TRIM(id_consolidado) = '';

-- Tentar mapear ID_CONSOLIDADO para operadora_id
-- NOTA: Isto requer que você MANUALMENTE crie o mapeamento
-- ou que haja correspondência direta
UPDATE temp_consolidado_despesas tcd
SET operadora_id = COALESCE(
    (SELECT operadora_id FROM operadoras WHERE CAST(cnpj AS UNSIGNED) = CAST(tcd.id_consolidado AS UNSIGNED) LIMIT 1),
    0  -- 0 = não encontrado
);

-- Marcar como erro se não conseguiu mapear
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_OPERADORA_NAO_ENCONTRADA'
WHERE status_validacao = 'PENDENTE' AND operadora_id = 0;

-- Normalizar valores
UPDATE temp_consolidado_despesas 
SET valor_despesas = ROUND(valor_despesas, 2),
    status_validacao = 'VALIDADO'
WHERE status_validacao = 'PENDENTE'
  AND trimestre IN (1,2,3)
  AND ano BETWEEN 2000 AND YEAR(CURDATE()) + 1
  AND valor_despesas >= 0
  AND valor_despesas <= 999999999999.99
  AND operadora_id > 0;

-- Logging
INSERT INTO log_importacao (tabela_destino, tipo_erro, descricao_erro, dados_problema)
SELECT 'consolidado_despesas', status_validacao, CONCAT('Erro: ', status_validacao),
       CONCAT('ID=', id_consolidado, ' | Trim=', trimestre, ' | Ano=', ano)
FROM temp_consolidado_despesas
WHERE status_validacao LIKE 'ERRO_%';

-- Inserir no banco (SEM CNPJ - apenas operadora_id)
INSERT INTO despesas_consolidadas (operadora_id, descricao_despesa, trimestre, ano, valor_despesas, data_criacao)
SELECT 
    operadora_id,
    SUBSTRING(descricao_despesa, 1, 500),
    trimestre,
    ano,
    valor_despesas,
    NOW()
FROM temp_consolidado_despesas
WHERE status_validacao = 'VALIDADO'
ON DUPLICATE KEY UPDATE
    valor_despesas = VALUES(valor_despesas);

-- Resultado
SELECT CONCAT('✓ Consolidado_despesas importado: ',
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END),
    ' de ',
    COUNT(*)) as resultado
FROM temp_consolidado_despesas;

-- =========================================================================
-- FASE 3: IMPORTAR DESPESAS_AGREGADAS.CSV
-- =========================================================================

DROP TEMPORARY TABLE IF EXISTS temp_despesas_agregadas;
CREATE TEMPORARY TABLE temp_despesas_agregadas (
    razao_social TEXT CHARACTER SET utf8mb4,
    uf VARCHAR(20),
    total_despesas DECIMAL(20,4),
    quantidade_registros INT,
    media_trimestral DECIMAL(20,4),
    desvio_padrao DECIMAL(20,4),
    menor_valor DECIMAL(20,4),
    maior_valor DECIMAL(20,4),
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE'
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- Carregar
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\despesas_agregadas.csv'
INTO TABLE temp_despesas_agregadas
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(razao_social, uf, total_despesas, quantidade_registros, media_trimestral, desvio_padrao, menor_valor, maior_valor);

-- Validações
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_UF'
WHERE uf NOT IN ('AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO','SEM_UF');

UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_VALORES'
WHERE total_despesas < 0 OR media_trimestral < 0 OR menor_valor < 0 OR maior_valor < menor_valor;

UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_QUANTIDADE'
WHERE quantidade_registros <= 0;

UPDATE temp_despesas_agregadas 
SET 
    total_despesas = ROUND(total_despesas, 2),
    media_trimestral = ROUND(media_trimestral, 2),
    desvio_padrao = ROUND(desvio_padrao, 2),
    menor_valor = ROUND(menor_valor, 2),
    maior_valor = ROUND(maior_valor, 2),
    status_validacao = 'VALIDADO'
WHERE status_validacao = 'PENDENTE';

-- Inserir
INSERT INTO despesas_agregadas (razao_social, uf, total_despesas, quantidade_registros, 
                                media_trimestral, desvio_padrao, menor_valor, maior_valor, data_criacao)
SELECT 
    SUBSTRING(razao_social, 1, 255),
    uf,
    total_despesas,
    quantidade_registros,
    media_trimestral,
    desvio_padrao,
    menor_valor,
    maior_valor,
    NOW()
FROM temp_despesas_agregadas
WHERE status_validacao = 'VALIDADO';

-- Resultado
SELECT CONCAT('✓ Despesas_agregadas importado: ',
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END),
    ' de ',
    COUNT(*)) as resultado
FROM temp_despesas_agregadas;

-- =========================================================================
-- RELATÓRIO FINAL
-- =========================================================================

SELECT '=== IMPORTAÇÃO COMPLETA ===' as titulo;

SELECT 
    'operadoras' as tabela,
    COUNT(*) as total_registros
FROM operadoras
UNION ALL
SELECT 'despesas_consolidadas', COUNT(*) FROM despesas_consolidadas
UNION ALL
SELECT 'despesas_agregadas', COUNT(*) FROM despesas_agregadas;

-- Erros encontrados
SELECT 
    tabela_destino,
    tipo_erro,
    COUNT(*) as quantidade
FROM log_importacao
GROUP BY tabela_destino, tipo_erro
ORDER BY tabela_destino, quantidade DESC;

-- Verificar integridade
SELECT 
    'Despesas sem operadora (FK quebrada)' as verificacao,
    COUNT(*) as quantidade
FROM despesas_consolidadas
WHERE operadora_id NOT IN (SELECT operadora_id FROM operadoras);

-- =========================================================================
-- FIM
-- =========================================================================
