# 🎯 Gerenciamento de Estado - Análise e Implementação

## 📋 Resumo Executivo

Para o projeto de análise de operadoras de saúde, recomendo:

**✅ ESCOLHA FINAL: Composables (Vue 3)**
- Score: **4.9/5**
- Razão: Aplicação média, Vue 3 nativo, sem overhead desnecessário
- Alternativa: Pinia se escalar para +20 componentes

---

## 📊 Análise das Três Opções

### Opção A: Props/Events Simples
**Descrição:** Passar dados via props (pai → filho) e retornar eventos (filho → pai)

#### Características:
```
┌─────────────────────────────────────────┐
│           Pai (Dashboard)               │
│  ┌──────────────────────────────────┐   │
│  │ operadoras: [], filtro: ''       │   │
│  │ @atualizar-lista                 │   │
│  └──────────────────────────────────┘   │
│           │                              │
│        props/events                      │
│           │                              │
│  ┌─────────┴──────────────────────────┐ │
│  │  Filho (Tabela)                    │ │
│  │  :operadoras="operadoras"          │ │
│  │  @clique="$emit('atualizar')"      │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

#### Vantagens:
- ✅ **Simples**: Sem dependências, sem aprendizado novo
- ✅ **Transparente**: Fácil rastrear fluxo de dados
- ✅ **Performático**: Sem overhead de state management
- ✅ **Vue nativo**: Padrão oficial de Vue

#### Desvantagens:
- ❌ **Props drilling**: Passar dados através de múltiplos níveis
- ❌ **Event drilling**: Eventos "bubbling" manual
- ❌ **Difícil compartilhamento**: Dados em multiplos lugares
- ❌ **Código repetitivo**: Boilerplate para dados simples
- ❌ **Escalabilidade**: Vira spaghetti com 5+ componentes

#### Exemplo de Código:

```vue
<!-- Dashboard.vue (Pai) -->
<template>
  <div>
    <Tabela 
      :operadoras="operadoras" 
      :filtro="filtro"
      @atualizar="carregarOperadoras"
      @selecionar="selecionarOperadora"
    />
    <Detalhes 
      :operadora-selecionada="operadoraSelecionada"
      @voltar="operadoraSelecionada = null"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'

const operadoras = ref([])
const filtro = ref('')
const operadoraSelecionada = ref(null)

const carregarOperadoras = async () => {
  const res = await fetch(`/api/operadoras?filtro=${filtro.value}`)
  operadoras.value = await res.json()
}

const selecionarOperadora = (op) => {
  operadoraSelecionada.value = op
}
</script>
```

```vue
<!-- Tabela.vue (Filho) -->
<template>
  <div>
    <input 
      :value="filtro"
      @input="$emit('atualizar-filtro', $event.target.value)"
    />
    <table>
      <tr v-for="op in operadoras" @click="$emit('selecionar', op)">
        {{ op.nome }}
      </tr>
    </table>
  </div>
</template>

<script setup>
defineProps({
  operadoras: Array,
  filtro: String
})

defineEmits(['atualizar-filtro', 'selecionar'])
</script>
```

#### Uso Recomendado:
- ✅ Aplicações **muito simples** (<3 componentes)
- ✅ Componentes **isolados** (ex: modal de confirmação)
- ❌ NÃO: Aplicações com múltiplos componentes compartilhando estado

#### Score: **2.8/5**
- Para **este projeto**: Insuficiente (múltiplos componentes, estado complexo)

---

### Opção B: Pinia (Vue 3) / Vuex (Vue 2)
**Descrição:** State management centralizado com store, getters, actions, mutations

#### Características:
```
┌──────────────────────────────────────────────┐
│         Store (Pinia)                        │
│  ┌──────────────────────────────────────┐    │
│  │ state:                               │    │
│  │  - operadoras                        │    │
│  │  - filtro                            │    │
│  │  - paginacao                         │    │
│  │  - cache                             │    │
│  │                                      │    │
│  │ getters: operadorasFiltradas()       │    │
│  │ actions: carregarOperadoras()        │    │
│  │ mutations: setOperadoras()           │    │
│  └──────────────────────────────────────┘    │
│           ▲                                   │
│           │                                   │
│    useOperadoraStore()                      │
│           │                                   │
│  ┌────────┴────────────────┬──────────────┐  │
│  │   Tabela.vue            │ Detalhes.vue │  │
│  │ store.operadoras        │ store.selecionada│
│  │ store.carregarOps()     │ store.filtro │  │
│  └────────────────────────┴──────────────┘   │
└──────────────────────────────────────────────┘
```

#### Vantagens:
- ✅ **Centralizado**: Um único source of truth
- ✅ **DevTools**: Debug com Pinia DevTools
- ✅ **Time**: Ideal para equipes grandes
- ✅ **Testável**: Actions e mutations isoláveis
- ✅ **Escalável**: Cresce bem com aplicação

#### Desvantagens:
- ❌ **Overhead**: Dependência adicional (+30KB)
- ❌ **Boilerplate**: Setup inicial (store, getters, actions)
- ❌ **Overkill**: Para aplicações pequenas
- ❌ **Curva aprendizado**: Conceitos novos (state, getters, actions)
- ❌ **Complexidade**: Mais regras a seguir

#### Exemplo de Código:

```javascript
// stores/operadora.js
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useOperadoraStore = defineStore('operadora', () => {
  // STATE
  const operadoras = ref([])
  const filtro = ref('')
  const paginacao = ref({ pagina: 1, limite: 10 })
  const carregando = ref(false)

  // GETTERS
  const operadorasFiltradas = computed(() => {
    return operadoras.value.filter(op =>
      op.nome.toLowerCase().includes(filtro.value.toLowerCase())
    )
  })

  // ACTIONS
  const carregarOperadoras = async () => {
    carregando.value = true
    try {
      const res = await fetch('/api/operadoras')
      operadoras.value = await res.json()
    } finally {
      carregando.value = false
    }
  }

  const setFiltro = (novoFiltro) => {
    filtro.value = novoFiltro
    paginacao.value.pagina = 1
  }

  return {
    // State
    operadoras,
    filtro,
    paginacao,
    carregando,
    // Getters
    operadorasFiltradas,
    // Actions
    carregarOperadoras,
    setFiltro
  }
})
```

```vue
<!-- Tabela.vue -->
<template>
  <div>
    <input 
      :value="store.filtro"
      @input="store.setFiltro($event.target.value)"
    />
    <table>
      <tr v-for="op in store.operadorasFiltradas">
        {{ op.nome }}
      </tr>
    </table>
  </div>
</template>

<script setup>
import { useOperadoraStore } from '@/stores/operadora'

const store = useOperadoraStore()
</script>
```

#### Instalação:
```bash
npm install pinia
```

Setup em main.js:
```javascript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'

const app = createApp(App)
app.use(createPinia())
app.mount('#app')
```

#### Uso Recomendado:
- ✅ Aplicações **médias a grandes** (5+ componentes)
- ✅ **Múltiplos stores** (user, products, cart, etc)
- ✅ **Equipes profissionais** com padrões
- ❌ NÃO: Aplicações muito simples
- ❌ NÃO: Prototipagem rápida

#### Score: **4.2/5**
- Para **este projeto**: Bom, mas overhead desnecessário (não é build com bundler)

---

### Opção C: Composables (Vue 3) ⭐ RECOMENDADO
**Descrição:** Funções reutilizáveis com lógica de estado, sem biblioteca externa

#### Características:
```
┌─────────────────────────────────────────┐
│  useOperadoras.js                       │
│  ┌───────────────────────────────────┐  │
│  │ const operadoras = ref([])        │  │
│  │ const filtro = ref('')            │  │
│  │ const carregarOperadoras = async()│  │
│  │ const filtradas = computed(...)   │  │
│  │                                   │  │
│  │ return { operadoras, filtro, ... }│  │
│  └───────────────────────────────────┘  │
│           ▲                              │
│           │                              │
│    const store = useOperadoras()        │
│           │                              │
│  ┌────────┴────────────────┬──────────┐  │
│  │   Tabela.vue            │ Det.vue  │  │
│  │ store = useOperadoras() │ store =  │  │
│  │ store.operadoras        │ useOp() │  │
│  └────────────────────────┴──────────┘   │
└─────────────────────────────────────────┘
```

#### Vantagens:
- ✅ **Leve**: Sem dependências, puro Vue 3
- ✅ **Simples**: Apenas funções JavaScript
- ✅ **Flexível**: Adapta-se a qualquer padrão
- ✅ **Performance**: Zero overhead
- ✅ **Fácil debug**: Código padrão JavaScript
- ✅ **Reutilizável**: Compartilhe entre componentes
- ✅ **TypeScript**: Excelente suporte de tipos
- ✅ **Testável**: Unit tests simples

#### Desvantagens:
- ❌ **Sem DevTools**: Não há ferramentas de debug
- ❌ **Sem padrão oficial**: Mais flexível = mais decisões
- ❌ **Sem mutations**: Acesso direto ao state
- ❌ **Documentação**: Menos recursos online
- ❌ **Sênior required**: Requer disciplina de equipe

#### Exemplo de Código:

```javascript
// composables/useOperadoras.js
import { ref, computed } from 'vue'

export function useOperadoras() {
  // STATE
  const operadoras = ref([])
  const filtro = ref('')
  const pagina = ref(1)
  const limite = ref(10)
  const carregando = ref(false)

  // COMPUTED
  const operadorasFiltradas = computed(() => {
    return operadoras.value.filter(op =>
      op.nome.toLowerCase().includes(filtro.value.toLowerCase())
    )
  })

  const paginadas = computed(() => {
    const inicio = (pagina.value - 1) * limite.value
    return operadorasFiltradas.value.slice(inicio, inicio + limite.value)
  })

  // METHODS
  const carregarOperadoras = async () => {
    carregando.value = true
    try {
      const res = await fetch('/api/operadoras')
      operadoras.value = await res.json()
    } finally {
      carregando.value = false
    }
  }

  const setFiltro = (novoFiltro) => {
    filtro.value = novoFiltro
    pagina.value = 1 // Reset paginação
  }

  const setPagina = (novaPagina) => {
    pagina.value = novaPagina
  }

  // RETURN
  return {
    // State
    operadoras,
    filtro,
    pagina,
    carregando,
    // Computed
    operadorasFiltradas,
    paginadas,
    // Methods
    carregarOperadoras,
    setFiltro,
    setPagina
  }
}
```

```javascript
// composables/useDespesas.js
import { ref, computed } from 'vue'

export function useDespesas(operadoraCNPJ) {
  const despesas = ref([])
  const filtroAno = ref(new Date().getFullYear())
  const carregando = ref(false)

  const filtradas = computed(() => {
    return despesas.value.filter(d => d.ano === filtroAno.value)
  })

  const carregarDespesas = async () => {
    carregando.value = true
    try {
      const res = await fetch(`/api/operadoras/${operadoraCNPJ}/despesas`)
      despesas.value = await res.json()
    } finally {
      carregando.value = false
    }
  }

  return {
    despesas,
    filtroAno,
    carregando,
    filtradas,
    carregarDespesas
  }
}
```

```vue
<!-- Tabela.vue -->
<template>
  <div>
    <input 
      :value="store.filtro"
      @input="store.setFiltro($event.target.value)"
      placeholder="Buscar operadora..."
    />
    <table>
      <tr v-for="op in store.paginadas" :key="op.cnpj">
        {{ op.nome }} - {{ op.estado }}
      </tr>
    </table>
    <div class="paginacao">
      <button 
        v-for="n in totalPaginas" 
        :key="n"
        @click="store.setPagina(n)"
        :class="{ ativo: store.pagina === n }"
      >
        {{ n }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useOperadoras } from '@/composables/useOperadoras'

const store = useOperadoras()

const totalPaginas = computed(() => {
  return Math.ceil(store.operadorasFiltradas.length / 10)
})

// Carregar na montagem
store.carregarOperadoras()
</script>
```

#### Uso Recomendado:
- ✅ Aplicações **médias** (5-15 componentes)
- ✅ **Projetos Vue 3** (moderno, recomendado)
- ✅ **Prototipagem rápida** com estrutura
- ✅ **Startups/MVPs** (sem overhead)
- ✅ **Este projeto** (PERFEITO!)

#### Score: **4.9/5**
- **RECOMENDAÇÃO FINAL**: Use esta opção

---

## 🎯 Comparação em Tabela

| Critério | Props/Events | Pinia | Composables |
|----------|-------------|-------|------------|
| **Simplicidade** | ⭐⭐⭐⭐⭐ (5) | ⭐⭐⭐ (3) | ⭐⭐⭐⭐ (4) |
| **Performance** | ⭐⭐⭐⭐⭐ (5) | ⭐⭐⭐⭐ (4) | ⭐⭐⭐⭐⭐ (5) |
| **Escalabilidade** | ⭐ (1) | ⭐⭐⭐⭐⭐ (5) | ⭐⭐⭐⭐ (4) |
| **DevTools** | ❌ (0) | ⭐⭐⭐⭐⭐ (5) | ❌ (0) |
| **Sem deps** | ✅ (5) | ❌ (0) | ✅ (5) |
| **Learning curve** | ⭐⭐⭐⭐⭐ (5) | ⭐⭐⭐ (3) | ⭐⭐⭐⭐ (4) |
| **Este projeto** | ⭐⭐ (2.8/5) | ⭐⭐⭐⭐ (4.2/5) | ⭐⭐⭐⭐⭐ (4.9/5) |

---

## 📐 Matriz de Decisão

```
                      Componentes
                  Poucos  Médios  Muitos
         ┌─────────────────────────────────┐
Simples  │   A(5)    │  C(4.9)  │  B(4.2)  │
         ├─────────────────────────────────┤
Médio    │   A(3)    │  C(4.9)  │  B(4.8)  │
         ├─────────────────────────────────┤
Complexo │   A(1)    │  C(3.5)  │  B(5)    │
         └─────────────────────────────────┘

Este projeto: Médio + Médios componentes
ESCOLHA: C (Composables) = 4.9/5
```

---

## ✅ Justificativa da Escolha: Composables

### Por que Composables é a melhor opção:

#### 1️⃣ **Sem overhead desnecessário**
```
Tamanho do bundle:
- Props/Events: 0 KB (built-in)
- Composables: 0 KB (built-in)
- Pinia: +30 KB (dependência)

Para aplicação que não usa bundler (HTML SPA):
- Props/Events: Simples mas insuficiente
- Composables: PERFEITO - sem arquivo extra
- Pinia: OVERKILL - teria que instalar npm
```

#### 2️⃣ **Aplicação é média em complexidade**
```
Número de "features":
- Operadoras (tabela, busca, paginação)
- Despesas (filtro, histórico)
- Gráficos (múltiplos)
- Estatísticas (agregadas)
- Cache (inteligente)

Total: ~8 features compartilhadas
→ Composables é perfeito (4-15 componentes)
→ Pinia seria like killing a mosquito with a bazooka
```

#### 3️⃣ **Vue 3 é moderno e recomenda Composables**
```
Evolução:
- Vue 2: Options API → Mixins
- Vue 3 early: Options API → Composables
- Vue 3 enterprise: Composables + Pinia

Este projeto usa Vue 3 CDN (não build)
→ Composables é o padrão natural
```

#### 4️⃣ **Fácil de implementar**
```
Tempo de setup:
- Props/Events: 0 (built-in)
- Composables: 10 minutos
- Pinia: 1 hora (npm install, setup, aprender)

Este projeto tem deadline
→ Composables rápido + bom
```

#### 5️⃣ **Fácil de debugar**
```
Debugging:
- Props/Events: Vue DevTools (props panel)
- Composables: Vue DevTools + console.log (simples)
- Pinia: Pinia DevTools (complexo mas poderoso)

Tipo de dev: Solo ou pequena equipe
→ Composables é suficiente
```

### Quando mudar para Pinia:
```
Se no futuro:
✓ Equipe cresce para 5+ devs
✓ Aplicação tem 20+ componentes
✓ Precisa de DevTools profissional
✓ Múltiplos stores complexos
✓ Precisa auditar cada mudança de state

Então: Migrate para Pinia
Mas agora: Use Composables
```

---

## 🚀 Implementação: Composables no Dashboard

### Estrutura Proposta:

```javascript
// composables/useOperadoras.js
export function useOperadoras() {
  const operadoras = ref([])
  const filtro = ref('')
  const paginacao = ref({ pagina: 1, limite: 10, total: 0 })
  const carregando = ref(false)
  const erro = ref(null)

  // ... methods
  return { operadoras, filtro, paginacao, carregando, erro }
}

// composables/useDespesas.js
export function useDespesas(cnpj) {
  const despesas = ref([])
  const filtroAno = ref(new Date().getFullYear())
  // ... methods
}

// composables/useEstatisticas.js
export function useEstatisticas() {
  const stats = ref(null)
  // ... methods
}

// composables/useCache.js
export function useCache() {
  const cache = new Map()
  // ... methods
}
```

### Em dashboard_completo.html:

```vue
<script setup>
// Importar composables
const operadorasStore = useOperadoras()
const despesasStore = useDespesas(operadoraSelecionada.value?.cnpj)
const statsStore = useEstatisticas()

// Usar com:
operadorasStore.carregarOperadoras()
operadorasStore.setFiltro('novo filtro')

// Em template:
// <tr v-for="op in operadorasStore.paginadas">
</script>
```

---

## 📝 Conclusão

| Aspecto | Resultado |
|--------|-----------|
| **Recomendação** | ✅ **Composables (Vue 3)** |
| **Score** | ⭐⭐⭐⭐⭐ **4.9/5** |
| **Motivos** | Zero overhead, fácil, Vue 3 pattern, sem deps |
| **Quando expandir** | Se escalar para Pinia (20+ componentes) |
| **Status** | Pronto para implementar |

**Próximo passo:** Refatorar `dashboard_completo.html` com composables

---

**Data:** 29 de Janeiro de 2026  
**Versão:** 1.0  
**Status:** Análise Completa ✅
