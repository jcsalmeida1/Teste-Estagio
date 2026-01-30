# 🗄️ Configuração do Banco de Dados

## 📋 Pré-requisitos

- MySQL Server 8.0+
- O banco de dados `despesas_operadoras` deve estar criado e importado
- Usuário com acesso ao banco

## 🔧 Estrutura das Tabelas

### Tabela: `operadoras`

Armazena informações das operadoras de saúde.

```sql
CREATE TABLE operadoras (
    operadora_id INT AUTO_INCREMENT PRIMARY KEY,
    cnpj VARCHAR(20) UNIQUE NOT NULL,
    razao_social VARCHAR(255) NOT NULL,
    modalidade VARCHAR(100),
    uf VARCHAR(2) NOT NULL,
    data_registro_ans DATE,
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_cnpj (cnpj),
    INDEX idx_uf (uf)
);
```

**Colunas:**
- `operadora_id`: Identificador único
- `cnpj`: CNPJ da operadora (único)
- `razao_social`: Nome comercial
- `modalidade`: Tipo de operadora (Seguro Saúde, Plano de Saúde, etc)
- `uf`: Estado (AC, AL, AP, AM, BA, CE, DF, ES, GO, MA, MT, MS, MG, PA, PB, PR, PE, PI, RJ, RN, RS, RO, RR, SC, SP, SE, TO)
- `data_registro_ans`: Data de registro na ANS
- `data_criacao`: Data de inserção no banco

---

### Tabela: `despesas_consolidadas`

Armazena o histórico de despesas das operadoras.

```sql
CREATE TABLE despesas_consolidadas (
    despesa_id INT AUTO_INCREMENT PRIMARY KEY,
    operadora_id INT NOT NULL,
    descricao_despesa VARCHAR(500),
    trimestre INT CHECK (trimestre IN (1, 2, 3)),
    ano INT,
    valor_despesas DECIMAL(20,4),
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (operadora_id) REFERENCES operadoras(operadora_id),
    INDEX idx_operadora (operadora_id),
    INDEX idx_ano_trimestre (ano, trimestre),
    UNIQUE KEY unique_despesa (operadora_id, descricao_despesa, trimestre, ano)
);
```

**Colunas:**
- `despesa_id`: Identificador único
- `operadora_id`: Referência à tabela operadoras
- `descricao_despesa`: Descrição da despesa
- `trimestre`: Trimestre (1, 2 ou 3)
- `ano`: Ano da despesa
- `valor_despesas`: Valor em decimal com 4 casas
- `data_criacao`: Data de inserção

---

### Tabelas de Suporte

#### `log_importacao`
Registra erros durante importação de dados.

#### `id_consolidado_mapping`
Mapeia IDs do consolidado_despesas para operadora_id real.

---

## 📥 Importação de Dados

### Passo 1: Preparar Banco

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS despesas_operadoras CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

### Passo 2: Importar Script SQL

Execute o script de importação fornecido:

```bash
# Windows
mysql -u root -p despesas_operadoras < importacao_mysql_8_0_CORRIGIDA.sql

# Linux/macOS
mysql -u root -p despesas_operadoras < importacao_mysql_8_0_CORRIGIDA.sql
```

### Passo 3: Verificar Importação

```bash
mysql -u root -p despesas_operadoras
```

Dentro do MySQL:
```sql
-- Contar operadoras
SELECT COUNT(*) as total_operadoras FROM operadoras;

-- Contar despesas
SELECT COUNT(*) as total_despesas FROM despesas_consolidadas;

-- Ver primeiras operadoras
SELECT * FROM operadoras LIMIT 5;

-- Ver despesas por ano
SELECT ano, COUNT(*) as quantidade, SUM(valor_despesas) as total
FROM despesas_consolidadas
GROUP BY ano
ORDER BY ano DESC;
```

---

## 🔍 Queries Úteis para Análise

### Operadoras com Maiores Despesas

```sql
SELECT 
    o.cnpj,
    o.razao_social,
    o.uf,
    COUNT(dc.despesa_id) as quantidade_despesas,
    SUM(dc.valor_despesas) as total_despesas,
    AVG(dc.valor_despesas) as media_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.operadora_id, o.cnpj, o.razao_social, o.uf
ORDER BY total_despesas DESC
LIMIT 10;
```

### Despesas por Estado

```sql
SELECT 
    o.uf,
    COUNT(DISTINCT o.operadora_id) as quantidade_operadoras,
    COUNT(dc.despesa_id) as quantidade_despesas,
    SUM(dc.valor_despesas) as total_despesas
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
GROUP BY o.uf
ORDER BY total_despesas DESC;
```

### Despesas por Ano e Trimestre

```sql
SELECT 
    ano,
    trimestre,
    COUNT(*) as quantidade_despesas,
    SUM(valor_despesas) as total_despesas,
    AVG(valor_despesas) as media_despesa
FROM despesas_consolidadas
GROUP BY ano, trimestre
ORDER BY ano DESC, trimestre DESC;
```

### Operadora com Detalhes Completos

```sql
SELECT 
    o.*,
    COUNT(dc.despesa_id) as total_despesas,
    SUM(dc.valor_despesas) as total_gasto,
    AVG(dc.valor_despesas) as media_despesa
FROM operadoras o
LEFT JOIN despesas_consolidadas dc ON o.operadora_id = dc.operadora_id
WHERE o.cnpj = '12345678000190'
GROUP BY o.operadora_id;
```

### Despesas de Uma Operadora Filtradas

```sql
SELECT 
    dc.*,
    o.razao_social,
    o.cnpj
FROM despesas_consolidadas dc
JOIN operadoras o ON dc.operadora_id = o.operadora_id
WHERE o.cnpj = '12345678000190'
  AND dc.ano = 2023
  AND dc.trimestre = 1
ORDER BY dc.valor_despesas DESC;
```

---

## 🔐 Gerenciamento de Usuários

### Criar Usuário com Permissões Limitadas

```sql
-- Criar usuário para aplicação
CREATE USER 'app_user'@'localhost' IDENTIFIED BY 'senha_segura_123';

-- Conceder permissões
GRANT SELECT ON despesas_operadoras.* TO 'app_user'@'localhost';

-- Aplicar mudanças
FLUSH PRIVILEGES;
```

### Criar Usuário com Mais Permissões (Desenvolvimento)

```sql
CREATE USER 'dev_user'@'localhost' IDENTIFIED BY 'senha_dev_123';
GRANT ALL PRIVILEGES ON despesas_operadoras.* TO 'dev_user'@'localhost';
FLUSH PRIVILEGES;
```

---

## 🔄 Manutenção do Banco

### Verificar Índices

```sql
SHOW INDEXES FROM operadoras;
SHOW INDEXES FROM despesas_consolidadas;
```

### Otimizar Tabelas

```sql
OPTIMIZE TABLE operadoras;
OPTIMIZE TABLE despesas_consolidadas;
```

### Ver Uso de Espaço

```sql
SELECT 
    table_name,
    ROUND(((data_length + index_length) / 1024 / 1024), 2) as size_mb
FROM information_schema.TABLES
WHERE table_schema = 'despesas_operadoras'
ORDER BY (data_length + index_length) DESC;
```

### Criar Backup

```bash
# Windows
mysqldump -u root -p despesas_operadoras > backup_despesas.sql

# Linux/macOS
mysqldump -u root -p despesas_operadoras > backup_despesas.sql
```

### Restaurar de Backup

```bash
mysql -u root -p despesas_operadoras < backup_despesas.sql
```

---

## 🐛 Solução de Problemas

### Erro: Access Denied

```bash
# Verificar credenciais
mysql -u root -p -e "SHOW GRANTS FOR 'root'@'localhost';"
```

### Erro: Database doesn't exist

```bash
# Verificar bancos disponíveis
mysql -u root -p -e "SHOW DATABASES;"

# Recriar banco
mysql -u root -p -e "CREATE DATABASE despesas_operadoras CHARACTER SET utf8mb4;"
```

### Erro: Connection timed out

1. Verifique se MySQL está rodando
2. Verifique as credenciais no arquivo `.env`
3. Verifique se 3306 está aberto (padrão)

### Performance Lenta

1. Verificar índices: `SHOW INDEXES FROM despesas_consolidadas;`
2. Analisar query: `EXPLAIN SELECT ...`
3. Criar índices se necessário

---

## 📊 Exemplo de Dados

### Exemplo: Operadora

```
operadora_id: 1
cnpj: 12.345.678/0001-90
razao_social: Operadora X Saúde LTDA
modalidade: Seguro Saúde
uf: SP
data_registro_ans: 2015-03-20
data_criacao: 2023-01-15
```

### Exemplo: Despesa

```
despesa_id: 123
operadora_id: 1
descricao_despesa: Despesas Administrativas
trimestre: 1
ano: 2023
valor_despesas: 50000.0000
data_criacao: 2023-01-20
```

---

## 🔗 Relacionamentos

```
operadoras (1) ────── (N) despesas_consolidadas
  └─ operadora_id ─────→ operadora_id
```

Uma operadora pode ter muitas despesas registradas.

---

## 📈 Estatísticas de Exemplo

```
Total de Operadoras: 150
Total de Despesas: 2.000
Total de Despesas (valor): R$ 150.000.000,00
Média por Despesa: R$ 75.000,00
Maior Despesa: R$ 500.000,00
Menor Despesa: R$ 1.000,00
```

---

## ⚙️ Configuração da API

No arquivo `api_server/.env`, configure:

```env
DB_HOST=localhost
DB_USER=app_user
DB_PASSWORD=senha_segura_123
DB_NAME=despesas_operadoras
DB_PORT=3306
```

---

## ✅ Checklist de Configuração

- [ ] MySQL 8.0+ instalado e rodando
- [ ] Banco `despesas_operadoras` criado
- [ ] Script SQL importado
- [ ] Dados verificados com queries
- [ ] Usuário/senha configurado em `.env`
- [ ] Conexão testada de `api_server/database.py`
- [ ] API respondendo em `http://localhost:8000/api/health`

---

**Quando todos os itens estiverem marcados, seu banco está pronto!** ✨
