"""
ANALISADOR ESTATÍSTICO DE DESPESAS
===================================

Módulo para análise agregada dos dados de despesas com eventos/sinistros.
Utiliza processamento incremental para gerar estatísticas sem sobrecarregar memória.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List
import logging
from collections import defaultdict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

WORKSPACE_PATH = Path(r"c:\Users\jcdet\Documents\Teste Estagio v2.0")
CHUNK_SIZE = 10000


class AnalisadorEstatistico:
    """Analisa estatísticas de despesas de forma incremental."""
    
    def __init__(self, chunk_size: int = CHUNK_SIZE):
        self.chunk_size = chunk_size
        self.totais = defaultdict(float)
        self.contadores = defaultdict(int)
        self.minimos = defaultdict(lambda: float('inf'))
        self.maximos = defaultdict(lambda: float('-inf'))
        self.chunks_processados = 0
    
    def processar_arquivo_incremental(
        self, 
        arquivo: Path, 
        col_valor: str,
        col_tipo: str = None
    ) -> Dict:
        """
        Processa arquivo e coleta estatísticas de forma incremental.
        
        Args:
            arquivo: Caminho do arquivo
            col_valor: Nome da coluna com valores de despesa
            col_tipo: Nome da coluna com tipo de evento (opcional)
        
        Returns:
            Dicionário com estatísticas agregadas
        """
        stats = {
            'arquivo': arquivo.name,
            'total_geral': 0,
            'quantidade_registros': 0,
            'valor_medio': 0,
            'valor_minimo': float('inf'),
            'valor_maximo': float('-inf'),
            'desvio_padrao': 0,
            'por_tipo': defaultdict(lambda: {'total': 0, 'quantidade': 0, 'media': 0})
        }
        
        try:
            # Detecta encoding
            encoding = 'utf-8'
            for enc in ['utf-8', 'latin-1', 'iso-8859-1']:
                try:
                    pd.read_csv(arquivo, nrows=1, encoding=enc)
                    encoding = enc
                    break
                except:
                    continue
            
            logger.info(f"Analisando {arquivo.name}...")
            
            valores_todos = []
            
            # Processamento incremental
            for i, df_chunk in enumerate(pd.read_csv(
                arquivo, 
                chunksize=self.chunk_size, 
                encoding=encoding
            )):
                # Valida coluna de valor
                if col_valor not in df_chunk.columns:
                    logger.warning(f"Coluna '{col_valor}' não encontrada em {arquivo.name}")
                    break
                
                # Converte para numérico
                df_chunk[col_valor] = pd.to_numeric(df_chunk[col_valor], errors='coerce')
                
                # Remove NaN
                df_chunk = df_chunk.dropna(subset=[col_valor])
                
                if len(df_chunk) == 0:
                    continue
                
                # Coleta valores
                valores = df_chunk[col_valor].values
                valores_todos.extend(valores)
                
                # Atualiza estatísticas globais
                stats['total_geral'] += valores.sum()
                stats['quantidade_registros'] += len(valores)
                stats['valor_minimo'] = min(stats['valor_minimo'], valores.min())
                stats['valor_maximo'] = max(stats['valor_maximo'], valores.max())
                
                # Estatísticas por tipo (se fornecido)
                if col_tipo and col_tipo in df_chunk.columns:
                    for tipo in df_chunk[col_tipo].unique():
                        subset = df_chunk[df_chunk[col_tipo] == tipo][col_valor]
                        stats['por_tipo'][str(tipo)]['total'] += subset.sum()
                        stats['por_tipo'][str(tipo)]['quantidade'] += len(subset)
                
                logger.info(f"  Chunk {i+1}: {len(valores):,} registros | "
                           f"Subtotal: R${valores.sum():,.2f}")
            
            # Calcula média e desvio padrão
            if stats['quantidade_registros'] > 0:
                stats['valor_medio'] = stats['total_geral'] / stats['quantidade_registros']
                if len(valores_todos) > 1:
                    stats['desvio_padrao'] = float(np.std(valores_todos))
            
            # Finaliza cálculos por tipo
            for tipo in stats['por_tipo']:
                qt = stats['por_tipo'][tipo]['quantidade']
                if qt > 0:
                    stats['por_tipo'][tipo]['media'] = stats['por_tipo'][tipo]['total'] / qt
            
            logger.info(f"✓ Análise completa: {stats['quantidade_registros']:,} registros")
        
        except Exception as e:
            logger.error(f"Erro ao analisar {arquivo.name}: {e}")
        
        return stats
    
    def gerar_relatorio_html(self, stats_lista: List[Dict], caminho_saida: str):
        """Gera relatório HTML com as estatísticas."""
        html = """
        <!DOCTYPE html>
        <html lang="pt-BR">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Relatório de Despesas com Eventos/Sinistros</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }
                h1 { color: #333; border-bottom: 3px solid #007bff; padding-bottom: 10px; }
                .arquivo-section { margin-bottom: 30px; padding: 15px; background: #f9f9f9; border-left: 4px solid #007bff; }
                .arquivo-section h2 { color: #007bff; margin-top: 0; }
                table { width: 100%; border-collapse: collapse; margin-top: 10px; }
                th { background-color: #007bff; color: white; padding: 10px; text-align: left; }
                td { padding: 8px; border-bottom: 1px solid #ddd; }
                tr:hover { background-color: #f0f0f0; }
                .destaque { font-weight: bold; color: #d9534f; }
                .positivo { color: #5cb85c; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Relatório de Despesas com Eventos/Sinistros</h1>
        """
        
        for stats in stats_lista:
            html += f"""
                <div class="arquivo-section">
                    <h2>{stats['arquivo']}</h2>
                    <table>
                        <tr>
                            <th>Métrica</th>
                            <th>Valor</th>
                        </tr>
                        <tr>
                            <td>Total de Registros</td>
                            <td class="destaque">{stats['quantidade_registros']:,}</td>
                        </tr>
                        <tr>
                            <td>Despesa Total</td>
                            <td class="positivo">R$ {stats['total_geral']:,.2f}</td>
                        </tr>
                        <tr>
                            <td>Despesa Média</td>
                            <td>R$ {stats['valor_medio']:,.2f}</td>
                        </tr>
                        <tr>
                            <td>Valor Mínimo</td>
                            <td>R$ {stats['valor_minimo']:,.2f}</td>
                        </tr>
                        <tr>
                            <td>Valor Máximo</td>
                            <td>R$ {stats['valor_maximo']:,.2f}</td>
                        </tr>
                        <tr>
                            <td>Desvio Padrão</td>
                            <td>R$ {stats['desvio_padrao']:,.2f}</td>
                        </tr>
                    </table>
            """
            
            if stats['por_tipo']:
                html += """
                    <h3>Análise por Tipo de Evento/Sinistro</h3>
                    <table>
                        <tr>
                            <th>Tipo</th>
                            <th>Total</th>
                            <th>Quantidade</th>
                            <th>Média</th>
                        </tr>
                """
                for tipo, dados in sorted(stats['por_tipo'].items()):
                    html += f"""
                        <tr>
                            <td>{tipo}</td>
                            <td>R$ {dados['total']:,.2f}</td>
                            <td>{dados['quantidade']:,}</td>
                            <td>R$ {dados['media']:,.2f}</td>
                        </tr>
                    """
                html += "</table>"
            
            html += "</div>"
        
        html += """
            </div>
        </body>
        </html>
        """
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(html)
        
        logger.info(f"Relatório HTML salvo em: {caminho_saida}")


def main():
    """Função principal para análise."""
    logger.info("Iniciando análise estatística...")
    
    analisador = AnalisadorEstatistico()
    
    # Detecta arquivos CSV
    arquivos = list(WORKSPACE_PATH.glob("*.csv"))
    
    if not arquivos:
        logger.error("Nenhum arquivo CSV encontrado no workspace")
        return
    
    stats_lista = []
    
    for arquivo in arquivos:
        # Aqui você precisa identificar qual coluna contém os valores de despesa
        # Este é um exemplo - você pode precisar ajustar para seus dados reais
        
        # Tenta identificar automaticamente as colunas
        try:
            df_sample = pd.read_csv(arquivo, nrows=5, encoding='utf-8')
        except:
            df_sample = pd.read_csv(arquivo, nrows=5, encoding='latin-1')
        
        logger.info(f"\nColunas em {arquivo.name}:")
        for i, col in enumerate(df_sample.columns):
            logger.info(f"  {i}: {col}")
        
        # Tenta encontrar coluna de valor automaticamente
        col_valor = None
        for col in df_sample.columns:
            if any(kw in col.lower() for kw in ['valor', 'amount', 'despesa', 'custo']):
                col_valor = col
                break
        
        if col_valor:
            logger.info(f"Coluna de valor identificada: {col_valor}")
            stats = analisador.processar_arquivo_incremental(arquivo, col_valor)
            stats_lista.append(stats)
        else:
            logger.warning(f"Não foi possível identificar coluna de valor em {arquivo.name}")
    
    # Gera relatório HTML
    if stats_lista:
        relatorio_path = WORKSPACE_PATH / "relatorio_despesas.html"
        analisador.gerar_relatorio_html(stats_lista, str(relatorio_path))


if __name__ == "__main__":
    main()
