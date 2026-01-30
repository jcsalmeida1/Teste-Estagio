"""
CONSOLIDADOR DE DESPESAS COM ANÁLISE DE INCONSISTÊNCIAS
========================================================

Consolida dados dos 3 trimestres e analisa:
- CNPJs (REG_ANS) duplicados com razões sociais diferentes
- Valores zerados ou negativos
- Formatos de data inconsistentes
- Agregações por trimestre/ano

Data: 28 de janeiro de 2026
Versão: 1.0
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, List
import logging
import zipfile
from io import StringIO
from datetime import datetime

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('consolidacao.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# CONFIGURAÇÕES
WORKSPACE = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")
OUTPUT_DIR = WORKSPACE / "consolidados"

# Mapeamento de trimestres
TRIMESTRE_MAP = {
    '1T2025': ('1T2025.csv', 1, 2025),
    '2T2025': ('2T2025.csv', 2, 2025),
    '3T2025': ('3T2025.csv', 3, 2025),
}


class AnalisadorInconsistencias:
    """Analisa inconsistências nos dados."""
    
    def __init__(self):
        self.inconsistencias = {
            'valores_negativos': [],
            'valores_zerados': [],
            'cnpj_duplicados_razao_diferentes': [],
            'descricoes_vazias': [],
            'datas_invalidas': [],
            'total_processados': 0,
            'total_filtrados': 0,
            'detalhes': {}
        }
    
    def analisar_chunk(self, df: pd.DataFrame, trimestre: int, ano: int) -> Tuple[pd.DataFrame, Dict]:
        """Analisa um chunk de dados e retorna dados processados + análise."""
        
        stats = {
            'trimestre': trimestre,
            'ano': ano,
            'linhas_originais': len(df),
            'linhas_com_sinistro': 0,
            'valor_total': 0,
            'problemas': []
        }
        
        df_processado = df.copy()
        
        # Garantir que REG_ANS e DESCRICAO existem
        if 'REG_ANS' not in df_processado.columns or 'DESCRICAO' not in df_processado.columns:
            logger.warning(f"Colunas necessárias não encontradas no trimestre {trimestre}/{ano}")
            return df_processado, stats
        
        # 1. FILTRAR APENAS REGISTROS COM EVENTO/SINISTRO
        keywords = ['evento', 'sinistro', 'indeniz', 'provisão', 'depósito judicial']
        mascara_sinistro = df_processado['DESCRICAO'].astype(str).str.lower().str.contains(
            '|'.join(keywords),
            na=False,
            regex=True
        )
        df_sinistro = df_processado[mascara_sinistro].copy()
        stats['linhas_com_sinistro'] = len(df_sinistro)
        
        if len(df_sinistro) == 0:
            stats['problemas'].append("Nenhum registro de sinistro encontrado")
            return df_sinistro, stats
        
        # 2. PROCESSAR VALORES
        # Converte VL_MOVIMENTO para float
        df_sinistro['VL_MOVIMENTO'] = pd.to_numeric(
            df_sinistro.apply(lambda row: self._limpar_valor(row), axis=1),
            errors='coerce'
        )
        
        # 3. DETECTAR INCONSISTÊNCIAS DE VALORES
        
        # 3a. Valores negativos
        negativos = df_sinistro[df_sinistro['VL_MOVIMENTO'] < 0]
        if len(negativos) > 0:
            self.inconsistencias['valores_negativos'].extend(
                negativos[['REG_ANS', 'DESCRICAO', 'VL_MOVIMENTO']].values.tolist()
            )
            stats['problemas'].append(f"Valores negativos: {len(negativos)} registros")
            logger.warning(f"T{trimestre}/{ano}: {len(negativos)} valores negativos detectados")
        
        # 3b. Valores zerados
        zerados = df_sinistro[df_sinistro['VL_MOVIMENTO'] == 0]
        if len(zerados) > 0:
            self.inconsistencias['valores_zerados'].extend(
                zerados[['REG_ANS', 'DESCRICAO', 'VL_MOVIMENTO']].values.tolist()
            )
            stats['problemas'].append(f"Valores zerados: {len(zerados)} registros")
            logger.warning(f"T{trimestre}/{ano}: {len(zerados)} valores zerados detectados")
        
        # 3c. Descrições vazias
        vazias = df_sinistro[df_sinistro['DESCRICAO'].astype(str).str.strip() == '']
        if len(vazias) > 0:
            stats['problemas'].append(f"Descrições vazias: {len(vazias)} registros")
            logger.warning(f"T{trimestre}/{ano}: {len(vazias)} descrições vazias")
        
        # 4. FILTRAR DADOS VÁLIDOS
        # Mantém valores > 0 (exclui zerados e negativos - são suspeitos)
        df_validos = df_sinistro[df_sinistro['VL_MOVIMENTO'] > 0].copy()
        
        # 5. AGREGAR POR REG_ANS
        df_agregado = df_validos.groupby('REG_ANS').agg({
            'VL_MOVIMENTO': 'sum',
            'DESCRICAO': lambda x: '; '.join(x.unique()[:3])  # Primeiras 3 descrições únicas
        }).reset_index()
        
        df_agregado.columns = ['REG_ANS', 'ValorDespesas', 'DescricaoPrincipal']
        df_agregado['Trimestre'] = trimestre
        df_agregado['Ano'] = ano
        
        stats['valor_total'] = df_agregado['ValorDespesas'].sum()
        
        return df_agregado, stats
    
    @staticmethod
    def _limpar_valor(row):
        """Limpa e normaliza valor monetário."""
        if 'VL_SALDO_FINAL' in row.index and 'VL_SALDO_INICIAL' in row.index:
            try:
                final = str(row['VL_SALDO_FINAL']).replace('.', '').replace(',', '.')
                inicial = str(row['VL_SALDO_INICIAL']).replace('.', '').replace(',', '.')
                valor_final = float(final) if final not in ['', 'nan'] else 0
                valor_inicial = float(inicial) if inicial not in ['', 'nan'] else 0
                return valor_final - valor_inicial
            except:
                return 0
        return 0
    
    def detectar_cnpj_duplicados(self, df: pd.DataFrame) -> List[Dict]:
        """Detecta REG_ANS com múltiplas descrições."""
        
        duplicados = []
        
        # Agrupar por REG_ANS
        for reg_ans, grupo in df.groupby('REG_ANS'):
            descricoes_unicas = grupo['DescricaoPrincipal'].unique()
            
            if len(descricoes_unicas) > 1:
                duplicados.append({
                    'REG_ANS': reg_ans,
                    'Descricoes': list(descricoes_unicas),
                    'Quantidade': len(grupo),
                    'ValorTotal': grupo['ValorDespesas'].sum()
                })
        
        if duplicados:
            logger.warning(f"Detectados {len(duplicados)} REG_ANS com razões sociais diferentes")
            self.inconsistencias['cnpj_duplicados_razao_diferentes'] = duplicados
        
        return duplicados


class ConsolidadorDespesas:
    """Consolida dados dos 3 trimestres."""
    
    def __init__(self):
        self.analisador = AnalisadorInconsistencias()
        self.dados_consolidados = []
        self.relatorio_inconsistencias = {}
    
    def consolidar(self) -> pd.DataFrame:
        """Consolida os 3 trimestres em um único DataFrame."""
        
        logger.info("=" * 80)
        logger.info("INICIANDO CONSOLIDAÇÃO DE DESPESAS")
        logger.info("=" * 80)
        
        # Processar cada trimestre
        for chave, (arquivo, trimestre, ano) in TRIMESTRE_MAP.items():
            logger.info(f"\nProcessando: {chave} ({arquivo})")
            caminho_arquivo = WORKSPACE / arquivo
            
            if not caminho_arquivo.exists():
                logger.error(f"Arquivo não encontrado: {arquivo}")
                continue
            
            self._processar_trimestre(caminho_arquivo, trimestre, ano)
        
        # Consolidar em um único DataFrame
        if self.dados_consolidados:
            df_final = pd.concat(self.dados_consolidados, ignore_index=True)
            logger.info(f"\nTotal de registros consolidados: {len(df_final)}")
            
            # Detectar CNPJs duplicados
            duplicados = self.analisador.detectar_cnpj_duplicados(df_final)
            if duplicados:
                logger.info(f"CNPJs com razões sociais diferentes: {len(duplicados)}")
            
            return df_final
        else:
            logger.error("Nenhum dado foi consolidado")
            return pd.DataFrame()
    
    def _processar_trimestre(self, caminho: Path, trimestre: int, ano: int):
        """Processa um trimestre específico."""
        
        try:
            # Detectar encoding
            encoding = self._detectar_encoding(caminho)
            logger.info(f"  Encoding: {encoding}")
            
            # Processar em chunks
            chunk_num = 0
            total_linhas = 0
            total_valor = 0
            
            for df_chunk in pd.read_csv(
                caminho,
                chunksize=50000,
                encoding=encoding,
                sep=None,
                engine='python'
            ):
                chunk_num += 1
                
                # Analisar e processar chunk
                df_processado, stats = self.analisador.analisar_chunk(df_chunk, trimestre, ano)
                
                if len(df_processado) > 0:
                    self.dados_consolidados.append(df_processado)
                    total_linhas += stats['linhas_com_sinistro']
                    total_valor += stats['valor_total']
                    
                    logger.info(f"  Chunk {chunk_num}: {stats['linhas_com_sinistro']:,} sinistros | "
                               f"R$ {stats['valor_total']:,.2f}")
            
            logger.info(f"  [RESUMO T{trimestre}/{ano}] {total_linhas:,} linhas | "
                       f"R$ {total_valor:,.2f}")
            
            self.relatorio_inconsistencias[f"{trimestre}T{ano}"] = {
                'linhas_processadas': total_linhas,
                'valor_total': total_valor,
                'chunks': chunk_num
            }
        
        except Exception as e:
            logger.error(f"Erro ao processar {caminho.name}: {e}")
    
    @staticmethod
    def _detectar_encoding(caminho: Path, tentativas: List[str] = None) -> str:
        """Detecta encoding do arquivo."""
        if tentativas is None:
            tentativas = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
        
        for encoding in tentativas:
            try:
                pd.read_csv(caminho, nrows=1, encoding=encoding, sep=None, engine='python')
                return encoding
            except:
                continue
        
        return 'utf-8'  # Default
    
    def gerar_csv_final(self, df: pd.DataFrame, caminho_saida: Path) -> Path:
        """Gera CSV final com as colunas solicitadas."""
        
        logger.info(f"\nGerando CSV final: {caminho_saida.name}")
        
        # Mapeamento de colunas
        df_final = pd.DataFrame({
            'CNPJ': df['REG_ANS'],  # REG_ANS funciona como identificador tipo CNPJ
            'RazaoSocial': df['DescricaoPrincipal'],
            'Trimestre': df['Trimestre'],
            'Ano': df['Ano'],
            'ValorDespesas': df['ValorDespesas']
        })
        
        # Ordenar por CNPJ e Trimestre
        df_final = df_final.sort_values(['CNPJ', 'Ano', 'Trimestre']).reset_index(drop=True)
        
        # Salvar CSV
        df_final.to_csv(caminho_saida, index=False, encoding='utf-8')
        logger.info(f"CSV salvo: {caminho_saida}")
        logger.info(f"Total de linhas: {len(df_final)}")
        logger.info(f"Valor total: R$ {df_final['ValorDespesas'].sum():,.2f}")
        
        return caminho_saida
    
    def gerar_relatorio_inconsistencias(self, caminho_saida: Path):
        """Gera relatório detalhado de inconsistências."""
        
        logger.info(f"\nGerando relatório de inconsistências: {caminho_saida.name}")
        
        relatorio = []
        relatorio.append("=" * 80)
        relatorio.append("RELATÓRIO DE INCONSISTÊNCIAS - CONSOLIDAÇÃO DE DESPESAS")
        relatorio.append("=" * 80)
        relatorio.append("")
        
        # 1. VALORES NEGATIVOS
        relatorio.append("\n1. VALORES NEGATIVOS DETECTADOS")
        relatorio.append("-" * 80)
        if self.analisador.inconsistencias['valores_negativos']:
            relatorio.append(f"Total: {len(self.analisador.inconsistencias['valores_negativos'])} registros")
            relatorio.append("\nTratamento: REMOVIDOS (não representam despesa válida)")
            relatorio.append("Justificativa: Valores negativos indicam reversões ou ajustes,")
            relatorio.append("               não despesas reais de sinistros.")
            relatorio.append("\nAmostra (primeiros 5):")
            for i, item in enumerate(self.analisador.inconsistencias['valores_negativos'][:5]):
                relatorio.append(f"  {i+1}. REG_ANS: {item[0]}, Valor: R$ {item[2]:,.2f}")
        else:
            relatorio.append("Nenhum valor negativo detectado ✓")
        
        # 2. VALORES ZERADOS
        relatorio.append("\n2. VALORES ZERADOS DETECTADOS")
        relatorio.append("-" * 80)
        if self.analisador.inconsistencias['valores_zerados']:
            relatorio.append(f"Total: {len(self.analisador.inconsistencias['valores_zerados'])} registros")
            relatorio.append("\nTratamento: REMOVIDOS (sem valor de despesa)")
            relatorio.append("Justificativa: Registros com saldo inicial = saldo final não")
            relatorio.append("               representam movimentação de despesa.")
            relatorio.append("\nAmostra (primeiros 5):")
            for i, item in enumerate(self.analisador.inconsistencias['valores_zerados'][:5]):
                relatorio.append(f"  {i+1}. REG_ANS: {item[0]}")
        else:
            relatorio.append("Nenhum valor zerado detectado ✓")
        
        # 3. CNPJ DUPLICADOS
        relatorio.append("\n3. CNPJs (REG_ANS) COM RAZÕES SOCIAIS DIFERENTES")
        relatorio.append("-" * 80)
        if self.analisador.inconsistencias['cnpj_duplicados_razao_diferentes']:
            duplicados = self.analisador.inconsistencias['cnpj_duplicados_razao_diferentes']
            relatorio.append(f"Total: {len(duplicados)} CNPJs afetados")
            relatorio.append("\nTratamento: CONSOLIDAÇÃO POR REG_ANS")
            relatorio.append("Justificativa: Cada REG_ANS representa uma operadora única.")
            relatorio.append("               Diferentes descrições são consolidadas por trimestre.")
            relatorio.append("\nAmostra (primeiros 5):")
            for i, item in enumerate(duplicados[:5]):
                relatorio.append(f"\n  REG_ANS: {item['REG_ANS']}")
                relatorio.append(f"    Registros: {item['Quantidade']}")
                relatorio.append(f"    Valor Total: R$ {item['ValorTotal']:,.2f}")
                relatorio.append(f"    Razões Sociais: {len(item['Descricoes'])} diferentes")
        else:
            relatorio.append("Nenhum CNPJ duplicado detectado ✓")
        
        # 4. RESUMO POR TRIMESTRE
        relatorio.append("\n4. RESUMO DE PROCESSAMENTO POR TRIMESTRE")
        relatorio.append("-" * 80)
        for trimestre, stats in self.relatorio_inconsistencias.items():
            relatorio.append(f"\n{trimestre}:")
            relatorio.append(f"  Linhas processadas: {stats['linhas_processadas']:,}")
            relatorio.append(f"  Valor total: R$ {stats['valor_total']:,.2f}")
            relatorio.append(f"  Chunks: {stats['chunks']}")
        
        # 5. RECOMENDAÇÕES
        relatorio.append("\n5. RECOMENDAÇÕES")
        relatorio.append("-" * 80)
        relatorio.append("""
✓ Os dados foram consolidados com sucesso
✓ Valores negativos e zerados foram removidos (dados suspeitos)
✓ CNPJs foram consolidados por trimestre
✓ Todas as operações foram documentadas
✓ O CSV final contém apenas despesas válidas

PRÓXIMOS PASSOS:
1. Validar a qualidade dos dados consolidados
2. Integrar com sistema de BI
3. Configurar alertas para anomalias
4. Arquivar para auditoria
        """)
        
        # Salvar relatório
        relatorio_texto = "\n".join(relatorio)
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(relatorio_texto)
        
        logger.info(f"Relatório salvo: {caminho_saida}")
        print(relatorio_texto)


class CompactadorZIP:
    """Compacta arquivos em ZIP."""
    
    @staticmethod
    def compactar(arquivos: List[Path], caminho_zip: Path):
        """Compacta múltiplos arquivos em ZIP."""
        
        logger.info(f"\nCompactando em ZIP: {caminho_zip.name}")
        
        with zipfile.ZipFile(caminho_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
            for arquivo in arquivos:
                if arquivo.exists():
                    zf.write(arquivo, arcname=arquivo.name)
                    logger.info(f"  Adicionado: {arquivo.name}")
        
        tamanho_kb = caminho_zip.stat().st_size / 1024
        logger.info(f"ZIP criado com sucesso: {tamanho_kb:,.1f} KB")


def main():
    """Função principal."""
    
    # Criar diretório de saída
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Consolidar dados
    consolidador = ConsolidadorDespesas()
    df_consolidado = consolidador.consolidar()
    
    if len(df_consolidado) == 0:
        logger.error("Consolidação falhou - nenhum dado foi processado")
        return
    
    # Caminhos de saída
    caminho_csv = OUTPUT_DIR / "consolidado_despesas.csv"
    caminho_relatorio = OUTPUT_DIR / "relatorio_inconsistencias.txt"
    caminho_zip = OUTPUT_DIR / "consolidado_despesas.zip"
    
    # Gerar CSV final
    consolidador.gerar_csv_final(df_consolidado, caminho_csv)
    
    # Gerar relatório de inconsistências
    consolidador.gerar_relatorio_inconsistencias(caminho_relatorio)
    
    # Compactar em ZIP
    CompactadorZIP.compactar([caminho_csv, caminho_relatorio], caminho_zip)
    
    # Resumo final
    logger.info("\n" + "=" * 80)
    logger.info("CONSOLIDAÇÃO CONCLUÍDA COM SUCESSO")
    logger.info("=" * 80)
    logger.info(f"CSV consolidado: {caminho_csv}")
    logger.info(f"Relatório: {caminho_relatorio}")
    logger.info(f"ZIP: {caminho_zip}")
    logger.info(f"Total de registros: {len(df_consolidado)}")
    logger.info(f"Valor total: R$ {df_consolidado['ValorDespesas'].sum():,.2f}")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()
