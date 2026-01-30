# 🚀 IMPLANTAÇÃO RÁPIDA (5 MINUTOS)

## ⚡ Comece Agora

### Passo 1: Extrair Dados (30 segundos)

```powershell
# Clique duplo em: consolidado_despesas.zip
# Ou no PowerShell:
Expand-Archive -Path consolidado_despesas.zip -DestinationPath .\dados_2025
```

### Passo 2: Abrir em Excel (2 minutos)

```
1. Abra Excel
2. Arquivo → Abrir → consolidado_despesas.csv
3. Deixe as configurações padrão
4. ✅ Pronto!
```

### Passo 3: Validar Dados (2 minutos)

No Excel:
- Última coluna `ValorDespesas` deve mostrar valores positivos
- Total de linhas: **5.028**
- Trimestres visíveis: 1, 2, 3

✅ **Se ver isso, está correto!**

---

## 📊 Para Power BI (5 minutos)

```
Power BI Desktop → Home → Get Data → Text/CSV
Selecione: consolidado_despesas.csv
Transformar → Load
```

**Campos disponíveis:**
- CNPJ (texto)
- RazaoSocial (texto)
- Trimestre (número)
- Ano (número)
- ValorDespesas (decimal)

---

## 📈 Dashboard Piloto (10 minutos)

**Crie em Power BI:**

1. **Card 1:** Sum(ValorDespesas)
   - Título: "Total Consolidado"

2. **Table:** CNPJ, RazaoSocial, ValorDespesas
   - Top 10 por valor

3. **Column Chart:** Trimestre vs Sum(ValorDespesas)
   - Comparação trimestral

4. **Slicer:** Trimestre
   - Filtro interativo

---

## ✅ Checklist de Validação

- [ ] ZIP extraído com sucesso
- [ ] CSV abre em Excel sem erros
- [ ] 5.028 linhas visíveis
- [ ] ValorDespesas com 2 casas decimais
- [ ] Trimestres mostram 1, 2, 3
- [ ] Soma total ≈ R$ 1.2 trilhões

---

## 🎯 O que NÃO fazer

❌ Não edite os dados brutos (use para análise apenas)  
❌ Não remova colunas (sempre 5 colunas)  
❌ Não mude o encoding (UTF-8 é correto)  
❌ Não combine com dados de períodos diferentes sem marcação  

---

## 📞 Se der erro...

**"Arquivo corrompido?"**
- Extraia novamente com `Expand-Archive`

**"Separador errado?"**
- Selecione vírgula (,) no assistente de importação

**"Números com mil em Excel?"**
- Formatar célula → Número → 2 casas decimais

---

**Status:** ✅ PRONTO PARA USAR

**Tempo total para implantação:** < 5 minutos

**Próxima reunião:** Apresentar dashboard com stakeholders
