"""Explorador de estrutura de dados dos arquivos CSV."""
import pandas as pd
from pathlib import Path
import sys

# Configurar encoding UTF-8
sys.stdout.reconfigure(encoding='utf-8')

workspace = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")

print("=" * 80)
print("EXPLORACAO DA ESTRUTURA DOS ARQUIVOS")
print("=" * 80)

for arquivo in sorted(workspace.glob("*T2025.csv")):
    print(f"\n[ARQUIVO] {arquivo.name}")
    print("-" * 80)
    
    try:
        df = pd.read_csv(arquivo, sep=None, engine='python', nrows=500)
        
        print(f"Shape: {df.shape}")
        print(f"\nColunas: {list(df.columns)}")
        print(f"\nTipos de dados:")
        print(df.dtypes)
        
        print(f"\n[DESCRICOES UNICAS] (amostra):")
        descricoes = df['DESCRICAO'].unique()
        for i, desc in enumerate(descricoes[:50]):
            print(f"  {i+1}. {desc}")
        
        print(f"\nTotal de descrições únicas: {len(descricoes)}")
        
        # Busca por padrões de sinistro/evento
        print(f"\n[BUSCA POR PADROES]:")
        keywords = ['evento', 'sinistro', 'indeniz', 'acidente', 'despesa', 'gasto', 'custo', 'sinistral']
        for kw in keywords:
            count = df['DESCRICAO'].str.lower().str.contains(kw, na=False).sum()
            if count > 0:
                print(f"  '{kw}': {count} linhas encontradas")
                matching = df[df['DESCRICAO'].str.lower().str.contains(kw, na=False)]['DESCRICAO'].unique()
                for m in matching[:5]:
                    print(f"    - {m}")
        
        print(f"\nPrimeiras 10 linhas:")
        print(df.head(10))
        
    except Exception as e:
        print(f"❌ Erro: {e}")

print("\n" + "=" * 80)
