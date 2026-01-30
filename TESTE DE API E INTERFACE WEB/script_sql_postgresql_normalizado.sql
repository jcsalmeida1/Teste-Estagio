-- ============================================================================
-- SCRIPT SQL PARA PostgreSQL 10.0+ - DESPESAS OPERADORAS DE SAÚDE
-- ============================================================================
-- Autor: Sistema de Análise de Dados
-- Data: 2025-01-29
-- Descrição: Script DDL para estruturar dados de despesas de operadoras de saúde
-- Compatibilidade: PostgreSQL 10.0+
-- ============================================================================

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
 * 2. TIPOS DE DADOS MONETÁRIOS: NUMERIC(18,2)
 * 
 * JUSTIFICATIVA:
 * - Escolha: NUMERIC(18,2) em vez de DOUBLE PRECISION ou INTEGER
 * - Razão: Precisão exata para operações financeiras (até 2 casas decimais)
 *   * DOUBLE PRECISION: Pode perder precisão em valores muito grandes
 *   * INTEGER (centavos): Requer conversão em queries analíticas
 *   * NUMERIC: Armazena exatamente como especificado, padrão financeiro
 * - Dimensão: NUMERIC(18,2) = até 999.999.999.999.999,99 (cobre valores observados)
 * - Performance: Sem impacto significativo para volume de dados esperado
 *   PostgreSQL otimiza NUMERIC de forma eficiente
 * 
 * 3. TIPOS DE DADOS DE DATA: DATE e TIMESTAMP
 * 
 * JUSTIFICATIVA:
 * - Para datas simples (Data_Registro_ANS): DATE
 *   * Menor footprint (4 bytes vs 8 bytes TIMESTAMP)
 *   * Suficiente para armazenar apenas data
 * - Para auditoria temporal (criação/atualização): TIMESTAMP WITH TIME ZONE
 *   * Rastreabilidade automática com DEFAULT CURRENT_TIMESTAMP
 *   * WITH TIME ZONE garante consistência em ambientes distribuídos
 *   * Essencial para análise temporal de dados
 * - Evitar: VARCHAR ou TEXT para datas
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
 * - Uso de SERIAL/BIGSERIAL para IDs (melhor performance que UUID para este volume)
 * 
 * 5. PARTICIONAMENTO (Consideração Futura)
 * 
 * Nota: Para volumes futuros acima de 50M registros, considerar:
 * - Particionamento de despesas_consolidadas por ANO
 * - Melhoraria significativamente performance de queries com filtro temporal
 */

-- ============================================================================
-- CRIAR SCHEMA
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS saude_operadoras;
SET search_path TO saude_operadoras, public;

-- ============================================================================
-- EXTENSÕES NECESSÁRIAS
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- TABELA 1: OPERADORAS (Dados Cadastrais)
-- ============================================================================
CREATE TABLE IF NOT EXISTS operadoras (
    operadora_id SERIAL PRIMARY KEY,
    cnpj VARCHAR(20) NOT NULL UNIQUE,
    razao_social VARCHAR(255) NOT NULL,
    nome_fantasia VARCHAR(255),
    modalidade VARCHAR(100),
    logradouro VARCHAR(255),
    numero VARCHAR(20),
    complemento VARCHAR(255),
    bairro VARCHAR(100),
    cidade VARCHAR(100),
    uf CHAR(2),
    cep VARCHAR(20),
    ddd VARCHAR(5),
    telefone VARCHAR(20),
    fax VARCHAR(20),
    email VARCHAR(255),
    representante VARCHAR(255),
    cargo_representante VARCHAR(150),
    regiao_comercializacao INT,
    data_registro_ans DATE,
    data_criacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Comentários descritivos
COMMENT ON TABLE operadoras IS 'Dados cadastrais das operadoras de saúde (fonte: Relatorio_cadop.csv)';
COMMENT ON COLUMN operadoras.operadora_id IS 'ID único da operadora';
COMMENT ON COLUMN operadoras.cnpj IS 'CNPJ da operadora';
COMMENT ON COLUMN operadoras.razao_social IS 'Razão social da operadora';
COMMENT ON COLUMN operadoras.modalidade IS 'Modalidade de atuação (Medicina de Grupo, Autogestão, etc)';
COMMENT ON COLUMN operadoras.uf IS 'Unidade Federativa (estado)';
COMMENT ON COLUMN operadoras.data_registro_ans IS 'Data de registro na ANS';
COMMENT ON COLUMN operadoras.data_criacao IS 'Timestamp de criação do registro no BD';
COMMENT ON COLUMN operadoras.data_atualizacao IS 'Timestamp da última atualização';

-- Índices para operadoras
CREATE INDEX idx_operadoras_cnpj ON operadoras(cnpj);
CREATE INDEX idx_operadoras_uf ON operadoras(uf);
CREATE INDEX idx_operadoras_modalidade ON operadoras(modalidade);
CREATE INDEX idx_operadoras_uf_modalidade ON operadoras(uf, modalidade);

-- ============================================================================
-- TABELA 2: DESPESAS_CONSOLIDADAS (Dados Detalhados de Despesas)
-- ============================================================================
CREATE TABLE IF NOT EXISTS despesas_consolidadas (
    despesa_id BIGSERIAL PRIMARY KEY,
    operadora_id INT NOT NULL,
    cnpj VARCHAR(20) NOT NULL,
    descricao_despesa TEXT NOT NULL,
    trimestre SMALLINT NOT NULL CHECK (trimestre >= 1 AND trimestre <= 4),
    ano SMALLINT NOT NULL CHECK (ano >= 1900 AND ano <= 2100),
    valor_despesas NUMERIC(18,2) NOT NULL CHECK (valor_despesas >= 0),
    data_criacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_despesas_operadora FOREIGN KEY (operadora_id)
        REFERENCES operadoras(operadora_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    
    CONSTRAINT uk_despesa_unica UNIQUE (operadora_id, descricao_despesa, trimestre, ano)
);

-- Comentários descritivos
COMMENT ON TABLE despesas_consolidadas IS 'Despesas consolidadas de operadoras (fonte: consolidado_despesas.csv)';
COMMENT ON COLUMN despesas_consolidadas.despesa_id IS 'ID único da despesa';
COMMENT ON COLUMN despesas_consolidadas.operadora_id IS 'Referência à operadora (chave estrangeira)';
COMMENT ON COLUMN despesas_consolidadas.cnpj IS 'CNPJ da operadora (desnormalização para facilidade de busca)';
COMMENT ON COLUMN despesas_consolidadas.descricao_despesa IS 'Descrição detalhada da despesa/contabilidade';
COMMENT ON COLUMN despesas_consolidadas.trimestre IS 'Trimestre (1-4)';
COMMENT ON COLUMN despesas_consolidadas.ano IS 'Ano da despesa';
COMMENT ON COLUMN despesas_consolidadas.valor_despesas IS 'Valor da despesa em reais (precisão de centavos)';

-- Índices para despesas
CREATE INDEX idx_despesas_operadora_id ON despesas_consolidadas(operadora_id);
CREATE INDEX idx_despesas_cnpj ON despesas_consolidadas(cnpj);
CREATE INDEX idx_despesas_trimestre_ano ON despesas_consolidadas(trimestre, ano);
CREATE INDEX idx_despesas_valor ON despesas_consolidadas(valor_despesas);
CREATE INDEX idx_despesas_operadora_periodo ON despesas_consolidadas(operadora_id, ano, trimestre);
CREATE INDEX idx_despesas_ano_trimestre ON despesas_consolidadas(ano, trimestre);

-- ============================================================================
-- TABELA 3: DESPESAS_AGREGADAS (Dados Agregados e Análises)
-- ============================================================================
CREATE TABLE IF NOT EXISTS despesas_agregadas (
    agregado_id SERIAL PRIMARY KEY,
    razao_social VARCHAR(255) NOT NULL,
    uf VARCHAR(10),
    total_despesas NUMERIC(18,2) NOT NULL,
    quantidade_registros INT NOT NULL,
    media_trimestral NUMERIC(18,2),
    desvio_padrao NUMERIC(18,2),
    menor_valor NUMERIC(18,2),
    maior_valor NUMERIC(18,2),
    data_calculo TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Comentários descritivos
COMMENT ON TABLE despesas_agregadas IS 'Despesas agregadas para análises (fonte: despesas_agregadas.csv)';
COMMENT ON COLUMN despesas_agregadas.agregado_id IS 'ID único do agregado';
COMMENT ON COLUMN despesas_agregadas.razao_social IS 'Razão social/descrição da despesa';
COMMENT ON COLUMN despesas_agregadas.uf IS 'Unidade Federativa (ou SEM_UF se não especificado)';
COMMENT ON COLUMN despesas_agregadas.total_despesas IS 'Total de despesas agregadas';
COMMENT ON COLUMN despesas_agregadas.quantidade_registros IS 'Quantidade de registros agregados';

-- Índices para despesas agregadas
CREATE INDEX idx_agregadas_uf ON despesas_agregadas(uf);
CREATE INDEX idx_agregadas_total_despesas ON despesas_agregadas(total_despesas);

-- ============================================================================
-- TABELA 4: DIMENSAO_TEMPO (Auxiliar para Análises Temporais)
-- ============================================================================
CREATE TABLE IF NOT EXISTS dimensao_tempo (
    periodo_id INT PRIMARY KEY,
    ano SMALLINT NOT NULL,
    trimestre SMALLINT NOT NULL,
    data_inicio DATE,
    data_fim DATE,
    descricao VARCHAR(50),
    
    UNIQUE (ano, trimestre)
);

-- Comentários descritivos
COMMENT ON TABLE dimensao_tempo IS 'Dimensão temporal para análises (auxilia joins e agregações)';

-- ============================================================================
-- TABELA 5: AUDITORIA_ALTERACOES (Log de Alterações)
-- ============================================================================
CREATE TABLE IF NOT EXISTS auditoria_alteracoes (
    auditoria_id BIGSERIAL PRIMARY KEY,
    tabela_alvo VARCHAR(100) NOT NULL,
    operacao VARCHAR(10) NOT NULL, -- INSERT, UPDATE, DELETE
    id_registro INT,
    usuario VARCHAR(255),
    dados_antigos JSONB,
    dados_novos JSONB,
    data_alteracao TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ip_origem INET
);

-- Índices para auditoria
CREATE INDEX idx_auditoria_tabela ON auditoria_alteracoes(tabela_alvo);
CREATE INDEX idx_auditoria_data ON auditoria_alteracoes(data_alteracao);
CREATE INDEX idx_auditoria_operacao ON auditoria_alteracoes(operacao);

-- ============================================================================
-- FUNÇÕES PARA MANUTENÇÃO DE INTEGRIDADE
-- ============================================================================

-- Função: Atualizar data_atualizacao automaticamente
CREATE OR REPLACE FUNCTION atualizar_data_atualizacao()
RETURNS TRIGGER AS $$
BEGIN
    NEW.data_atualizacao = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger: Atualizar data_atualizacao em operadoras
CREATE TRIGGER trg_operadoras_data_atualizacao
BEFORE UPDATE ON operadoras
FOR EACH ROW
EXECUTE FUNCTION atualizar_data_atualizacao();

-- Trigger: Atualizar data_atualizacao em despesas_consolidadas
CREATE TRIGGER trg_despesas_data_atualizacao
BEFORE UPDATE ON despesas_consolidadas
FOR EACH ROW
EXECUTE FUNCTION atualizar_data_atualizacao();

-- ============================================================================
-- FUNÇÕES PARA VALIDAÇÃO
-- ============================================================================

-- Função: Validar CNPJ
CREATE OR REPLACE FUNCTION validar_cnpj(p_cnpj VARCHAR)
RETURNS BOOLEAN AS $$
BEGIN
    -- Validação simples: CNPJ deve ter 14 dígitos ou formato com pontuação
    RETURN (p_cnpj ~ '^\d{14}$' OR p_cnpj ~ '^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$');
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Função: Validar trimestre
CREATE OR REPLACE FUNCTION validar_trimestre(p_trimestre INT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN (p_trimestre >= 1 AND p_trimestre <= 4);
END;
$$ LANGUAGE plpgsql IMMUTABLE;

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
    COUNT(dc.despesa_id)::INT as quantidade_despesas,
    SUM(dc.valor_despesas) as total_periodo,
    AVG(dc.valor_despesas) as media_periodo,
    MAX(dc.valor_despesas) as maior_despesa,
    MIN(dc.valor_despesas) as menor_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.cnpj, o.razao_social, o.uf, o.modalidade, 
         dc.trimestre, dc.ano
ORDER BY o.cnpj, dc.ano, dc.trimestre;

COMMENT ON VIEW vw_despesas_por_operadora_periodo IS 'Agregação de despesas por operadora e período trimestral';

-- View: Comparativo por UF
CREATE OR REPLACE VIEW vw_despesas_por_uf AS
SELECT 
    o.uf,
    o.modalidade,
    COUNT(DISTINCT o.operadora_id)::INT as quantidade_operadoras,
    COUNT(dc.despesa_id)::INT as quantidade_registros,
    SUM(dc.valor_despesas) as total_despesas,
    AVG(dc.valor_despesas) as media_despesa,
    MAX(dc.valor_despesas) as maior_despesa,
    MIN(dc.valor_despesas) as menor_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE o.uf IS NOT NULL AND o.uf != ''
GROUP BY o.uf, o.modalidade
ORDER BY o.uf, o.modalidade;

COMMENT ON VIEW vw_despesas_por_uf IS 'Agregação de despesas por estado e modalidade';

-- View: Série Temporal de Despesas
CREATE OR REPLACE VIEW vw_serie_temporal_despesas AS
SELECT 
    dc.ano,
    dc.trimestre,
    SUM(dc.valor_despesas) as total_periodo,
    COUNT(dc.despesa_id)::INT as quantidade_registros,
    AVG(dc.valor_despesas) as media_periodo,
    (DENSE_RANK() OVER (ORDER BY dc.ano, dc.trimestre))::INT as periodo_sequencia
FROM despesas_consolidadas dc
GROUP BY dc.ano, dc.trimestre
ORDER BY dc.ano, dc.trimestre;

COMMENT ON VIEW vw_serie_temporal_despesas IS 'Série temporal de despesas para análise de tendências';

-- ============================================================================
-- PROCEDURES (FUNÇÕES COM RETORNO)
-- ============================================================================

-- Procedure: Atualizar dados de uma operadora
CREATE OR REPLACE PROCEDURE sp_atualizar_operadora(
    p_cnpj VARCHAR,
    p_email VARCHAR,
    p_representante VARCHAR,
    OUT p_sucesso BOOLEAN,
    OUT p_mensagem VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    p_sucesso := FALSE;
    p_mensagem := '';
    
    UPDATE operadoras 
    SET email = p_email,
        representante = p_representante
    WHERE cnpj = p_cnpj;
    
    IF FOUND THEN
        p_sucesso := TRUE;
        p_mensagem := 'Operadora atualizada com sucesso';
    ELSE
        p_sucesso := FALSE;
        p_mensagem := 'Operadora não encontrada';
    END IF;
    
EXCEPTION WHEN OTHERS THEN
    p_sucesso := FALSE;
    p_mensagem := 'Erro ao atualizar operadora: ' || SQLERRM;
END;
$$;

-- Procedure: Inserir despesa com validações
CREATE OR REPLACE PROCEDURE sp_inserir_despesa(
    p_cnpj VARCHAR,
    p_descricao VARCHAR,
    p_trimestre INT,
    p_ano INT,
    p_valor NUMERIC,
    OUT p_despesa_id BIGINT,
    OUT p_sucesso BOOLEAN,
    OUT p_mensagem VARCHAR
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_operadora_id INT;
BEGIN
    p_sucesso := FALSE;
    p_despesa_id := NULL;
    p_mensagem := '';
    
    -- Validar trimestre
    IF NOT validar_trimestre(p_trimestre) THEN
        p_mensagem := 'Trimestre deve ser entre 1 e 4';
        RETURN;
    END IF;
    
    -- Buscar operadora
    SELECT operadora_id INTO v_operadora_id 
    FROM operadoras 
    WHERE cnpj = p_cnpj;
    
    IF v_operadora_id IS NULL THEN
        p_mensagem := 'Operadora não encontrada';
        RETURN;
    END IF;
    
    -- Validar valor
    IF p_valor < 0 THEN
        p_mensagem := 'Valor de despesa não pode ser negativo';
        RETURN;
    END IF;
    
    -- Inserir despesa
    INSERT INTO despesas_consolidadas (
        operadora_id, cnpj, descricao_despesa, trimestre, ano, valor_despesas
    ) VALUES (
        v_operadora_id, p_cnpj, p_descricao, p_trimestre, p_ano, p_valor
    )
    RETURNING despesa_id INTO p_despesa_id;
    
    p_sucesso := TRUE;
    p_mensagem := 'Despesa inserida com sucesso';
    
EXCEPTION WHEN unique_violation THEN
    p_mensagem := 'Despesa duplicada para este período';
    p_sucesso := FALSE;
EXCEPTION WHEN OTHERS THEN
    p_mensagem := 'Erro ao inserir despesa: ' || SQLERRM;
    p_sucesso := FALSE;
END;
$$;

-- Procedure: Gerar Relatório de Despesas por Período
CREATE OR REPLACE FUNCTION fn_relatorio_despesas_periodo(
    p_ano INT,
    p_trimestre INT
)
RETURNS TABLE (
    razao_social VARCHAR,
    uf CHAR,
    modalidade VARCHAR,
    total_despesas NUMERIC,
    quantidade_registros BIGINT
)
LANGUAGE SQL
AS $$
SELECT 
    o.razao_social,
    o.uf,
    o.modalidade,
    SUM(dc.valor_despesas),
    COUNT(dc.despesa_id)
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE (p_ano IS NULL OR dc.ano = p_ano)
  AND (p_trimestre IS NULL OR dc.trimestre = p_trimestre)
GROUP BY o.operadora_id, o.razao_social, o.uf, o.modalidade
ORDER BY o.razao_social;
$$;

-- ============================================================================
-- INFORMAÇÕES DE CARREGAMENTO DE DADOS
-- ============================================================================
/*
 * Para carregar dados dos CSV em PostgreSQL, use os comandos abaixo:
 * 
 * 1. CARREGAR OPERADORAS (Relatorio_cadop.csv - com separador ;):
 * \COPY saude_operadoras.operadoras(
 *     cnpj, razao_social, nome_fantasia, modalidade, logradouro, numero,
 *     complemento, bairro, cidade, uf, cep, ddd, telefone, fax, email,
 *     representante, cargo_representante, regiao_comercializacao, data_registro_ans
 * ) FROM '/caminho/Relatorio_cadop.csv' 
 * WITH (FORMAT csv, DELIMITER ';', ENCODING 'UTF-8', QUOTE '"', ESCAPE '"');
 * 
 * 2. CARREGAR DESPESAS CONSOLIDADAS (consolidado_despesas.csv - com separador ,):
 * \COPY saude_operadoras.despesas_consolidadas(
 *     cnpj, descricao_despesa, trimestre, ano, valor_despesas
 * ) FROM '/caminho/consolidado_despesas.csv'
 * WITH (FORMAT csv, DELIMITER ',', ENCODING 'UTF-8');
 * 
 * Após carregar despesas, atualizar operadora_id:
 * UPDATE saude_operadoras.despesas_consolidadas dc
 * SET operadora_id = o.operadora_id
 * FROM saude_operadoras.operadoras o
 * WHERE dc.cnpj = o.cnpj;
 * 
 * 3. CARREGAR DESPESAS AGREGADAS (despesas_agregadas.csv - com separador ,):
 * \COPY saude_operadoras.despesas_agregadas(
 *     razao_social, uf, total_despesas, quantidade_registros,
 *     media_trimestral, desvio_padrao, menor_valor, maior_valor
 * ) FROM '/caminho/despesas_agregadas.csv'
 * WITH (FORMAT csv, DELIMITER ',', ENCODING 'UTF-8');
 */

-- ============================================================================
-- EXEMPLOS DE QUERIES ANALÍTICAS
-- ============================================================================
/*
 * 1. Operadoras com maior valor de despesas:
 * SELECT o.razao_social, SUM(dc.valor_despesas) as total
 * FROM saude_operadoras.operadoras o
 * JOIN saude_operadoras.despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.operadora_id, o.razao_social
 * ORDER BY total DESC LIMIT 10;
 * 
 * 2. Despesas por estado e período:
 * SELECT o.uf, dc.ano, dc.trimestre, SUM(dc.valor_despesas) as total
 * FROM saude_operadoras.operadoras o
 * JOIN saude_operadoras.despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.uf, dc.ano, dc.trimestre
 * ORDER BY dc.ano, dc.trimestre, o.uf;
 * 
 * 3. Crescimento trimestral:
 * SELECT dc.ano, dc.trimestre, SUM(dc.valor_despesas) as total_periodo
 * FROM saude_operadoras.despesas_consolidadas dc
 * GROUP BY dc.ano, dc.trimestre
 * ORDER BY dc.ano, dc.trimestre;
 * 
 * 4. Operadoras por modalidade:
 * SELECT o.modalidade, COUNT(*) as quantidade, SUM(dc.valor_despesas) as total
 * FROM saude_operadoras.operadoras o
 * LEFT JOIN saude_operadoras.despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
 * GROUP BY o.modalidade
 * ORDER BY total DESC;
 * 
 * 5. Usar view de série temporal:
 * SELECT * FROM saude_operadoras.vw_serie_temporal_despesas
 * ORDER BY ano DESC, trimestre DESC;
 */

-- ============================================================================
-- PERMISSÕES E SEGURANÇA
-- ============================================================================
/*
 * Criar usuário de aplicação com permissões limitadas:
 * 
 * CREATE USER app_saude WITH PASSWORD 'senha_segura_aqui';
 * 
 * -- Permissões mínimas para leitura:
 * GRANT CONNECT ON DATABASE despesas_saude TO app_saude;
 * GRANT USAGE ON SCHEMA saude_operadoras TO app_saude;
 * GRANT SELECT ON ALL TABLES IN SCHEMA saude_operadoras TO app_saude;
 * GRANT SELECT ON ALL SEQUENCES IN SCHEMA saude_operadoras TO app_saude;
 * 
 * -- Permissões para inserção/atualização:
 * GRANT INSERT, UPDATE ON saude_operadoras.operadoras TO app_saude;
 * GRANT INSERT, UPDATE ON saude_operadoras.despesas_consolidadas TO app_saude;
 * 
 * -- Permissões para procedures:
 * GRANT EXECUTE ON PROCEDURE saude_operadoras.sp_atualizar_operadora TO app_saude;
 * GRANT EXECUTE ON PROCEDURE saude_operadoras.sp_inserir_despesa TO app_saude;
 * GRANT EXECUTE ON FUNCTION saude_operadoras.fn_relatorio_despesas_periodo TO app_saude;
 */

-- ============================================================================
-- FIM DO SCRIPT
-- ============================================================================
