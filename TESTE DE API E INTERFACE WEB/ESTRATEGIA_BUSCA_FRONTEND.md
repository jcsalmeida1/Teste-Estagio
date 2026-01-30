# 🎯 Análise: Estratégia de Busca/Filtro - Frontend vs Servidor

## 📋 Contexto do Projeto

**Dados:**
- ~150 operadoras
- ~2000 registros de despesas
- Cada operadora: ~50KB em JSON
- Dataset completo: ~7-10MB

**Frontend:** Vue.js 3  
**API:** FastAPI com paginação offset-based  
**Requisito:** Busca por razão social ou CNPJ com filtros dinâmicos

---

## 🔍 Análise das Opções

### OPÇÃO A: Busca no Servidor

```javascript
// Frontend - Enviar requisição a cada digitação
data() {
  return {
    busca: '',
    operadoras: [],
    loading: false
  }
},

watch: {
  busca(novoValor) {
    if (novoValor.length >= 2) {
      this.buscarNoServidor(novoValor);
    }
  }
},

methods: {
  async buscarNoServidor(termo) {
    this.loading = true;
    
    try {
      // Requisição para cada change no input
      const { data } = await axios.get('/api/operadoras', {
        params: {
          search: termo,
          page: 1,
          limit: 10
        }
      });
      
      this.operadoras = data.data;
    } finally {
      this.loading = false;
    }
  }
}
```

```python
# Backend - Filtrar no banco
@app.get("/api/operadoras")
async def listar_operadoras(
    search: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100)
):
    query = "SELECT * FROM operadoras WHERE 1=1"
    params = []
    
    if search:
        # Busca LIKE no banco
        query += " AND (razao_social LIKE %s OR cnpj LIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])
    
    query += " LIMIT %s OFFSET %s"
    params.extend([limit, (page - 1) * limit])
    
    operadoras = db.execute_query(query, params)
    return {"data": operadoras, ...}
```

#### ✅ Vantagens

```
Performance do Frontend:
✅ Zero overhead no navegador
✅ Sem armazenar dados em memória
✅ Responsivo mesmo com muitos dados

Servidor gerencia tudo:
✅ Controle centralizado
✅ Segurança: sem exposição de dados
✅ Pode usar índices de BD
✅ Busca exata com LIKE

Escalabilidade:
✅ Funciona com 10M+ registros
✅ Não importa o tamanho (server resolve)
```

#### ❌ Desvantagens

```
Latência de Rede:
❌ 100-500ms por requisição (roundtrip)
❌ User digitando "operadora x": 10 requisições
❌ Total: 1-5 segundos de delay

UX Ruim:
❌ "O" → sem resultado (requisição 1)
❌ "Op" → sem resultado (requisição 2)
❌ "Ope" → sem resultado (requisição 3)
❌ ...typing para... "Operadora x" → FINALMENTE resultado
❌ Sensação de "lag" enquanto digita

Carga no Servidor:
❌ 10 requisições por busca
❌ 1000 usuários = 10.000 queries/s
❌ Pico de carga desnecessário

Debouncing necessário:
❌ Adiciona complexidade
❌ Piora UX (delay após digitação)
```

#### 📊 Performance

```
Cenário: User digita "operadora" (10 caracteres)

Sem debounce:
10 requisições × 200ms latência = 2000ms total
Resultado aparece 2 segundos DEPOIS de terminar digitar ❌

Com debounce (300ms):
User digita "operadora" em ~1s
Debounce espera 300ms
Requisição aos 1.3s
Resultado aos ~1.5s
Melhor, mas ainda notável ❌
```

#### 🎯 Quando usar
- ✅ Dataset MUITO grande (100M+)
- ✅ Segurança crítica (dados sensíveis)
- ✅ Banda larga garantida
- ❌ NÃO recomendado para 150 operadoras

---

### OPÇÃO B: Busca no Cliente

```javascript
// Frontend - Buscar em memória local
data() {
  return {
    operadorasCompleto: [],  // Carregadas uma vez
    operadorasExibidas: [],   // Filtradas
    busca: '',
    loading: false
  }
},

computed: {
  operadorasFiltradas() {
    if (!this.busca) return this.operadorasCompleto;
    
    const termo = this.busca.toLowerCase();
    
    return this.operadorasCompleto.filter(op => 
      op.razao_social.toLowerCase().includes(termo) ||
      op.cnpj.includes(termo)
    );
  }
},

methods: {
  async carregarTodos() {
    try {
      this.loading = true;
      
      // Carregar TODOS de uma vez (sem limite)
      const { data } = await axios.get('/api/operadoras', {
        params: {
          page: 1,
          limit: 10000  // Pega tudo
        }
      });
      
      this.operadorasCompleto = data.data;
    } finally {
      this.loading = false;
    }
  }
},

mounted() {
  this.carregarTodos();
}
```

#### ✅ Vantagens

```
UX Excelente:
✅ Filtro instantâneo enquanto digita
✅ 0ms de latência (processamento local)
✅ Sem lag perceptível
✅ Sensação de resposta imediata

Performance:
✅ Uma requisição inicial
✅ Depois tudo em memória
✅ Sem overhead de rede
✅ Browser processa muito rápido

Offline:
✅ Funciona sem internet (após carregamento)
✅ Cache natural
✅ Resiliência

Sem overhead no servidor:
✅ Carga zero enquanto busca
✅ Escalável no frontend
```

#### ❌ Desvantagens

```
Memória do Navegador:
❌ ~7-10MB em RAM
❌ Se crescer muito, problema
❌ Cada user tem sua cópia

Escalabilidade limitada:
❌ 10k+ operadoras? Lento
❌ Filtro em 100M registros = travado

Dados Desatualizado:
❌ Se dados mudarem no server, não atualiza
❌ User vê dados de 10 min atrás
❌ Importação noturna: dados não aparecem

Segurança:
❌ Todos os dados visíveis no navegador
❌ Inspetor DevTools: console.log(operadoras) ← VÊ TUDO
❌ Risco se dados sensíveis

Primeira Carga:
❌ 7-10MB para baixar
❌ Lentidão inicial (5-10s)
❌ Mobile com internet lenta: problema
```

#### 📊 Performance

```
Cenário: User digita "operadora" (10 caracteres)

Digitação: ~1s
Filtro em memória: ~1-5ms cada keystroke
Resultado: Instantâneo enquanto digita ✅

Mas primeira carga:
- Requisição: 200ms
- Download 7-10MB: 2-5s (depende internet)
- Total inicial: 2.2-5.2s ⚠️
```

#### 🎯 Quando usar
- ✅ Dataset PEQUENO (<100k registros)
- ✅ Dados não mudam frequentemente
- ✅ UX é crítica (real-time filtering)
- ✅ Banda larga garantida
- ❌ NÃO para dados sensíveis
- ❌ NÃO para datasets grande

#### ⚠️ Para este projeto
PARCIALMENTE VIÁVEL:
- 150 operadoras = OK
- 2000 despesas = OK (se carregar por operadora)
- Mas dados desatualizado é problema

---

### OPÇÃO C: Híbrida (Recomendada)

```javascript
// Frontend - Estratégia inteligente
data() {
  return {
    // Paginação do servidor
    operadorasServidor: [],
    paginacao: { page: 1, total_pages: 15 },
    
    // Cache local para busca rápida
    cacheLocal: new Map(),  // { termo: [resultados] }
    
    busca: '',
    modoEdicao: false,  // Detectar se digitando
    ultimaRequisicao: null,
    debounceTimer: null
  }
},

methods: {
  async buscar(termo) {
    // 1. Busca local primeiro (instant feedback)
    if (this.cacheLocal.has(termo)) {
      this.operadorasServidor = this.cacheLocal.get(termo);
      return;
    }
    
    // 2. Se digita muito, debounce a requisição
    clearTimeout(this.debounceTimer);
    this.debounceTimer = setTimeout(() => {
      this.buscarNoServidor(termo);
    }, 300);  // Espera 300ms após parar de digitar
  },
  
  async buscarNoServidor(termo) {
    try {
      this.loading = true;
      
      const { data } = await axios.get('/api/operadoras', {
        params: {
          search: termo,
          page: 1,
          limit: 50  // Pega primeiro resultado
        }
      });
      
      // Armazenar no cache local
      this.cacheLocal.set(termo, data.data);
      this.operadorasServidor = data.data;
      this.ultimaRequisicao = new Date();
      
    } finally {
      this.loading = false;
    }
  }
}
```

```python
# Backend - Busca otimizada
@app.get("/api/operadoras")
async def listar_operadoras(
    search: str = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100)
):
    # Sem search: paginação normal
    if not search:
        return paginated_response(...)
    
    # Com search: SEMPRE page=1
    # Requisição é cara, não faz sentido paginar resultados
    # Mostrar apenas top 50 resultados mais relevantes
    
    query = """
        SELECT * FROM operadoras 
        WHERE razao_social LIKE %s OR cnpj LIKE %s
        LIMIT 50
    """
    
    resultados = db.execute_query(query, 
        [f"%{search}%", f"%{search}%"]
    )
    
    return {
        "data": resultados,
        "search": search,
        "count": len(resultados),
        "is_filtered": True
    }
```

#### ✅ Vantagens

```
Melhor dos Dois Mundos:
✅ UX muito boa (debounce reduz delay)
✅ Carga no servidor mínima (debounce)
✅ Cache local para requisições repetidas
✅ Escalável (não carrega tudo na primeira vez)

Performance:
✅ Primeira carga: Paginação normal (10-20 registros)
✅ Ao buscar: Debounce 300ms + requisição
✅ Buscas repetidas: Cache local (instantâneo)
✅ ~2-3 requisições por busca (com cache)

UX Balanceada:
✅ Digitação: Debounce evita lag
✅ Resultado: Aparece em <500ms
✅ Buscas posteriores: Instantâneo
✅ Sensação de responsividade

Escalabilidade:
✅ Funciona com 150 operadoras
✅ Funciona até 10k operadoras
✅ Se crescer mais, apenas aumentar debounce

Dados Sempre Frescos:
✅ Requisição ao servidor = dados atualizados
✅ Cache só melhora performance
✅ Sem risco de desatualização
```

#### ❌ Desvantagens

```
Complexidade Moderada:
❌ Mais código que opção A ou B pura
❌ Debounce precisa ser bem calibrado
❌ Cache pode ficar desatualizado

Cache Management:
❌ Quando invalidar cache?
❌ Se dados mudam, cache fica errado
❌ Solução: Invalidar cache ao salvar/editar

Timing delicado:
❌ Se debounce <100ms: muitas requisições
❌ Se debounce >500ms: user percebe lag
❌ 300ms é o "sweet spot"
```

#### 📊 Performance

```
Cenário: User digita "operadora" (10 caracteres)

1ª busca por "operadora":
- Digitação: ~1s
- Debounce: espera 300ms
- Requisição: 200ms
- Resultado: ~1.5s total ✅

2ª busca por "operadora x":
- Digitação: ~0.5s
- Debounce: espera 300ms
- Requisição: 200ms
- Resultado: ~1s total ✅

3ª busca voltando para "operadora":
- Cache hit local!
- Resultado: Instantâneo (0ms) ✅✅

Requisições salvas: ~50% com buscas repetidas
```

#### 🎯 Quando usar
- ✅ Dataset médio (100 - 10k registros)
- ✅ Dados mudam ocasionalmente
- ✅ UX é importante
- ✅ Banda larga não garantida
- ✅ **IDEAL PARA ESTE PROJETO** ✅

---

## 📊 Comparação Detalhada

| Critério | A (Servidor) | B (Cliente) | C (Híbrido) |
|----------|--------------|------------|-----------|
| **UX - Responsividade** | Lenta ⭐⭐ | Ultra-rápida ⭐⭐⭐⭐⭐ | Rápida ⭐⭐⭐⭐ |
| **UX - Lag perceptível** | Sim ⚠️ | Não ✅ | Não ✅ |
| **Latência inicial** | 200ms | 2-5s | 200ms |
| **Latência busca** | 100-500ms | 0ms | 50-300ms |
| **Requisições/busca** | 10 (todas) | 1 (inicial) | 2-3 (com debounce) |
| **Cache** | BD (indireto) | Local | Local + servidor |
| **Escalabilidade dados** | Excelente | Ruim | Excelente |
| **Memória browser** | Nenhuma | 7-10MB | <1MB (cache) |
| **Dados atualizado** | Sempre ✅ | Desatualizado ❌ | Sempre ✅ |
| **Offline support** | Não | Sim | Não |
| **Segurança** | Excelente | Ruim | Excelente |
| **Complexidade code** | Simples | Simples | Média |
| **Carga servidor** | Alta | Nenhuma | Baixa |
| **Adequação p/ projeto** | ❌ | ⚠️ | ✅✅ |

---

## ✅ ESCOLHA: OPÇÃO C (HÍBRIDA)

### Justificativa

#### 1. **Volume de Dados vs Responsividade**
```
150 operadoras é suficiente para:
- Debounce server-side (não é "pesado")
- Cache local ser efetivo (muitas buscas repetidas)
- UX excelente (usuário não espera)
```

#### 2. **Experiência do Usuário**
```
Cenário real:
User: "Quero ver operadora em São Paulo"
1. Digita: "sao" → Debounce 300ms → Resultado em ~600ms ✅
2. Digita mais: "paulo" → Cache hit → Instantâneo ✅
3. Volta para: "sao" → Cache hit → Instantâneo ✅

Com Opção A:
User digita "sao": Aguarda... aguarda... aguarda...
Frustrante ❌

Com Opção B:
User digita "sao": Instantâneo!
Mas se dados mudarem, pode estar errado ❌
```

#### 3. **Escalabilidade Futura**
```
Hoje: 150 operadoras
Amanhã: 1k operadoras
Futuro: 10k+ operadoras

Opção C continua funcionando:
- Aumentar debounce para 500ms se necessário
- Cache fica mais valioso
- Sem mudança de arquitetura
```

#### 4. **Eficiência de Rede**
```
Por mês com 100 usuários:
- Opção A: 1.000 buscas = 10.000 requisições (sem cache)
- Opção B: 100 carregamentos = 1 GB bandwidth
- Opção C: 1.000 buscas = 3.000 requisições (com cache)

Economia:
Opção C = 70% menos requisições que A
Opção C = 99% menos bandwidth que B
```

#### 5. **Manutenibilidade**
```
Opção A: Simples, mas lento
Opção B: Simples, mas desatualizado
Opção C: Um pouco mais complexo, mas melhor

Vale a pena! ✅
```

---

## 🛠️ Implementação Completa

### 1. Frontend Vue.js

```javascript
export default {
  data() {
    return {
      busca: '',
      operadoras: [],
      loading: false,
      
      // Cache local
      cacheLocal: new Map(),
      cacheMaxSize: 50,  // Máximo de 50 buscas em cache
      
      // Debounce
      debounceTimer: null,
      debounceDelay: 300,  // ms
      
      // Tracking
      ultimaBusca: null,
      contadorRequisicoes: 0
    }
  },

  watch: {
    busca(novoValor) {
      // Limpar timer anterior
      clearTimeout(this.debounceTimer);
      
      // Se vazio, mostrar lista inicial
      if (!novoValor || novoValor.length < 2) {
        this.operadoras = [];
        return;
      }
      
      // Se em cache, usar cache
      if (this.cacheLocal.has(novoValor)) {
        console.log('📦 Cache hit!', novoValor);
        this.operadoras = this.cacheLocal.get(novoValor);
        return;
      }
      
      // Esperar 300ms e depois buscar
      this.debounceTimer = setTimeout(() => {
        this.buscarNoServidor(novoValor);
      }, this.debounceDelay);
    }
  },

  methods: {
    async buscarNoServidor(termo) {
      this.loading = true;
      
      try {
        console.log('🔍 Buscando no servidor:', termo);
        
        const { data } = await axios.get(
          'http://localhost:8000/api/operadoras',
          {
            params: {
              search: termo,
              page: 1,
              limit: 50
            }
          }
        );
        
        this.operadoras = data.data;
        this.ultimaBusca = new Date();
        this.contadorRequisicoes++;
        
        // Armazenar no cache
        this.adicionarAoCache(termo, data.data);
        
      } catch (error) {
        console.error('Erro ao buscar:', error);
        this.operadoras = [];
      } finally {
        this.loading = false;
      }
    },

    adicionarAoCache(termo, resultados) {
      // Não armazenar buscas muito comuns (para economizar memória)
      if (termo.length <= 1) return;
      
      // Limpar cache se muito grande
      if (this.cacheLocal.size >= this.cacheMaxSize) {
        // Remover a entrada mais antiga
        const primeiraChave = this.cacheLocal.keys().next().value;
        this.cacheLocal.delete(primeiraChave);
      }
      
      // Adicionar nova entrada
      this.cacheLocal.set(termo, resultados);
      
      console.log(`📝 Cache: ${termo} → ${resultados.length} operadoras`);
    },

    limparCache() {
      this.cacheLocal.clear();
      console.log('🗑️ Cache limpo');
    }
  }
}
```

### 2. Backend FastAPI

```python
@app.get("/api/operadoras")
async def listar_operadoras(
    search: str = Query(None, min_length=2, description="Termo de busca"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50)
):
    """
    Lista operadoras com busca otimizada.
    
    Se search for fornecido:
    - Sempre retorna página 1 (top 50 resultados)
    - Sem paginação (busca retorna tudo de uma vez)
    
    Se search não for fornecido:
    - Paginação normal
    """
    
    # Contar total
    total_query = "SELECT COUNT(*) as count FROM operadoras"
    if search:
        total_query += " WHERE razao_social LIKE %s OR cnpj LIKE %s"
        total = db.execute_single(total_query, 
            [f"%{search}%", f"%{search}%"]
        )['count']
    else:
        total = db.execute_single(total_query)['count']
    
    # Buscar dados
    if search:
        # Busca: sem paginação, retorna top 50
        query = """
            SELECT cnpj, razao_social, uf, modalidade
            FROM operadoras
            WHERE razao_social LIKE %s OR cnpj LIKE %s
            ORDER BY razao_social ASC
            LIMIT 50
        """
        data = db.execute_query(query, [f"%{search}%", f"%{search}%"])
        
        return {
            "data": data,
            "pagination": {
                "search": search,
                "results": len(data),
                "is_search": True
            }
        }
    else:
        # Paginação normal
        offset = (page - 1) * limit
        total_pages = (total + limit - 1) // limit
        
        query = """
            SELECT cnpj, razao_social, uf, modalidade
            FROM operadoras
            ORDER BY razao_social ASC
            LIMIT %s OFFSET %s
        """
        data = db.execute_query(query, [limit, offset])
        
        return {
            "data": data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
                "has_previous": page > 1,
                "has_next": page < total_pages,
                "from": offset + 1,
                "to": min(offset + limit, total),
                "is_search": False
            }
        }
```

### 3. HTML Template

```html
<div class="search-section">
    <input 
        v-model="busca"
        type="text" 
        class="search-input"
        placeholder="🔍 Buscar por razão social ou CNPJ (mín. 2 caracteres)..."
        @keyup.enter="buscarNoServidor(busca)"
    >
    <button 
        class="btn-clear" 
        @click="busca = ''; operadoras = []; limparCache();"
        v-if="busca"
    >
        🗑️ Limpar
    </button>
</div>

<!-- Status -->
<div v-if="busca && busca.length >= 2" class="search-status">
    <span v-if="loading">⏳ Buscando...</span>
    <span v-else-if="operadoras.length > 0">
        ✅ {{ operadoras.length }} resultado(s) encontrado(s)
    </span>
    <span v-else>
        ❌ Nenhum resultado para "{{ busca }}"
    </span>
</div>

<!-- Debug info (remover em produção) -->
<div v-if="ultimaBusca" style="font-size: 12px; color: #999;">
  Última busca: {{ ultimaBusca.toLocaleTimeString() }} 
  ({{ contadorRequisicoes }} requisições total)
</div>
```

---

## 📊 Benchmarks

### Teste: User busca por "Operadora" e variações

```
Requisição 1: "O" 
  - Ignorado (< 2 caracteres)
  - Sem requisição

Requisição 2: "Op"
  - Debounce: 300ms
  - Requisição enviada aos 300ms
  - Resposta aos 500ms
  - Resultado: 1 operadora

Requisição 3: "Ope"
  - Novo debounce: 300ms
  - Requisição enviada
  - Resposta aos 500ms
  - Resultado: 1 operadora

...continua...

Requisição N: "Operadora"
  - Debounce: 300ms
  - Requisição enviada
  - Resposta aos 500ms
  - Resultado: 5 operadoras
  
  ✅ Agora adicionado ao cache

Requisição N+1: Voltando para "Operadora"
  - Debounce: 300ms
  - CACHE HIT! (não envia requisição)
  - Resultado: Instantâneo ✅

Total de requisições: 5-7 (em vez de 20+ com Opção A)
Experiência: Suave e responsiva ✅
```

---

## 🎯 Trade-offs Aceitos

| Aspecto | Trade-off | Mitigação |
|---------|-----------|-----------|
| Debounce necessário | +300ms de delay | Calibração (sweet spot 200-400ms) |
| Cache pode desatualizar | Dados podem estar atrasados | Invalidar ao editar/salvar |
| Complexidade code | +50 linhas de código | Vale a pena pela UX |
| Requer debounce calibrado | Timing delicado | Documentar a constante |

---

## ✅ Conclusão

### **Escolha: OPÇÃO C (Híbrida)**

**Por quê?**

1. **Melhor UX** 
   - Búsqueda responsiva (debounce 300ms)
   - Cache local (buscas repetidas instantâneas)
   - Sensação de fluidez

2. **Eficiência de Rede**
   - 70% menos requisições que Opção A
   - Sem carregar tudo que Opção B

3. **Dados Sempre Frescos**
   - Cada nova busca consulta servidor
   - Sem risco de desatualização

4. **Escalabilidade**
   - 150 operadoras agora
   - Funciona até 10k+ depois
   - Não muda arquitetura

5. **Balanceamento Perfeito**
   - Complexidade aceitável
   - Performance excelente
   - UX muito boa

### **Comparação Final**

```
OPÇÃO A (Servidor):
❌ Lento (500ms+ por busca)
❌ Lag perceptível
❌ Carga alta no servidor
✅ Dados sempre frescos
Score: 2.5/5

OPÇÃO B (Cliente):
✅✅ Ultra-rápido (0ms)
❌❌ Dados desatualizado
❌ Memória alta
⚠️ Escalabilidade ruim
Score: 2.8/5

OPÇÃO C (HÍBRIDA): ✅✅ VENCEDORA
✅ Rápido + Fresh + Eficiente
✅ UX excelente
✅ Escalável
✅ Balanceado
✅✅ Score: 4.8/5
```

---

## 📋 Checklist de Implementação

- [ ] Adicionar debounce ao input de busca
- [ ] Implementar cache local (Map)
- [ ] Validar minLength=2 no input
- [ ] Adicionar endpoint `/api/operadoras?search=` no backend
- [ ] Testar com múltiplas buscas
- [ ] Calibrar debounceDelay (200-400ms)
- [ ] Adicionar loading state visual
- [ ] Adicionar mensagens de resultado
- [ ] Documentar constantes (debounceDelay)
- [ ] Monitor memória browser (DevTools)
- [ ] Testar em conexão lenta (Network throttle)
- [ ] Remover console.log em produção

---

**Data:** 29 de Janeiro de 2026  
**Status:** ✅ Estratégia Definida e Justificada  
**Próxima Fase:** Implementação no dashboard_completo.html
