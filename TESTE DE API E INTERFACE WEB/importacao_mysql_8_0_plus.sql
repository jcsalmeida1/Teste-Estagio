-- =========================================================================
-- SCRIPT DE IMPORTAÇÃO ROBUSTA - MySQL 8.0+
-- Tarefa 3.3: Importação com Tratamento de Inconsistências
-- =========================================================================
-- Encoding: UTF-8
-- Compatibilidade: MySQL 8.0+
-- =========================================================================

-- =========================================================================
-- FASE 1: PREPARAÇÃO E VALIDAÇÃO
-- =========================================================================

-- 1.1 Definir encoding e configurações de sessão
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;
SET SESSION sql_mode='STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

-- 1.2 Criar tabela de log para rastrear problemas
DROP TABLE IF EXISTS log_importacao;
CREATE TABLE log_importacao (
    log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    tabela_destino VARCHAR(50) NOT NULL,
    tipo_erro VARCHAR(100) NOT NULL,
    descricao_erro TEXT,
    dados_problema VARCHAR(500),
    data_erro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tabela_tipo (tabela_destino, tipo_erro),
    INDEX idx_data (data_erro)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =========================================================================
-- FASE 2: IMPORTAÇÃO DE CONSOLIDADO_DESPESAS.CSV
-- =========================================================================

-- 2.1 Criar tabela temporária para validação
DROP TEMPORARY TABLE IF EXISTS temp_consolidado_despesas;
CREATE TEMPORARY TABLE temp_consolidado_despesas (
    temp_id INT AUTO_INCREMENT PRIMARY KEY,
    cnpj VARCHAR(20),
    razao_social TEXT CHARACTER SET utf8mb4,
    trimestre INT,
    ano INT,
    valor_despesas DECIMAL(20,4),
    data_importacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE',
    INDEX idx_status (status_validacao)
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- 2.2 Carregar dados do CSV
-- NOTA: Ajustar caminho conforme ambiente
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\consolidado_despesas.csv'
INTO TABLE temp_consolidado_despesas 
FIELDS TERMINATED BY ',' 
ENCLOSED BY '"'
ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(cnpj, razao_social, trimestre, ano, valor_despesas)
SET data_importacao = NOW(),
    status_validacao = 'LOADED';

-- 2.3 Validação: Detectar problemas
-- Trimestre inválido
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_TRIMESTRE'
WHERE CAST(trimestre AS UNSIGNED) NOT IN (1, 2, 3);

-- Ano inválido
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_ANO'
WHERE ano < 2000 OR ano > YEAR(CURDATE()) + 1;

-- Valor negativo
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_VALOR_NEGATIVO'
WHERE valor_despesas < 0;

-- Valor muito grande (overflow)
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_VALOR_OVERFLOW'
WHERE valor_despesas > 999999999999.99;

-- CNPJ ausente ou vazio
UPDATE temp_consolidado_despesas 
SET status_validacao = 'ERRO_CNPJ_VAZIO'
WHERE cnpj IS NULL OR TRIM(cnpj) = '';

-- 2.4 Logging: Registrar erros encontrados
INSERT INTO log_importacao (tabela_destino, tipo_erro, descricao_erro, dados_problema)
SELECT 
    'consolidado_despesas',
    status_validacao,
    CONCAT('Erro detectado durante importação: ', status_validacao),
    CONCAT('CNPJ=', COALESCE(cnpj, 'NULL'), 
           ' | Trimestre=', COALESCE(CAST(trimestre AS CHAR), 'NULL'), 
           ' | Ano=', COALESCE(CAST(ano AS CHAR), 'NULL'), 
           ' | Valor=', COALESCE(CAST(valor_despesas AS CHAR), 'NULL'))
FROM temp_consolidado_despesas
WHERE status_validacao NOT IN ('LOADED', 'PENDENTE', 'VALIDADO');

-- 2.5 Normalização: Arredondar valores e marcar como válido
UPDATE temp_consolidado_despesas 
SET 
    valor_despesas = ROUND(valor_despesas, 2),
    status_validacao = 'VALIDADO'
WHERE status_validacao = 'LOADED' 
  AND CAST(trimestre AS UNSIGNED) IN (1, 2, 3)
  AND ano BETWEEN 2000 AND (YEAR(CURDATE()) + 1)
  AND cnpj IS NOT NULL 
  AND LENGTH(TRIM(cnpj)) > 0
  AND valor_despesas >= 0
  AND valor_despesas <= 999999999999.99;

-- 2.6 Inserção: Apenas dados validados na tabela final
INSERT INTO operadoras_despesas (cnpj, descricao_despesa, trimestre, ano, valor_despesas, data_criacao)
SELECT DISTINCT
    TRIM(cnpj) AS cnpj,
    SUBSTRING(TRIM(razao_social), 1, 500) AS descricao_despesa,
    trimestre,
    ano,
    valor_despesas,
    NOW()
FROM temp_consolidado_despesas
WHERE status_validacao = 'VALIDADO'
ON DUPLICATE KEY UPDATE 
    valor_despesas = VALUES(valor_despesas),
    data_atualizacao = NOW();

-- 2.7 Relatório: Consolidado_despesas
SELECT 
    'consolidado_despesas.csv' as arquivo,
    COUNT(*) as total_registros_carregados,
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) as registros_aceitos,
    SUM(CASE WHEN status_validacao LIKE 'ERRO_%' THEN 1 ELSE 0 END) as registros_rejeitados,
    CONCAT(
        ROUND(SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) * 100 / COUNT(*), 2),
        '%'
    ) as taxa_aceicao
FROM temp_consolidado_despesas;

-- =========================================================================
-- FASE 3: IMPORTAÇÃO DE RELATORIO_CADOP.CSV
-- =========================================================================

-- 3.1 Criar tabela temporária para validação
DROP TEMPORARY TABLE IF EXISTS temp_relatorio_cadop;
CREATE TEMPORARY TABLE temp_relatorio_cadop (
    temp_id INT AUTO_INCREMENT PRIMARY KEY,
    registro_operadora VARCHAR(20),
    cnpj VARCHAR(20),
    razao_social TEXT CHARACTER SET utf8mb4,
    nome_fantasia TEXT CHARACTER SET utf8mb4,
    modalidade VARCHAR(100) CHARACTER SET utf8mb4,
    logradouro TEXT CHARACTER SET utf8mb4,
    numero VARCHAR(20),
    complemento TEXT CHARACTER SET utf8mb4,
    bairro TEXT CHARACTER SET utf8mb4,
    cidade TEXT CHARACTER SET utf8mb4,
    uf VARCHAR(2),
    cep VARCHAR(20),
    ddd VARCHAR(5),
    telefone VARCHAR(20),
    fax VARCHAR(20),
    email VARCHAR(100),
    representante TEXT CHARACTER SET utf8mb4,
    cargo TEXT CHARACTER SET utf8mb4,
    regiao INT,
    data_registro_ans DATE,
    data_importacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE',
    INDEX idx_status (status_validacao),
    INDEX idx_cnpj (cnpj)
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- 3.2 Carregar dados do CSV (ATENÇÃO: Delimitador é SEMICOLON)
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\Relatorio_cadop.csv'
INTO TABLE temp_relatorio_cadop
FIELDS TERMINATED BY ';'
ENCLOSED BY '"'
ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(registro_operadora, cnpj, razao_social, nome_fantasia, modalidade, logradouro, numero,
 complemento, bairro, cidade, uf, cep, ddd, telefone, fax, email,
 representante, cargo, regiao, data_registro_ans)
SET 
    data_importacao = NOW(),
    cnpj = TRIM(cnpj),
    razao_social = TRIM(razao_social),
    uf = TRIM(UPPER(uf)),
    status_validacao = 'LOADED';

-- 3.3 Validação: UF
UPDATE temp_relatorio_cadop 
SET status_validacao = 'ERRO_UF_INVALIDO'
WHERE uf NOT IN (
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
    'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
    'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'
);

-- 3.4 Validação: CNPJ
UPDATE temp_relatorio_cadop 
SET status_validacao = 'ERRO_CNPJ_VAZIO'
WHERE cnpj IS NULL OR LENGTH(TRIM(cnpj)) = 0;

-- 3.5 Validação: Data de registro (não pode ser > 1 ano no futuro)
UPDATE temp_relatorio_cadop 
SET status_validacao = 'ERRO_DATA_FUTURA'
WHERE data_registro_ans > DATE_ADD(CURDATE(), INTERVAL 1 YEAR);

-- 3.6 Validação: Data muito antiga
UPDATE temp_relatorio_cadop 
SET status_validacao = 'ERRO_DATA_ANTIGA'
WHERE data_registro_ans < '1990-01-01';

-- 3.7 Logging: Registrar erros
INSERT INTO log_importacao (tabela_destino, tipo_erro, descricao_erro, dados_problema)
SELECT 
    'relatorio_cadop',
    status_validacao,
    CONCAT('Erro durante importação: ', status_validacao),
    CONCAT('CNPJ=', COALESCE(cnpj, 'NULL'),
           ' | UF=', COALESCE(uf, 'NULL'),
           ' | Data=', COALESCE(CAST(data_registro_ans AS CHAR), 'NULL'))
FROM temp_relatorio_cadop
WHERE status_validacao NOT IN ('LOADED', 'PENDENTE', 'VALIDADO');

-- 3.8 Normalização e marcação como válido
UPDATE temp_relatorio_cadop 
SET status_validacao = 'VALIDADO'
WHERE status_validacao = 'LOADED'
  AND uf IN (
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
    'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
    'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'
  )
  AND cnpj IS NOT NULL
  AND LENGTH(TRIM(cnpj)) > 0
  AND data_registro_ans BETWEEN '1990-01-01' AND DATE_ADD(CURDATE(), INTERVAL 1 YEAR);

-- 3.9 Inserção: Apenas dados validados
INSERT INTO operadoras (cnpj, razao_social, uf, data_registro_ans, data_criacao)
SELECT DISTINCT
    TRIM(cnpj),
    SUBSTRING(TRIM(razao_social), 1, 500),
    TRIM(uf),
    data_registro_ans,
    NOW()
FROM temp_relatorio_cadop
WHERE status_validacao = 'VALIDADO'
ON DUPLICATE KEY UPDATE
    uf = VALUES(uf),
    data_registro_ans = VALUES(data_registro_ans),
    data_atualizacao = NOW();

-- 3.10 Relatório: Relatorio_cadop
SELECT 
    'relatorio_cadop.csv' as arquivo,
    COUNT(*) as total_registros_carregados,
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) as registros_aceitos,
    SUM(CASE WHEN status_validacao LIKE 'ERRO_%' THEN 1 ELSE 0 END) as registros_rejeitados,
    CONCAT(
        ROUND(SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) * 100 / COUNT(*), 2),
        '%'
    ) as taxa_aceicao
FROM temp_relatorio_cadop;

-- =========================================================================
-- FASE 4: IMPORTAÇÃO DE DESPESAS_AGREGADAS.CSV
-- =========================================================================

-- 4.1 Criar tabela temporária
DROP TEMPORARY TABLE IF EXISTS temp_despesas_agregadas;
CREATE TEMPORARY TABLE temp_despesas_agregadas (
    temp_id INT AUTO_INCREMENT PRIMARY KEY,
    razao_social TEXT CHARACTER SET utf8mb4,
    uf VARCHAR(20),
    total_despesas DECIMAL(20,4),
    quantidade_registros INT,
    media_trimestral DECIMAL(20,4),
    desvio_padrao DECIMAL(20,4),
    menor_valor DECIMAL(20,4),
    maior_valor DECIMAL(20,4),
    data_importacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_validacao VARCHAR(20) DEFAULT 'PENDENTE',
    INDEX idx_status (status_validacao)
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;

-- 4.2 Carregar dados
LOAD DATA LOCAL INFILE 'C:\\Users\\jcdet\\Documents\\Teste_(João Carlos dos Santos Almeida)\\TESTE DE BANCO DE DADOS E ANÁLISE\\despesas_agregadas.csv'
INTO TABLE temp_despesas_agregadas
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(razao_social, uf, total_despesas, quantidade_registros, media_trimestral, desvio_padrao, menor_valor, maior_valor)
SET 
    uf = TRIM(uf),
    data_importacao = NOW(),
    status_validacao = 'LOADED';

-- 4.3 Validação: UF deve ser válida ou "SEM_UF"
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_UF_INVALIDO'
WHERE uf NOT IN (
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
    'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
    'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO', 'SEM_UF'
);

-- 4.4 Validação: Valores positivos
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_VALOR_NEGATIVO'
WHERE total_despesas < 0 OR media_trimestral < 0 OR menor_valor < 0 OR maior_valor < 0;

-- 4.5 Validação: Coerência: maior_valor >= menor_valor
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_INCOERENCIA_VALORES'
WHERE maior_valor < menor_valor;

-- 4.6 Validação: Quantidade positiva
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_QUANTIDADE_INVALIDA'
WHERE quantidade_registros <= 0;

-- 4.7 Validação: Desvio padrão não negativo
UPDATE temp_despesas_agregadas 
SET status_validacao = 'ERRO_DESVIO_NEGATIVO'
WHERE desvio_padrao < 0;

-- 4.8 Logging
INSERT INTO log_importacao (tabela_destino, tipo_erro, descricao_erro, dados_problema)
SELECT 
    'despesas_agregadas',
    status_validacao,
    CONCAT('Erro durante importação: ', status_validacao),
    CONCAT('UF=', COALESCE(uf, 'NULL'),
           ' | Total=', COALESCE(CAST(total_despesas AS CHAR), 'NULL'))
FROM temp_despesas_agregadas
WHERE status_validacao NOT IN ('LOADED', 'PENDENTE', 'VALIDADO');

-- 4.9 Normalização
UPDATE temp_despesas_agregadas 
SET 
    total_despesas = ROUND(total_despesas, 2),
    media_trimestral = ROUND(media_trimestral, 2),
    desvio_padrao = ROUND(desvio_padrao, 2),
    menor_valor = ROUND(menor_valor, 2),
    maior_valor = ROUND(maior_valor, 2),
    status_validacao = 'VALIDADO'
WHERE status_validacao = 'LOADED'
  AND uf IN (
    'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA',
    'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN',
    'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO', 'SEM_UF'
  )
  AND total_despesas >= 0
  AND quantidade_registros > 0
  AND desvio_padrao >= 0
  AND maior_valor >= menor_valor;

-- 4.10 Inserção
INSERT INTO despesas_agregadas_stats (razao_social, uf, total_despesas, quantidade_registros, media_trimestral, desvio_padrao, menor_valor, maior_valor, data_criacao)
SELECT 
    SUBSTRING(TRIM(razao_social), 1, 500),
    uf,
    total_despesas,
    quantidade_registros,
    media_trimestral,
    desvio_padrao,
    menor_valor,
    maior_valor,
    NOW()
FROM temp_despesas_agregadas
WHERE status_validacao = 'VALIDADO'
ON DUPLICATE KEY UPDATE
    total_despesas = VALUES(total_despesas),
    data_atualizacao = NOW();

-- 4.11 Relatório: Despesas agregadas
SELECT 
    'despesas_agregadas.csv' as arquivo,
    COUNT(*) as total_registros_carregados,
    SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) as registros_aceitos,
    SUM(CASE WHEN status_validacao LIKE 'ERRO_%' THEN 1 ELSE 0 END) as registros_rejeitados,
    CONCAT(
        ROUND(SUM(CASE WHEN status_validacao = 'VALIDADO' THEN 1 ELSE 0 END) * 100 / COUNT(*), 2),
        '%'
    ) as taxa_aceicao
FROM temp_despesas_agregadas;

-- =========================================================================
-- FASE 5: RELATÓRIO CONSOLIDADO DE IMPORTAÇÃO
-- =========================================================================

SELECT 
    '=== RELATÓRIO FINAL DE IMPORTAÇÃO ===' as titulo;

SELECT 
    tabela_destino,
    COUNT(*) as total_erros,
    COUNT(DISTINCT tipo_erro) as tipos_erro_unicos,
    MAX(data_erro) as ultimo_erro
FROM log_importacao
GROUP BY tabela_destino
ORDER BY total_erros DESC;

SELECT 
    tipo_erro,
    COUNT(*) as quantidade,
    GROUP_CONCAT(DISTINCT SUBSTRING(dados_problema, 1, 100)) as exemplos
FROM log_importacao
GROUP BY tipo_erro
ORDER BY quantidade DESC;

-- =========================================================================
-- FASE 6: VERIFICAÇÕES PÓS-IMPORTAÇÃO
-- =========================================================================

SELECT 
    '=== VERIFICAÇÃO PÓS-IMPORTAÇÃO ===' as titulo;

SELECT 
    'Total operadoras' as verificacao,
    COUNT(*) as quantidade
FROM operadoras;

SELECT 
    'Total despesas consolidadas' as verificacao,
    COUNT(*) as quantidade
FROM operadoras_despesas;

SELECT 
    'Trimestres únicos' as verificacao,
    COUNT(DISTINCT trimestre) as quantidade
FROM operadoras_despesas;

SELECT 
    'Anos únicos' as verificacao,
    COUNT(DISTINCT ano) as quantidade
FROM operadoras_despesas;

SELECT 
    'UFs com dados' as verificacao,
    COUNT(DISTINCT uf) as quantidade
FROM operadoras
WHERE uf != 'SEM_UF';

-- =========================================================================
-- FIM DO SCRIPT
-- =========================================================================
