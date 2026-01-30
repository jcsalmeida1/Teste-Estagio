-- ============================================================================
-- SCRIPT SQL PARA MySQL 8.0 - DESPESAS OPERADORAS DE SAÚDE
-- ============================================================================
-- Autor: Sistema de Análise de Dados
-- Data: 2025-01-29
-- Descrição: Script DDL para estruturar dados de despesas de operadoras de saúde
-- Compatibilidade: MySQL 8.0+
-- ============================================================================

-- Criar banco de dados
CREATE DATABASE IF NOT EXISTS despesas_operadoras CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE despesas_operadoras;

-- ============================================================================
-- JUSTIFICATIVAS TÉCNICAS - DECISÕES DE DESIGN
-- ============================================================================
/*
 * 1. ABORDAGEM: NORMALIZAÇÃO (Opção B - Tabelas Normalizadas Separadas)
 * 
 * JUSTIFICATIVA:
 * - Volume de dados: ~5000 registros consolidados + ~860 agregados + ~1100 cadastrais
 *   Dados moderados que se beneficiam de normalização
 * - Frequência de atualizações: Trimestral (relativamente estável)
 *   Permite manutenção de integridade referencial sem impacto significativo
 * - Complexidade analítica: Médio-alta (necessário correlacionar operadora, despesas, agregações)
 *   Normalização facilita queries analíticas sem duplicação
 * - Benefícios:
 *   * Eliminação de redundância: dados cadastrais não repetidos para cada despesa
 *   * Integridade referencial: garante que só existem despesas para operadoras conhecidas
 *   * Manutenção: atualizações em dados cadastrais afetam um único registro
 *   * Escalabilidade: estrutura preparada para crescimento sem duplicação exponencial
 * 
 * 2. TIPOS DE DADOS MONETÁRIOS: DECIMAL(18,2)
 * 
 * JUSTIFICATIVA:
 * - Escolha: DECIMAL(18,2) em vez de FLOAT ou INTEGER
 * - Razão: Precisão exata para operações financeiras (até 2 casas decimais)
 *   * FLOAT: Pode perder precisão em valores muito grandes (ex: 560083569.85)
 *   * INTEGER (centavos): Requer conversão em queries analíticas
 *   * DECIMAL: Garante exatidão sem conversões, padrão contábil
 * - Dimensão: DECIMAL(18,2) = até 999.999.999.999.999,99 (cobre valores observados)
 * - Performance: Sem impacto significativo para volume de dados esperado
 * 
 * 3. TIPOS DE DADOS DE DATA: DATE e TIMESTAMP
 * 
 * JUSTIFICATIVA:
 * - Para datas simples (Data_Registro_ANS): DATE
 *   * Menor footprint (3 bytes vs 8 bytes TIMESTAMP)
 *   * Suficiente para armazenar apenas data (sem hora/minuto/segundo necessários)
 * - Para auditoria temporal (criação/atualização de registros): TIMESTAMP
 *   * Rastreabilidade automática com DEFAULT CURRENT_TIMESTAMP
 *   * Essencial para análise temporal de dados
 * - Evitar: VARCHAR para datas
 *   * Impede operações de comparação/interval nativas do BD
 *   * Aumenta footprint de armazenamento
 * 
 * 4. CHAVES PRIMÁRIAS E ÍNDICES
 * 
 * Justificativa:
 * - Chaves primárias: Garantem unicidade e facilitam joins
 * - Índices em colunas de busca frequente: CNPJ, Trimestre/Ano, UF
 * - Índice composto em (Trimestre, Ano) para queries temporais
 * - Índices em chaves estrangeiras para otimizar joins
 */

-- ============================================================================
-- TABELA 1: OPERADORAS (Dados Cadastrais)
-- ============================================================================
CREATE TABLE IF NOT EXISTS operadoras (
    operadora_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID único da operadora',
    cnpj VARCHAR(20) NOT NULL UNIQUE COMMENT 'CNPJ da operadora',
    razao_social VARCHAR(255) NOT NULL COMMENT 'Razão social da operadora',
    nome_fantasia VARCHAR(255) COMMENT 'Nome fantasia da operadora',
    modalidade VARCHAR(100) COMMENT 'Modalidade de atuação (Medicina de Grupo, Autogestão, etc)',
    logradouro VARCHAR(255) COMMENT 'Endereço - logradouro',
    numero VARCHAR(20) COMMENT 'Endereço - número',
    complemento VARCHAR(255) COMMENT 'Endereço - complemento',
    bairro VARCHAR(100) COMMENT 'Endereço - bairro',
    cidade VARCHAR(100) COMMENT 'Endereço - cidade',
    uf CHAR(2) COMMENT 'Endereço - UF (estado)',
    cep VARCHAR(20) COMMENT 'Endereço - CEP',
    ddd VARCHAR(5) COMMENT 'Telefone - DDD',
    telefone VARCHAR(20) COMMENT 'Telefone principal',
    fax VARCHAR(20) COMMENT 'Telefone - fax',
    email VARCHAR(255) COMMENT 'Endereço eletrônico',
    representante VARCHAR(255) COMMENT 'Nome do representante',
    cargo_representante VARCHAR(150) COMMENT 'Cargo do representante',
    regiao_comercializacao INT COMMENT 'Código da região de comercialização',
    data_registro_ans DATE COMMENT 'Data de registro na ANS',
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data de criação do registro no BD',
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data da última atualização',
    
    INDEX idx_cnpj (cnpj) COMMENT 'Índice para busca por CNPJ',
    INDEX idx_uf (uf) COMMENT 'Índice para filtros por estado',
    INDEX idx_modalidade (modalidade) COMMENT 'Índice para análises por modalidade'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
COMMENT='Dados cadastrais das operadoras de saúde (fonte: Relatorio_cadop.csv)';

-- ============================================================================
-- TABELA 2: DESPESAS_CONSOLIDADAS (Dados Detalhados de Despesas)
-- ============================================================================
CREATE TABLE IF NOT EXISTS despesas_consolidadas (
    despesa_id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID único da despesa',
    operadora_id INT NOT NULL COMMENT 'Referência à operadora (chave estrangeira)',
    cnpj VARCHAR(20) NOT NULL COMMENT 'CNPJ da operadora (desnormalização para facilidade de busca)',
    descricao_despesa TEXT NOT NULL COMMENT 'Descrição detalhada da despesa/contabilidade',
    trimestre TINYINT NOT NULL COMMENT 'Trimestre (1-4)',
    ano SMALLINT NOT NULL COMMENT 'Ano da despesa',
    valor_despesas DECIMAL(18,2) NOT NULL COMMENT 'Valor da despesa em reais (precisão de centavos)',
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data de criação do registro',
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Última atualização',
    
    CONSTRAINT fk_operadora FOREIGN KEY (operadora_id) 
        REFERENCES operadoras(operadora_id) 
        ON DELETE RESTRICT ON UPDATE CASCADE
        COMMENT 'Chave estrangeira: garante que só existe despesa para operadora conhecida',
    
    INDEX idx_operadora_id (operadora_id) COMMENT 'Índice para joins com operadoras',
    INDEX idx_cnpj (cnpj) COMMENT 'Índice para busca por CNPJ',
    INDEX idx_trimestre_ano (trimestre, ano) COMMENT 'Índice composto para queries temporais',
    INDEX idx_valor (valor_despesas) COMMENT 'Índice para agregações e ordenações',
    UNIQUE KEY uk_despesa_unica (operadora_id, descricao_despesa(100), trimestre, ano)
        COMMENT 'Garante que não existem duplicatas para mesma despesa/período'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
COMMENT='Despesas consolidadas de operadoras (fonte: consolidado_despesas.csv)';

-- ============================================================================
-- TABELA 3: DESPESAS_AGREGADAS (Dados Agregados e Análises)
-- ============================================================================
CREATE TABLE IF NOT EXISTS despesas_agregadas (
    agregado_id INT AUTO_INCREMENT PRIMARY KEY COMMENT 'ID único do agregado',
    razao_social VARCHAR(255) NOT NULL COMMENT 'Razão social/descrição da despesa',
    uf VARCHAR(10) COMMENT 'Unidade Federativa (ou SEM_UF se não especificado)',
    total_despesas DECIMAL(18,2) NOT NULL COMMENT 'Total de despesas agregadas',
    quantidade_registros INT NOT NULL COMMENT 'Quantidade de registros agregados',
    media_trimestral DECIMAL(18,2) COMMENT 'Média de despesas por trimestre',
    desvio_padrao DECIMAL(18,2) COMMENT 'Desvio padrão dos valores',
    menor_valor DECIMAL(18,2) COMMENT 'Menor valor individual',
    maior_valor DECIMAL(18,2) COMMENT 'Maior valor individual',
    data_calculo TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data do cálculo desta agregação',
    
    INDEX idx_uf (uf) COMMENT 'Índice para filtros por UF',
    INDEX idx_total_despesas (total_despesas) COMMENT 'Índice para ordenações por valor'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
COMMENT='Despesas agregadas para análises (fonte: despesas_agregadas.csv)';

-- ============================================================================
-- TABELA 4: DIMENSAO_TEMPO (Auxiliar para Análises Temporais)
-- ============================================================================
CREATE TABLE IF NOT EXISTS dimensao_tempo (
    periodo_id INT PRIMARY KEY COMMENT 'ID único (AAAAT onde AAAA=ano, T=trimestre)',
    ano SMALLINT NOT NULL COMMENT 'Ano',
    trimestre TINYINT NOT NULL COMMENT 'Trimestre (1-4)',
    data_inicio DATE COMMENT 'Data de início do trimestre',
    data_fim DATE COMMENT 'Data de fim do trimestre',
    descricao VARCHAR(50) COMMENT 'Descrição do período (ex: 1T2025)',
    
    UNIQUE KEY uk_ano_trimestre (ano, trimestre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci 
COMMENT='Dimensão temporal para análises (auxilia joins e agregações)';

-- ============================================================================
-- ÍNDICES ADICIONAIS PARA PERFORMANCE
-- ============================================================================
-- Índices para análises de picos temporais
CREATE INDEX idx_despesas_periodo ON despesas_consolidadas(ano, trimestre);
CREATE INDEX idx_despesas_operadora_periodo ON despesas_consolidadas(operadora_id, ano, trimestre);

-- Índice para busca de operadoras por estado (análises regionais)
CREATE INDEX idx_operadoras_uf_modalidade ON operadoras(uf, modalidade);

-- ============================================================================
-- VIEWS ÚTEIS PARA ANÁLISES
-- ============================================================================

-- View: Despesas por Operadora e Período
CREATE OR REPLACE VIEW vw_despesas_por_operadora_periodo AS
SELECT 
    o.operadora_id,
    o.cnpj,
    o.razao_social,
    o.uf,
    o.modalidade,
    dc.trimestre,
    dc.ano,
    COUNT(dc.despesa_id) as quantidade_despesas,
    SUM(dc.valor_despesas) as total_periodo,
    AVG(dc.valor_despesas) as media_periodo,
    MAX(dc.valor_despesas) as maior_despesa,
    MIN(dc.valor_despesas) as menor_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.cnpj, o.razao_social, o.uf, o.modalidade, 
         dc.trimestre, dc.ano
ORDER BY o.cnpj, dc.ano, dc.trimestre;

-- View: Comparativo por UF
CREATE OR REPLACE VIEW vw_despesas_por_uf AS
SELECT 
    o.uf,
    o.modalidade,
    COUNT(DISTINCT o.operadora_id) as quantidade_operadoras,
    COUNT(dc.despesa_id) as quantidade_registros,
    SUM(dc.valor_despesas) as total_despesas,
    AVG(dc.valor_despesas) as media_despesa,
    MAX(dc.valor_despesas) as maior_despesa,
    MIN(dc.valor_despesas) as menor_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE o.uf IS NOT NULL AND o.uf != ''
GROUP BY o.uf, o.modalidade
ORDER BY o.uf, o.modalidade;

-- ============================================================================
-- TRIGGERS PARA MANUTENÇÃO DE INTEGRIDADE
-- ============================================================================

-- Trigger: Validar trimestre ao inserir/atualizar despesa
DELIMITER $$
CREATE TRIGGER trg_valida_trimestre_antes_insercao
BEFORE INSERT ON despesas_consolidadas
FOR EACH ROW
BEGIN
    IF NEW.trimestre NOT IN (1, 2, 3, 4) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trimestre deve ser 1, 2, 3 ou 4';
    END IF;
    IF NEW.ano < 1900 OR NEW.ano > 2100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Ano inválido';
    END IF;
    IF NEW.valor_despesas < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Valor de despesa não pode ser negativo';
    END IF;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_valida_trimestre_antes_atualizacao
BEFORE UPDATE ON despesas_consolidadas
FOR EACH ROW
BEGIN
    IF NEW.trimestre NOT IN (1, 2, 3, 4) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Trimestre deve ser 1, 2, 3 ou 4';
    END IF;
    IF NEW.ano < 1900 OR NEW.ano > 2100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Ano inválido';
    END IF;
    IF NEW.valor_despesas < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Valor de despesa não pode ser negativo';
    END IF;
END$$
DELIMITER ;

-- ============================================================================
-- PROCEDURES PARA CARGA E MANUTENÇÃO DE DADOS
-- ============================================================================

-- Procedure: Atualizar dados de uma operadora
DELIMITER $$
CREATE PROCEDURE sp_atualizar_operadora(
    IN p_cnpj VARCHAR(20),
    IN p_email VARCHAR(255),
    IN p_representante VARCHAR(255),
    OUT p_sucesso BOOLEAN
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        SET p_sucesso = FALSE;
        ROLLBACK;
    END;
    
    START TRANSACTION;
    UPDATE operadoras 
    SET email = p_email,
        representante = p_representante
    WHERE cnpj = p_cnpj;
    
    IF ROW_COUNT() > 0 THEN
        SET p_sucesso = TRUE;
        COMMIT;
    ELSE
        SET p_sucesso = FALSE;
        ROLLBACK;
    END IF;
END$$
DELIMITER ;

-- Procedure: Inserir despesa com validações
DELIMITER $$
CREATE PROCEDURE sp_inserir_despesa(
    IN p_cnpj VARCHAR(20),
    IN p_descricao VARCHAR(500),
    IN p_trimestre TINYINT,
    IN p_ano SMALLINT,
    IN p_valor DECIMAL(18,2),
    OUT p_despesa_id BIGINT,
    OUT p_sucesso BOOLEAN
)
BEGIN
    DECLARE v_operadora_id INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        SET p_sucesso = FALSE;
        SET p_despesa_id = NULL;
        ROLLBACK;
    END;
    
    -- Buscar operadora
    SELECT operadora_id INTO v_operadora_id 
    FROM operadoras 
    WHERE cnpj = p_cnpj;
    
    IF v_operadora_id IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Operadora não encontrada';
    END IF;
    
    START TRANSACTION;
    INSERT INTO despesas_consolidadas (
        operadora_id, cnpj, descricao_despesa, trimestre, ano, valor_despesas
    ) VALUES (
        v_operadora_id, p_cnpj, p_descricao, p_trimestre, p_ano, p_valor
    );
    
    SET p_despesa_id = LAST_INSERT_ID();
    SET p_sucesso = TRUE;
    COMMIT;
END$$
DELIMITER ;

-- ============================================================================
-- INFORMAÇÕES DE CARREGAMENTO DE DADOS
-- ============================================================================
/*
 * Para carregar dados dos CSV, use os comandos abaixo:
 * 
 * 1. CARREGAR OPERADORAS (Relatorio_cadop.csv):
 * LOAD DATA LOCAL INFILE '/caminho/Relatorio_cadop.csv'
 * INTO TABLE operadoras
 * FIELDS TERMINATED BY ';'
 * ENCLOSED BY '"'
 * LINES TERMINATED BY '\n'
 * IGNORE 1 ROWS
 * (registro_operadora, cnpj, razao_social, nome_fantasia, modalidade, 
 *  logradouro, numero, complemento, bairro, cidade, uf, cep, ddd, 
 *  telefone, fax, email, representante, cargo_representante, 
 *  regiao_comercializacao, data_registro_ans);
 * 
 * 2. CARREGAR DESPESAS CONSOLIDADAS (consolidado_despesas.csv):
 * LOAD DATA LOCAL INFILE '/caminho/consolidado_despesas.csv'
 * INTO TABLE despesas_consolidadas
 * FIELDS TERMINATED BY ','
 * LINES TERMINATED BY '\n'
 * IGNORE 1 ROWS
 * (@cnpj, @descricao, @trimestre, @ano, @valor)
 * SET cnpj = @cnpj,
 *     operadora_id = (SELECT operadora_id FROM operadoras WHERE cnpj = @cnpj),
 *     descricao_despesa = @descricao,
 *     trimestre = @trimestre,
 *     ano = @ano,
 *     valor_despesas = @valor;
 * 
 * 3. CARREGAR DESPESAS AGREGADAS (despesas_agregadas.csv):
 * LOAD DATA LOCAL INFILE '/caminho/despesas_agregadas.csv'
 * INTO TABLE despesas_agregadas
 * FIELDS TERMINATED BY ','
 * LINES TERMINATED BY '\n'
 * IGNORE 1 ROWS
 * (razao_social, uf, total_despesas, quantidade_registros, 
 *  media_trimestral, desvio_padrao, menor_valor, maior_valor);
 */

-- ============================================================================
-- EXEMPLOS DE QUERIES ANALÍTICAS
-- ============================================================================
/*
 * 1. Operadoras com maior valor de despesas:
 * SELECT o.razao_social, SUM(dc.valor_despesas) as total
 * FROM operadoras o
 * JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.operadora_id, o.razao_social
 * ORDER BY total DESC LIMIT 10;
 * 
 * 2. Despesas por estado e período:
 * SELECT o.uf, dc.ano, dc.trimestre, SUM(dc.valor_despesas) as total
 * FROM operadoras o
 * JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.uf, dc.ano, dc.trimestre
 * ORDER BY dc.ano, dc.trimestre, o.uf;
 * 
 * 3. Crescimento trimestral:
 * SELECT dc.ano, dc.trimestre, SUM(dc.valor_despesas) as total_periodo
 * FROM despesas_consolidadas dc
 * GROUP BY dc.ano, dc.trimestre
 * ORDER BY dc.ano, dc.trimestre;
 * 
 * 4. Operadoras por modalidade:
 * SELECT o.modalidade, COUNT(*) as quantidade, SUM(dc.valor_despesas) as total
 * FROM operadoras o
 * LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.modalidade
 * ORDER BY total DESC;
 */

-- ============================================================================
-- FIM DO SCRIPT
-- ============================================================================
