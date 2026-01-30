# Validação de Dados - Teste de Transformação e Validação

## Visão Geral

Este projeto implementa um sistema robusto de validação de dados para um arquivo CSV de despesas consolidadas. O código valida:

- **CNPJs** (formato e dígitos verificadores)
- **Valores numéricos** (devem ser positivos)
- **Razão Social** (não vazia e válida)

## Estrutura do Projeto

```
.
├── validacao_dados.py                    # Script principal de validação
├── consolidado_despesas.csv              # Arquivo de entrada
├── consolidado_despesas_validado.csv     # CSV com status de validação (gerado)
├── relatorio_validacao.txt               # Relatório detalhado (gerado)
├── relatorio_inconsistencias.txt         # Relatório de inconsistências (existente)
└── README.md                             # Este arquivo
```

## Como Executar

### Pré-requisitos
- Python 3.7+
- Nenhuma biblioteca externa necessária (usa apenas stdlib)

### Execução
```bash
python validacao_dados.py
```

### Saída
O script gera:
1. **Relatório textual** (`relatorio_validacao.txt`) - Detalhes completos de validação
2. **CSV processado** (`consolidado_despesas_validado.csv`) - Dados com status de validação

## Estratégia Escolhida para CNPJs Inválidos: **QUARENTENA (Isolamento)**

### O que é?
Registros com CNPJs inválidos são separados em uma categoria especial (**QUARENTENA**) onde:
- ✗ Não são considerados válidos para processamento
- ⚠️ Mantêm os dados disponíveis para análise
- 🔍 São claramente identificados no relatório

### Por que essa estratégia?

#### 1. **Rejeição Total**
```
PRÓs:
  ✓ Simples implementar
  ✓ Garante 100% de conformidade CNPJ
  ✓ Sem ambiguidade

CONTRAs:
  ✗ Perde dados potencialmente válidos
  ✗ Não permite análise posterior
  ✗ Rígido - sem oportunidade de correção
  ✗ Alto risco de perda de informação
```

#### 2. **Aceitar com Aviso**
```
PRÓs:
  ✓ Mantém todos os dados
  ✓ Simples de implementar
  ✓ Processa mesmo dados questionáveis

CONTRAs:
  ✗ Compromete integridade dos dados
  ✗ Risco de relatórios incorretos
  ✗ Difícil rastrear qual dado é confiável
  ✗ Não segue padrões de validação
```

#### 3. **QUARENTENA (Escolhida) ⭐**
```
PRÓs:
  ✓ Preserva dados para análise posterior
  ✓ Claramente identifica problemas
  ✓ Permite reanálise e correção manual
  ✓ Fornece rastreabilidade completa
  ✓ Suporta investigação de anomalias
  ✓ Mantém integridade enquanto preserva informação
  ✓ Permite decisão manual posterior

CONTRAs:
  ✗ Requer mais espaço de armazenamento
  ✗ Processamento posterior necessário
  ✗ Adiciona complexidade ao relatório
```

### Implementação

Os registros são classificados em 3 categorias:

```
VÁLIDOS (✓)
├─ Todos os critérios atendem
└─ Pronto para processamento

INVÁLIDOS (✗)
├─ Falha em Razão Social E/OU Valor Despesas
├─ Mas CNPJ é válido
└─ Problema claro nos dados

QUARENTENA (⚠️)
├─ CNPJ inválido (independentemente de outros campos)
├─ Dados preservados para análise
└─ Requer decisão manual / investigação
```

## Validações Implementadas

### 1. Validação de CNPJ

#### Formato
- Aceita: apenas números ou formato `XX.XXX.XXX/XXXX-XX`
- Remove automaticamente formatação comum
- Valida se tem exatamente 14 dígitos
- Rejeita sequências de dígitos iguais (ex: 00000000000000)

#### Dígitos Verificadores
Implementação do algoritmo oficial de validação de CNPJ:
```
Primeiro dígito: resto da divisão por 11 da sequência (5,4,3,2,9,8,7,6,5,4,3,2)
Segundo dígito: resto da divisão por 11 da sequência (6,5,4,3,2,9,8,7,6,5,4,3)
```

**Exemplo:**
```
CNPJ: 11.222.333/0001-81
12 primeiros dígitos: 112223330001
Cálculo valida se os 2 últimos dígitos (81) correspondem
```

### 2. Validação de Valores Numéricos

- Valida se é número válido (int ou float)
- Exige que valor seja **estritamente positivo** (> 0)
- Rejeita valores zerados ou negativos

### 3. Validação de Razão Social

- Não pode estar vazio
- Mínimo 3 caracteres
- Não pode conter apenas espaços em branco
- Valida presença de conteúdo significativo

## Resultados e Estatísticas

O relatório gerado inclui:

### Resumo
- Total de registros processados
- Quantidade e percentual de cada categoria
- Taxa de sucesso

### Detalhes por Categoria
- **Válidos**: primeiros 5 exemplos
- **Inválidos**: primeiros 10 com descrição de erros
- **Quarentena**: primeiros 10 com CNPJ problemático

### Exemplo de Saída

```
================================================================================
RELATÓRIO DE VALIDAÇÃO DE DADOS
================================================================================

Data/Hora: 29/01/2026 14:30:45
Arquivo: consolidado_despesas.csv
Total de registros: 5029

--------------------------------------------------------------------------------
RESUMO
--------------------------------------------------------------------------------
✓ Registros VÁLIDOS: 4850
✗ Registros INVÁLIDOS: 45
⚠ Registros em QUARENTENA (CNPJ inválido): 134
Taxa de sucesso: 96.44%
```

## CSV de Saída

O arquivo `consolidado_despesas_validado.csv` contém:

| Coluna | Descrição |
|--------|-----------|
| CNPJ | CNPJ original |
| RazaoSocial | Razão social original |
| Trimestre | Trimestre |
| Ano | Ano |
| ValorDespesas | Valor original |
| **Status** | VÁLIDO / INVÁLIDO / QUARENTENA |
| **Erros** | Descrição dos erros (se houver) |

**Exemplo:**
```csv
CNPJ,RazaoSocial,Trimestre,Ano,ValorDespesas,Status,Erros
11222333000181,Empresa XYZ Ltda,1,2025,1000000.00,VÁLIDO,
11222333000182,Empresa ABC,1,2025,0.00,INVÁLIDO,ValorDespesas: Valor não é positivo: 0.0
123,Empresa DEF,1,2025,500000.00,QUARENTENA,CNPJ: CNPJ deve ter 14 dígitos (tem 3)
```

## Algoritmo de Validação de CNPJ Detalhado

### Passo 1: Formatação
```
Entrada: "11.222.333/0001-81"
Remove não-dígitos: "11222333000181"
```

### Passo 2: Validação Básica
```
Comprimento: 14 dígitos ✓
Dígitos iguais: Não ✓
```

### Passo 3: Cálculo do 1º Dígito Verificador
```
Primeiros 12 dígitos: 1 1 2 2 2 3 3 3 0 0 0 1
Sequência:            5 4 3 2 9 8 7 6 5 4 3 2
Produto:              5 4 6 4 18 24 21 18 0 0 0 2
Soma:                 102
Resto (102 % 11):     3
Dígito:               11 - 3 = 8 ✓
```

### Passo 4: Cálculo do 2º Dígito Verificador
```
Primeiros 13 dígitos: 1 1 2 2 2 3 3 3 0 0 0 1 8
Sequência:            6 5 4 3 2 9 8 7 6 5 4 3 2
Produto:              6 5 8 6 4 27 24 21 0 0 0 3 16
Soma:                 120
Resto (120 % 11):     10
Dígito:               11 - 10 = 1 ✓
```

## Casos de Uso

### Use QUARENTENA quando:
✓ Dados históricos ou legados podem ter CNPJs incorretos  
✓ Mudanças regulatórias podem ter afetado formatos  
✓ Integração com sistemas legados com dados "sujos"  
✓ Auditoria é necessária antes do descarte  
✓ Você quer minimizar perda de dados  

### Use REJEIÇÃO TOTAL quando:
✓ Conformidade 100% é mandatório  
✓ Dados vêm de fonte confiável e validada  
✓ Espaço de armazenamento é crítico  
✓ Zero tolerância para anomalias  

## Extensões Futuras

### Possíveis melhorias:
1. Validação de CPF para sócios
2. Verificação de inscrição estadual
3. Integração com API de validação de CNPJ
4. Estratégia de correção automática (fuzzy matching)
5. Exportação para formato Parquet ou banco de dados
6. Dashboard interativo com gráficos
7. Sistema de alertas para anomalias

## Conclusão

A **estratégia de QUARENTENA** oferece o melhor equilíbrio entre:
- 📊 Preservação de dados
- 🔒 Integridade de informação
- 🔍 Rastreabilidade
- 🛡️ Conformidade

Permitindo que dados problemáticos sejam analisados e dispostos apropriadamente sem perda completa de informação.

---

**Autor**: Sistema de Validação de Dados  
**Data**: 29 de janeiro de 2026  
**Python Version**: 3.7+  
**Dependências**: Nenhuma (stdlib apenas)
