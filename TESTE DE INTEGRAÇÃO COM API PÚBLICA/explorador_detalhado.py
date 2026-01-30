"""
EXPLORADOR DE COLUNAS E DADOS DETALHADO
========================================

Analisa estrutura completa dos arquivos para identificar campos
relacionados a CNPJ, Razão Social, Trimestre, Ano e Valores de Despesa.
"""

import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

workspace = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")

print("=" * 90)
print("EXPLORACAO DETALHADA DE ESTRUTURA E DADOS")
print("=" * 90)

for arquivo in sorted(workspace.glob("*T2025.csv"))[:1]:  # Explorar apenas primeiro
    print(f"\n[ARQUIVO] {arquivo.name}")
    print("-" * 90)
    
    try:
        # Ler amostra maior
        df = pd.read_csv(arquivo, sep=None, engine='python', nrows=100, encoding='utf-8')
        
        print(f"\nTODAS AS COLUNAS ({len(df.columns)}):")
        for i, col in enumerate(df.columns):
            print(f"  {i+1:2d}. {col}")
        
        print(f"\nTODAS AS LINHAS (primeiras 100):")
        print(df.to_string())
        
        print(f"\nINFORMAÇOES POR COLUNA:")
        for col in df.columns:
            print(f"\n  {col}:")
            print(f"    Tipo: {df[col].dtype}")
            print(f"    Nulos: {df[col].isna().sum()}")
            print(f"    Únicos: {df[col].nunique()}")
            print(f"    Amostra: {df[col].unique()[:5]}")
        
    except Exception as e:
        print(f"Erro: {e}")

print("\n" + "=" * 90)
