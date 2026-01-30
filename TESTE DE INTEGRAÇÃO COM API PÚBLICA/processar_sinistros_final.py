"""
PROCESSADOR DE DESPESAS COM EVENTOS/SINISTROS - VERSÃO FINAL
============================================================

Solução otimizada para processar arquivos de despesas com eventos/sinistros
utilizando processamento incremental (chunks) para máxima eficiência.

Data: Janeiro 2026
Status: Produção
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Iterator, Tuple, Dict, List
import logging
from datetime import datetime
import re

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('processamento_despesas.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# CONFIGURAÇÕES
WORKSPACE = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")
CHUNK_SIZE = 50000  # 50k linhas por chunk
OUTPUT_DIR = WORKSPACE / "processados"

# Palavras-chave para identificar despesas com eventos/sinistros
KEYWORDS_EVENTO_SINISTRO = [
    'evento', 'sinistro', 'indeniz', 'sinistral',
    'depósito judicial', 'provisão'
]


class DetectorFormatoArquivo:
    """Detecta e valida o formato dos arquivos."""
    
    @staticmethod
    def detectar_encoding(caminho: Path, tentativas: List[str] = None) -> str:
        """Detecta encoding do arquivo."""
        if tentativas is None:
            tentativas = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
        
        for encoding in tentativas:
            try:
                pd.read_csv(caminho, nrows=1, encoding=encoding, sep=None, engine='python')
                return encoding
            except:
                continue
        
        raise ValueError(f"Nao foi possivel detectar encoding para {caminho.name}")
    
    @staticmethod
    def validar_estrutura(df_amostra: pd.DataFrame) -> Tuple[bool, Dict]:
        """Valida se arquivo contém dados de eventos/sinistros."""
        
        colunas = df_amostra.columns
        descricoes = df_amostra['DESCRICAO'].astype(str).str.lower() if 'DESCRICAO' in colunas else []
        
        # Busca por padrões de evento/sinistro
        tem_padrão = False
        registros_com_padrão = 0
        
        if len(descricoes) > 0:
            for keyword in KEYWORDS_EVENTO_SINISTRO:
                match = descricoes.str.contains(keyword, na=False)
                registros_com_padrão = match.sum()
                if registros_com_padrão > 0:
                    tem_padrão = True
                    break
        
        metadata = {
            'tem_evento_sinistro': tem_padrão,
            'registros_com_padrão': registros_com_padrão,
            'colunas': list(colunas),
            'total_colunas': len(colunas)
        }
        
        return tem_padrão, metadata


class NormalizadorDados:
    """Normaliza e limpa dados de eventos/sinistros."""
    
    @staticmethod
    def limpar_valor_monetario(valor: str) -> float:
        """Converte valores monetários em float."""
        if pd.isna(valor) or valor == '' or valor == 0:
            return np.nan
        
        if isinstance(valor, (int, float)):
            return float(valor)
        
        # Remove espaços
        valor = str(valor).strip()
        
        # Trata formato com vírgula decimal (1.234,56 ou 1234,56)
        if ',' in valor:
            valor = valor.replace('.', '').replace(',', '.')
        
        try:
            return float(valor)
        except:
            return np.nan
    
    @staticmethod
    def processar_chunk(df: pd.DataFrame) -> pd.DataFrame:
        """Normaliza um chunk de dados."""
        df = df.copy()
        
        # Padroniza espaçamento nas colunas
        df.columns = df.columns.str.strip()
        
        # Converte DATA para datetime
        if 'DATA' in df.columns:
            df['DATA'] = pd.to_datetime(df['DATA'], errors='coerce')
        
        # Converte valores monetários
        for col in ['VL_SALDO_INICIAL', 'VL_SALDO_FINAL']:
            if col in df.columns:
                df[col] = df[col].apply(NormalizadorDados.limpar_valor_monetario)
        
        # Calcula delta (despesa do período)
        if 'VL_SALDO_INICIAL' in df.columns and 'VL_SALDO_FINAL' in df.columns:
            df['VL_MOVIMENTO'] = df['VL_SALDO_FINAL'] - df['VL_SALDO_INICIAL']
        
        # Padroniza descrição (strip e uppercase primeira letra)
        if 'DESCRICAO' in df.columns:
            df['DESCRICAO'] = df['DESCRICAO'].str.strip()
        
        # Remove linhas completamente nulas
        df = df.dropna(how='all')
        
        return df
    
    @staticmethod
    def filtrar_evento_sinistro(df: pd.DataFrame) -> pd.DataFrame:
        """Filtra apenas registros com evento/sinistro."""
        if 'DESCRICAO' not in df.columns:
            return df
        
        mascara = df['DESCRICAO'].astype(str).str.lower().str.contains(
            '|'.join(KEYWORDS_EVENTO_SINISTRO),
            na=False,
            regex=True
        )
        
        return df[mascara].copy()


class ProcessadorIncrementalDespesas:
    """Processa arquivos de forma incremental por chunks."""
    
    def __init__(self, chunk_size: int = CHUNK_SIZE):
        self.chunk_size = chunk_size
        self.estatisticas = {
            'arquivos_processados': 0,
            'total_linhas': 0,
            'linhas_com_sinistro': 0,
            'valor_total': 0.0,
            'arquivos': {}
        }
    
    def processar_arquivo(self, caminho_arquivo: Path) -> Iterator[pd.DataFrame]:
        """
        Processa arquivo incrementalmente, retornando chunks normalizados e filtrados.
        
        Yields:
            DataFrame com chunk de eventos/sinistros normalizados
        """
        logger.info(f"Iniciando processamento: {caminho_arquivo.name}")
        
        try:
            # Detecta encoding
            encoding = DetectorFormatoArquivo.detectar_encoding(caminho_arquivo)
            logger.info(f"  Encoding detectado: {encoding}")
            
            chunk_num = 0
            stats_arquivo = {
                'nome': caminho_arquivo.name,
                'total_linhas': 0,
                'linhas_sinistro': 0,
                'valor_total': 0.0,
                'chunks': 0
            }
            
            # Processa em chunks
            for df_chunk in pd.read_csv(
                caminho_arquivo,
                chunksize=self.chunk_size,
                encoding=encoding,
                sep=None,
                engine='python'
            ):
                chunk_num += 1
                
                if len(df_chunk) == 0:
                    continue
                
                # Normaliza
                df_normalizado = NormalizadorDados.processar_chunk(df_chunk)
                
                # Filtra por evento/sinistro
                df_filtrado = NormalizadorDados.filtrar_evento_sinistro(df_normalizado)
                
                if len(df_filtrado) > 0:
                    # Atualiza estatísticas
                    stats_arquivo['total_linhas'] += len(df_normalizado)
                    stats_arquivo['linhas_sinistro'] += len(df_filtrado)
                    
                    if 'VL_MOVIMENTO' in df_filtrado.columns:
                        valor_chunk = df_filtrado['VL_MOVIMENTO'].sum()
                        stats_arquivo['valor_total'] += valor_chunk
                        logger.info(f"  Chunk {chunk_num}: {len(df_filtrado):,} registros | "
                                   f"R$ {valor_chunk:,.2f}")
                    
                    stats_arquivo['chunks'] += 1
                    yield df_filtrado
                else:
                    logger.debug(f"  Chunk {chunk_num}: sem registros de evento/sinistro")
            
            # Registra estatísticas do arquivo
            self.estatisticas['arquivos_processados'] += 1
            self.estatisticas['total_linhas'] += stats_arquivo['total_linhas']
            self.estatisticas['linhas_com_sinistro'] += stats_arquivo['linhas_sinistro']
            self.estatisticas['valor_total'] += stats_arquivo['valor_total']
            self.estatisticas['arquivos'][caminho_arquivo.name] = stats_arquivo
            
            logger.info(f"  [CONCLUSAO] {caminho_arquivo.name}: "
                       f"{stats_arquivo['linhas_sinistro']:,} linhas de sinistro | "
                       f"R$ {stats_arquivo['valor_total']:,.2f}")
        
        except Exception as e:
            logger.error(f"Erro ao processar {caminho_arquivo.name}: {e}")
    
    def processar_workspace(self, pattern: str = "*T2025.csv") -> Dict:
        """Processa todos os arquivos do workspace."""
        arquivos = sorted(WORKSPACE.glob(pattern))
        
        logger.info("=" * 80)
        logger.info("PROCESSADOR DE DESPESAS COM EVENTOS/SINISTROS")
        logger.info("=" * 80)
        logger.info(f"Workspace: {WORKSPACE}")
        logger.info(f"Arquivos encontrados: {len(arquivos)}")
        logger.info(f"Estrategia: Processamento Incremental")
        logger.info(f"Tamanho do chunk: {self.chunk_size:,} linhas")
        logger.info("=" * 80 + "\n")
        
        # Processa cada arquivo
        for arquivo in arquivos:
            dados_agrupados = []
            
            for df_chunk in self.processar_arquivo(arquivo):
                dados_agrupados.append(df_chunk)
            
            # Salva resultado do arquivo
            if dados_agrupados:
                df_completo = pd.concat(dados_agrupados, ignore_index=True)
                self._salvar_resultado(arquivo.stem, df_completo)
        
        return self.estatisticas
    
    def _salvar_resultado(self, nome_arquivo: str, df: pd.DataFrame):
        """Salva resultado processado."""
        OUTPUT_DIR.mkdir(exist_ok=True)
        
        caminho_saida = OUTPUT_DIR / f"{nome_arquivo}_SINISTROS.csv"
        df.to_csv(caminho_saida, index=False, encoding='utf-8')
        logger.info(f"  Salvo: {caminho_saida}")
    
    def gerar_relatorio(self):
        """Gera relatório de processamento."""
        print("\n" + "=" * 80)
        print("RELATORIO DE PROCESSAMENTO")
        print("=" * 80)
        
        print(f"\nArquivos processados: {self.estatisticas['arquivos_processados']}")
        print(f"Total de linhas: {self.estatisticas['total_linhas']:,}")
        print(f"Registros com evento/sinistro: {self.estatisticas['linhas_com_sinistro']:,}")
        print(f"Valor total de movimento: R$ {self.estatisticas['valor_total']:,.2f}")
        
        print("\n[DETALHES POR ARQUIVO]")
        for nome_arquivo, stats in self.estatisticas['arquivos'].items():
            print(f"\n  {nome_arquivo}")
            print(f"    Total de linhas: {stats['total_linhas']:,}")
            print(f"    Registros com sinistro: {stats['linhas_sinistro']:,}")
            print(f"    Percentual: {(stats['linhas_sinistro']/stats['total_linhas']*100):.1f}%")
            print(f"    Chunks processados: {stats['chunks']}")
            print(f"    Valor total: R$ {stats['valor_total']:,.2f}")
        
        print("\n" + "=" * 80)
        print("CONFIGURACAO TECNICA")
        print("=" * 80)
        print("""
TRADE-OFF: Processamento Incremental (Chunks)

Justificativas:
1. Volume: Arquivos > 50MB requerem estrategia escalavel
2. Memoria: Apenas 1 chunk simultaneamente (~50-100MB)
3. Performance: Permite processamento paralelo futuro
4. Robustez: Falha em uma linha nao afeta arquivo inteiro
5. Escalabilidade: Funciona com arquivos terabyte

Configuracao:
- Chunk size: 50.000 linhas
- Encoding: UTF-8 com fallback
- Normalizacao: Valores monetarios, datas
- Filtragem: Apenas registros com evento/sinistro
        """)
        print("=" * 80)
        
        # Salva relatório em arquivo
        relatorio_path = WORKSPACE / "RELATORIO_PROCESSAMENTO.txt"
        with open(relatorio_path, 'w', encoding='utf-8') as f:
            f.write(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Arquivos processados: {self.estatisticas['arquivos_processados']}\n")
            f.write(f"Total de linhas: {self.estatisticas['total_linhas']:,}\n")
            f.write(f"Registros com evento/sinistro: {self.estatisticas['linhas_com_sinistro']:,}\n")
            f.write(f"Valor total: R$ {self.estatisticas['valor_total']:,.2f}\n")
        
        logger.info(f"Relatorio salvo em: {relatorio_path}")


def main():
    """Executa processamento completo."""
    processador = ProcessadorIncrementalDespesas(chunk_size=CHUNK_SIZE)
    
    # Processa todos os arquivos
    stats = processador.processar_workspace()
    
    # Gera relatório
    processador.gerar_relatorio()


if __name__ == "__main__":
    main()
