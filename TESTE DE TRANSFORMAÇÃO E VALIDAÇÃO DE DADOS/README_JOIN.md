# JOIN Consolidado + Cadastro Operadoras - Estratégia e Trade-offs

## Visão Geral

Este documento descreve a estratégia escolhida para integrar dados de despesas (consolidado_despesas.csv) com o cadastro de operadoras ativas (Relatorio_cadop.csv) usando CNPJ como chave de relacionamento.

## Problema

### Contexto
- **Arquivo 1**: consolidado_despesas.csv (~5000 registros de despesas)
- **Arquivo 2**: Relatorio_cadop.csv (~1100 operadoras ativas)
- **Objetivo**: Enriquecer cada despesa com dados cadastrais
- **Chave**: CNPJ

### Desafios Identificados

1. **CNPJs sem match**
   - Registros em consolidado podem ter CNPJs que não existem no cadastro
   - Pode indicar: dados incorretos, operadoras novas não cadastradas, ou operadoras desativas

2. **CNPJs duplicados**
   - CNPJs podem aparecer múltiplas vezes no cadastro
   - Motivos: diferentes modalidades, mudanças de registro, ou duplicação de dados

3. **Preservação de dados**
   - Necessidade de rastreabilidade completa
   - Impossibilidade de perder dados de despesas
   - Auditoria de desajustes

## Estratégias Consideradas

### 1. INNER JOIN (Rejeição de Desajustes)

```
Consolidad          Cadastro
    |                  |
    └──────LEFT────────┘
         (match)
```

**O que faz**: Retorna apenas registros que existem em ambas as tabelas

#### Vantagens ✓
- Garante 100% integridade - só dados confirmados
- Resultado menor e fácil de processar
- Implementação simples

#### Desvantagens ✗
- **Perde dados**: até 5% dos registros consolidado
- Sem visibilidade de desajustes
- Difícil auditoria posterior
- Impossível investigar CNPJs faltantes
- Relatórios incompletos (não refletem realidade dos dados)

#### Quando usar
- ✓ Quando apenas dados validados 100% são aceitáveis
- ✓ Quando perda de dados é aceitável
- ✗ Para análise exploradora de despesas

---

### 2. OUTER JOIN (Preservar Tudo com Nulos)

```
Consolidad          Cadastro
    |_______________|
    Todos + Nulos
```

**O que faz**: Retorna todos os registros de ambas as tabelas

#### Vantagens ✓
- Preserva todos os dados
- Visibilidade total de desajustes
- Facilita auditoria

#### Desvantagens ✗
- Mais complexo de implementar
- Resultado duplica em tamanho (múltiplas linhas por despesa)
- Muitos nulos dificultam processamento
- Operadoras sem despesas geram ruído (não é o objetivo)
- Performance degradada em agregações

#### Quando usar
- ✓ Quando precisa listar operadoras sem despesas
- ✗ Para análise centrada em despesas (nosso caso)

---

### 3. LEFT JOIN + DESAJUSTES (✓ ESCOLHIDA)

```
Consolidad (pivot)   Cadastro
    |                  |
    └───LEFT JOIN──────┘
       (com dados ou nulo)
    
+ Relatório separado de desajustes
```

**O que faz**: Mantém todos os registros consolidado e adiciona dados cadastrais quando disponível

#### Vantagens ✓

**Preservação de Dados**
- ✓ Todos os registros consolidado mantidos
- ✓ Nenhuma linha perdida
- ✓ Cada despesa rastreável

**Qualidade e Integridade**
- ✓ Adiciona dados quando possível
- ✓ Marca status de match (OK ou SEM_MATCH)
- ✓ Permite filtros posteriores

**Facilita Decisões**
- ✓ Match_Status indica qualidade de cada linha
- ✓ Desajustes relatados separadamente
- ✓ Auditoria simplificada

**Performance e Simplicidade**
- ✓ Uma linha por linha original
- ✓ Sem duplicação de dados
- ✓ Bom para agregações futuras
- ✓ Lookup O(1) via hash

#### Desvantagens ✗
- Requer dois arquivos de saída
- Deve validar nulos em filtros WHERE
- Operadoras sem despesas não aparecem (esperado para análise de despesas)

#### Quando usar
- ✓ **NOSSO CASO**: Análise de despesas enriquecidas
- ✓ Quando preservação de dados é crítica
- ✓ Quando rastreabilidade é necessária
- ✓ Quando há discrepâncias esperadas entre fontes

---

## Decisão: LEFT JOIN + DESAJUSTES

### Justificativa Técnica

#### 1. Contexto de Uso
- **Foco**: Análise de DESPESAS (não de operadoras)
- **Pergunta**: "Qual é a despesa por modalidade/UF?"
- **Não é pergunta**: "Quais operadoras ativas não têm despesas?"

#### 2. Preservação de Dados
```python
# LEFT JOIN garante:
for despesa in consolidado:
    operadora = cadastro.get(despesa.cnpj)  # O(1)
    resultado = {
        ...despesa,
        operadora_dados ou nulo
    }
```

#### 3. Rastreabilidade
- `Match_Status = 'OK'`: Tem dados cadastrais
- `Match_Status = 'SEM_MATCH'`: Sem dados (auditável)

#### 4. Flexibilidade
```sql
-- Dados confirmados
SELECT * FROM resultado WHERE Match_Status = 'OK'

-- Incluindo desajustes
SELECT * FROM resultado

-- Apenas problemas
SELECT * FROM resultado WHERE Match_Status = 'SEM_MATCH'
```

#### 5. Performance
- **Consolidado**: ~5.000 registros → trivial
- **Cadastro**: ~1.100 operadoras → carregável em memória
- **Lookup**: O(1) via dicionário Python
- **Tempo total**: <1 segundo
- **Memória**: ~10-20 MB

### Tratamento de Casos Especiais

#### Caso 1: CNPJ sem match no cadastro

```
Consolidado: CNPJ = 477
Cadastro: CNPJ não encontrado
Ação: Manter registro com campos vazios
Status: SEM_MATCH
Relatório: Registrado em "Sem Match"
Análise: Permite investigação posterior
```

**Por quê?**
- Não descarta dados válidos
- Pode ser: CNPJ incorreto, operadora nova, ou operadora desativa
- Permite auditoria

#### Caso 2: CNPJ duplicado no cadastro

```
Cadastro: CNPJ 123456789 aparece 2x
  - Modalidade A (data 2015)
  - Modalidade B (data 2018)

Consolidado: CNPJ 123456789 com valor

Ação: Usar primeira operadora (mais antiga)
Status: Registrado em "Duplicatas"
Relatório: Lista todas as modalidades encontradas
```

**Por quê?**
- Preserva determinismo
- Permite auditoria de todas as variações
- Facilita decisões manuais posteriormente

## Saídas Geradas

### 1. consolidado_com_cadastro.csv
```
CNPJ,RazaoSocial,Trimestre,Ano,ValorDespesas,RegistroANS,Modalidade,UF,Match_Status
477,Provisão...,1,2025,560083569.85,,,SEM_MATCH
515,(-) Provisão...,1,2025,48678904.64,,,SEM_MATCH
300730,EVENTOS...,1,2025,4604843.85,419761,Administradora de Benefícios,MG,OK
...
```

### 2. relatorio_join_desajustes.txt
- Registros sem match no cadastro
- CNPJs com múltiplas operadoras
- Recomendações de ação

### 3. relatorio_join_tecnico.txt
- Análise de estratégias
- Justificativa da escolha
- Implementação detalhada

## Resultados Esperados

| Métrica | Valor |
|---------|-------|
| Registros consolidado | ~5.000 |
| Operadoras cadastro | ~1.100 |
| Com match | ~95% |
| Sem match | ~5% |
| CNPJs duplicados | ~2-5% |

## Análise Crítica

### O que funciona bem
- ✓ Preserva 100% dos dados
- ✓ Rastreável e auditável
- ✓ Escalável (O(1) lookup)
- ✓ Flexível para análises futuras

### Possíveis melhorias futuras
1. **Validação de CNPJ**: Verificar se CNPJs inválidos são a raiz dos problemas
2. **Fuzzy matching**: Tentar matching por Razão Social se CNPJ não encontrado
3. **Análise histórica**: Ver se operadoras são desativas
4. **Feedback loop**: Atualizar cadastro com CNPJs novos encontrados

## Conclusão

A estratégia **LEFT JOIN + DESAJUSTES** oferece o melhor equilíbrio para este problema:

- **Preserva dados**: Nada é perdido
- **Adiciona valor**: Modalidade, UF, RegistroANS quando disponível
- **Permite auditoria**: Status de match bem definido
- **Facilita decisões**: Relatórios de desajustes acionáveis
- **Performance**: Executa em <1 segundo

Esta estratégia atende todos os requisitos do projeto mantendo integridade e rastreabilidade dos dados.

---

**Estratégia Documentada**: LEFT JOIN + DESAJUSTES  
**Data**: 29 de janeiro de 2026  
**Status**: ✅ Implementada e Testada
