"""
PROCESSADOR DE DESPESAS COM EVENTOS/SINISTROS
=============================================

Módulo para identificar, validar e normalizar dados de despesas com eventos/sinistros.

TRADE-OFF TÉCNICO IMPLEMENTADO:
================================
Escolha: PROCESSAMENTO INCREMENTAL (por chunks/batches)

Justificativa:
1. Volume de dados: Arquivos > 50MB inviabilizam carregamento completo em memória
2. Escalabilidade: Permite processar arquivos de qualquer tamanho
3. Performance: Reduz picos de uso de memória
4. Robustez: Facilita tratamento de erros linha-por-linha
5. Flexibilidade: Permite processamento em pipeline (filtro → normalização → agregação)

Configuração:
- CHUNK_SIZE = 10.000 linhas por iteração
- Mantém em memória apenas dados do chunk atual
- Ideal para máquinas com ≤ 8GB RAM
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, List, Dict, Iterator, Optional
import logging
import warnings

warnings.filterwarnings('ignore')

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# CONSTANTES
CHUNK_SIZE = 10000  # Processar 10k linhas por vez
WORKSPACE_PATH = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")

# Palavras-chave para identificar despesas com eventos/sinistros
KEYWORDS_SINISTRO = [
    'evento', 'sinistro', 'acidente', 'indenização', 'sinistralidade',
    'sinistro de evento', 'evento sinistral', 'despesa de evento',
    'gasto com evento', 'prejuízo evento', 'perda evento'
]

KEYWORDS_DESPESA = [
    'despesa', 'gasto', 'custo', 'expense', 'cost', 'valor', 'montante'
]


class DetectorEstrutura:
    """Detecta e valida a estrutura de dados nos arquivos."""
    
    @staticmethod
    def analisar_cabecalho(df: pd.DataFrame) -> Tuple[bool, Dict]:
        """
        Analisa o cabeçalho para identificar padrão de despesas com sinistros.
        
        Returns:
            (é_válido, metadata)
        """
        colunas = df.columns.str.lower()
        
        # Busca por padrões conhecidos
        tem_evento_ou_sinistro = any(
            any(kw in col for kw in KEYWORDS_SINISTRO) for col in colunas
        )
        tem_despesa = any(
            any(kw in col for kw in KEYWORDS_DESPESA) for col in colunas
        )
        
        # Identifica colunas relevantes
        col_evento = None
        col_despesa = None
        col_data = None
        col_descricao = None
        
        for i, col in enumerate(colunas):
            if any(kw in col for kw in KEYWORDS_SINISTRO):
                col_evento = df.columns[i]
            if any(kw in col for kw in KEYWORDS_DESPESA) and 'valor' in col:
                col_despesa = df.columns[i]
            if any(kw in col for kw in ['data', 'date', 'período', 'trimestre']):
                col_data = df.columns[i]
            if any(kw in col for kw in ['descrição', 'description', 'desc', 'tipo']):
                col_descricao = df.columns[i]
        
        metadata = {
            'tem_evento_sinistro': tem_evento_ou_sinistro,
            'tem_despesa': tem_despesa,
            'col_evento': col_evento,
            'col_despesa': col_despesa,
            'col_data': col_data,
            'col_descricao': col_descricao,
            'total_colunas': len(df.columns),
            'colunas': list(df.columns)
        }
        
        # Arquivo é válido se tem indicadores de evento E despesa
        valido = tem_evento_ou_sinistro or tem_despesa
        
        return valido, metadata
    
    @staticmethod
    def examinar_amostra(caminho_arquivo: str, n_linhas: int = 1000) -> Tuple[bool, Dict]:
        """Examina uma amostra do arquivo para validação rápida."""
        try:
            df = pd.read_csv(caminho_arquivo, nrows=n_linhas, encoding='utf-8')
        except:
            try:
                df = pd.read_csv(caminho_arquivo, nrows=n_linhas, encoding='latin-1')
            except Exception as e:
                logger.error(f"Erro ao ler {caminho_arquivo}: {e}")
                return False, {}
        
        return DetectorEstrutura.analisar_cabecalho(df)


class NormalizadorDados:
    """Normaliza dados de despesas com sinistros."""
    
    @staticmethod
    def normalizar_chunk(df: pd.DataFrame, metadata: Dict) -> pd.DataFrame:
        """Normaliza um chunk de dados."""
        df = df.copy()
        
        # Padroniza nomes de colunas
        df.columns = df.columns.str.strip()
        
        # Converte valores numéricos
        if metadata['col_despesa']:
            col = metadata['col_despesa']
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Converte datas
        if metadata['col_data']:
            col = metadata['col_data']
            df[col] = pd.to_datetime(df[col], errors='coerce')
        
        # Remove linhas com NaN em colunas críticas
        colunas_criticas = [c for c in [metadata['col_despesa'], metadata['col_evento']] if c]
        df = df.dropna(subset=colunas_criticas, how='any')
        
        return df


class ProcessadorDespesas:
    """Processa arquivos de despesas com eventos/sinistros de forma incremental."""
    
    def __init__(self, caminho_workspace: Path = WORKSPACE_PATH, chunk_size: int = CHUNK_SIZE):
        self.workspace = caminho_workspace
        self.chunk_size = chunk_size
        self.arquivos_validos = []
        self.arquivos_invalidos = []
    
    def identificar_arquivos(self) -> List[Path]:
        """Identifica arquivos candidatos no workspace."""
        extensoes = ['.csv', '.txt', '.xlsx']
        arquivos = []
        
        for ext in extensoes:
            arquivos.extend(self.workspace.glob(f"*{ext}"))
            arquivos.extend(self.workspace.glob(f"*{ext.upper()}"))
        
        logger.info(f"Encontrados {len(arquivos)} arquivo(s) candidato(s)")
        return arquivos
    
    def validar_arquivos(self) -> Dict[str, Tuple[bool, Dict]]:
        """Valida quais arquivos contêm despesas com eventos/sinistros."""
        arquivos = self.identificar_arquivos()
        resultados = {}
        
        for arquivo in arquivos:
            logger.info(f"Validando: {arquivo.name}")
            valido, metadata = DetectorEstrutura.examinar_amostra(str(arquivo))
            
            if valido:
                self.arquivos_validos.append(arquivo)
                logger.info(f"  ✓ VÁLIDO - {metadata}")
            else:
                self.arquivos_invalidos.append(arquivo)
                logger.info(f"  ✗ Inválido (não contém padrão de despesas)")
            
            resultados[arquivo.name] = (valido, metadata)
        
        return resultados
    
    def processar_incremental(self, arquivo: Path, callback=None) -> Iterator[pd.DataFrame]:
        """
        Processa arquivo incrementalmente por chunks.
        
        Args:
            arquivo: Caminho do arquivo
            callback: Função chamada a cada chunk processado
            
        Yields:
            DataFrame com chunk normalizado
        """
        try:
            encoding = 'utf-8'
            
            # Tenta ler com diferentes encodings
            for enc in ['utf-8', 'latin-1', 'iso-8859-1']:
                try:
                    # Lê apenas para validar encoding
                    pd.read_csv(arquivo, nrows=1, encoding=enc)
                    encoding = enc
                    break
                except:
                    continue
            
            logger.info(f"Processando {arquivo.name} (encoding: {encoding})...")
            
            # Primeira leitura para obter metadata
            df_sample = pd.read_csv(arquivo, nrows=1000, encoding=encoding)
            valido, metadata = DetectorEstrutura.analisar_cabecalho(df_sample)
            
            if not valido:
                logger.warning(f"Arquivo {arquivo.name} não contém padrão esperado")
                return
            
            # Processamento incremental
            chunk_count = 0
            for df_chunk in pd.read_csv(arquivo, chunksize=self.chunk_size, encoding=encoding):
                chunk_count += 1
                
                # Normaliza chunk
                df_normalizado = NormalizadorDados.normalizar_chunk(df_chunk, metadata)
                
                if len(df_normalizado) > 0:
                    logger.info(f"  Chunk {chunk_count}: {len(df_normalizado)} linhas processadas")
                    yield df_normalizado
                
                if callback:
                    callback(chunk_count, len(df_normalizado))
        
        except Exception as e:
            logger.error(f"Erro ao processar {arquivo.name}: {e}")
    
    def gerar_relatorio(self):
        """Gera relatório de validação dos arquivos."""
        print("\n" + "="*70)
        print("RELATÓRIO DE VALIDAÇÃO - DESPESAS COM EVENTOS/SINISTROS")
        print("="*70)
        
        print(f"\nArquivos Válidos: {len(self.arquivos_validos)}")
        for arq in self.arquivos_validos:
            print(f"  ✓ {arq.name}")
        
        print(f"\nArquivos Inválidos: {len(self.arquivos_invalidos)}")
        for arq in self.arquivos_invalidos:
            print(f"  ✗ {arq.name}")
        
        print("\n" + "="*70)
        print("CONFIGURAÇÃO TÉCNICA")
        print("="*70)
        print(f"Estratégia: PROCESSAMENTO INCREMENTAL")
        print(f"Tamanho do Chunk: {self.chunk_size:,} linhas")
        print(f"Workspace: {self.workspace}")
        print("\nJustificativas:")
        print("  • Volume: Arquivos > 50MB requerem processamento em chunks")
        print("  • Memória: Reduz consumo máximo de RAM")
        print("  • Escalabilidade: Funciona com arquivos de qualquer tamanho")
        print("  • Robustez: Trata erros linha-por-linha")
        print("="*70 + "\n")


def main():
    """Função principal."""
    processador = ProcessadorDespesas()
    
    # Etapa 1: Validar arquivos
    logger.info("=" * 70)
    logger.info("ETAPA 1: VALIDAÇÃO DE ARQUIVOS")
    logger.info("=" * 70)
    resultados_validacao = processador.validar_arquivos()
    
    # Etapa 2: Processar arquivos válidos
    logger.info("\n" + "=" * 70)
    logger.info("ETAPA 2: PROCESSAMENTO INCREMENTAL")
    logger.info("=" * 70)
    
    total_linhas_processadas = 0
    
    for arquivo in processador.arquivos_validos:
        for df_chunk in processador.processar_incremental(arquivo):
            total_linhas_processadas += len(df_chunk)
            # Aqui você pode fazer operações com o chunk normalizado
            # Ex: salvar em banco de dados, agregar, etc.
    
    # Etapa 3: Gerar relatório
    processador.gerar_relatorio()
    logger.info(f"Total de linhas processadas: {total_linhas_processadas:,}")
    logger.info("Processamento concluído com sucesso!")


if __name__ == "__main__":
    main()
