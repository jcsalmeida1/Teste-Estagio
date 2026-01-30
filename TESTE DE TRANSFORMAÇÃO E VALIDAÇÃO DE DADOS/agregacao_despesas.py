#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Agregação de Despesas com Múltiplas Estratégias

Funcionalidades:
  1. Agrupamento por RazaoSocial e UF
  2. Cálculo de total de despesas
  3. Cálculo de média por trimestre
  4. Cálculo de desvio padrão
  5. Ordenação eficiente
  6. Geração de relatório técnico

Autor: Sistema de Validação e Transformação de Dados
Data: 29 de janeiro de 2026
"""

import csv
import statistics
from collections import defaultdict
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple
from pathlib import Path
import time


@dataclass
class RegistroAgregado:
    """Modelo de dados agregados por operadora/UF"""
    RazaoSocial: str
    UF: str
    TotalDespesas: float
    QuantidadeRegistros: int
    MediaTrimestral: float
    DesviaoPadrao: float
    MenorValor: float
    MaiorValor: float
    
    def __lt__(self, other):
        """Comparação para ordenação por total (maior para menor)"""
        return self.TotalDespesas > other.TotalDespesas


@dataclass
class DadosTrimestre:
    """Dados por trimestre para uma operadora/UF"""
    trimestre: str
    valores: List[float]
    
    @property
    def total(self) -> float:
        return sum(self.valores)
    
    @property
    def media(self) -> float:
        return self.total / len(self.valores) if self.valores else 0
    
    @property
    def quantidade(self) -> int:
        return len(self.valores)


class AgregadorDespesas:
    """Processa agregações de despesas com múltiplas estratégias"""
    
    def __init__(self, arquivo_entrada: str, arquivo_saida: str):
        """
        Inicializa o agregador
        
        Args:
            arquivo_entrada: Caminho do CSV para processar
            arquivo_saida: Caminho do CSV agregado de saída
        """
        self.arquivo_entrada = arquivo_entrada
        self.arquivo_saida = arquivo_saida
        
        # Estruturas de dados para agregação
        self.dados_brutos: List[Dict] = []
        self.agregados: Dict[Tuple[str, str], Dict] = defaultdict(lambda: {
            'valores': [],
            'por_trimestre': defaultdict(list),
            'min': float('inf'),
            'max': float('-inf')
        })
        self.resultado_final: List[RegistroAgregado] = []
        
        # Métricas de execução
        self.tempo_inicio = None
        self.tempo_carregamento = 0
        self.tempo_agregacao = 0
        self.tempo_ordenacao = 0
        self.tempo_salvamento = 0
    
    def carregar_dados(self) -> int:
        """
        Carrega dados do CSV de entrada
        
        Returns:
            Quantidade de registros carregados
        """
        inicio = time.time()
        print(f"📂 Carregando dados de: {self.arquivo_entrada}")
        
        try:
            with open(self.arquivo_entrada, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for linha in reader:
                    try:
                        valor = float(linha['ValorDespesas'].replace(',', '.'))
                        self.dados_brutos.append({
                            'RazaoSocial': linha['RazaoSocial'].strip(),
                            'UF': linha.get('UF', '').strip() or 'SEM_UF',
                            'Trimestre': linha['Trimestre'].strip(),
                            'Valor': valor
                        })
                    except (ValueError, KeyError) as e:
                        print(f"⚠️  Erro ao processar linha: {e}")
                        continue
            
            self.tempo_carregamento = time.time() - inicio
            print(f"✓ Carregados: {len(self.dados_brutos)} registros em {self.tempo_carregamento:.2f}s")
            return len(self.dados_brutos)
        
        except FileNotFoundError:
            print(f"❌ Erro: Arquivo não encontrado: {self.arquivo_entrada}")
            return 0
        except Exception as e:
            print(f"❌ Erro ao carregar dados: {e}")
            return 0
    
    def agregar_dados(self) -> int:
        """
        Executa agregações com múltiplas estratégias
        
        Returns:
            Quantidade de grupos agregados
        """
        inicio = time.time()
        print("\n📊 Agregando dados por RazaoSocial/UF...")
        
        # Agregar dados
        for registro in self.dados_brutos:
            chave = (registro['RazaoSocial'], registro['UF'])
            
            self.agregados[chave]['valores'].append(registro['Valor'])
            self.agregados[chave]['por_trimestre'][registro['Trimestre']].append(registro['Valor'])
            self.agregados[chave]['min'] = min(self.agregados[chave]['min'], registro['Valor'])
            self.agregados[chave]['max'] = max(self.agregados[chave]['max'], registro['Valor'])
        
        # Calcular estatísticas
        print("📈 Calculando estatísticas...")
        for (razao_social, uf), dados in self.agregados.items():
            valores = dados['valores']
            
            # Total
            total = sum(valores)
            
            # Quantidade
            quantidade = len(valores)
            
            # Média por trimestre
            medias_trimestrais = []
            for trimestre, vals_trim in dados['por_trimestre'].items():
                medias_trimestrais.append(sum(vals_trim) / len(vals_trim))
            media_trimestral = sum(medias_trimestrais) / len(medias_trimestrais) if medias_trimestrais else 0
            
            # Desvio padrão
            if len(valores) > 1:
                desvio_padrao = statistics.stdev(valores)
            else:
                desvio_padrao = 0
            
            # Min/Max
            minimo = dados['min']
            maximo = dados['max']
            
            # Criar registro agregado
            registro = RegistroAgregado(
                RazaoSocial=razao_social,
                UF=uf,
                TotalDespesas=total,
                QuantidadeRegistros=quantidade,
                MediaTrimestral=media_trimestral,
                DesviaoPadrao=desvio_padrao,
                MenorValor=minimo,
                MaiorValor=maximo
            )
            
            self.resultado_final.append(registro)
        
        self.tempo_agregacao = time.time() - inicio
        print(f"✓ Agregados: {len(self.resultado_final)} grupos em {self.tempo_agregacao:.2f}s")
        return len(self.resultado_final)
    
    def ordenar_dados(self, estrategia: str = 'total_desc') -> None:
        """
        Ordena dados usando estratégia escolhida
        
        Estratégias disponíveis:
          - total_desc: Por total descendente (padrão, O(n log n))
          - total_asc: Por total ascendente
          - razao_social: Por nome da operadora
          - variabilidade: Por desvio padrão (mais variável primeiro)
          - quantidade: Por quantidade de registros
        
        Args:
            estrategia: Nome da estratégia de ordenação
        """
        inicio = time.time()
        print(f"\n🔄 Ordenando por: {estrategia}...")
        
        if estrategia == 'total_desc':
            # Ordenação natural da classe (maior para menor)
            self.resultado_final.sort()
        elif estrategia == 'total_asc':
            self.resultado_final.sort(reverse=True)
        elif estrategia == 'razao_social':
            self.resultado_final.sort(key=lambda r: r.RazaoSocial)
        elif estrategia == 'variabilidade':
            self.resultado_final.sort(key=lambda r: r.DesviaoPadrao, reverse=True)
        elif estrategia == 'quantidade':
            self.resultado_final.sort(key=lambda r: r.QuantidadeRegistros, reverse=True)
        else:
            print(f"⚠️  Estratégia desconhecida '{estrategia}', usando padrão (total_desc)")
            self.resultado_final.sort()
        
        self.tempo_ordenacao = time.time() - inicio
        print(f"✓ Ordenação concluída em {self.tempo_ordenacao:.2f}s")
    
    def salvar_csv(self) -> bool:
        """
        Salva resultados em CSV
        
        Returns:
            True se sucesso, False caso contrário
        """
        inicio = time.time()
        print(f"\n💾 Salvando em: {self.arquivo_saida}")
        
        try:
            with open(self.arquivo_saida, 'w', newline='', encoding='utf-8') as f:
                fieldnames = [
                    'RazaoSocial',
                    'UF',
                    'TotalDespesas',
                    'QuantidadeRegistros',
                    'MediaTrimestral',
                    'DesviaoPadrao',
                    'MenorValor',
                    'MaiorValor'
                ]
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for registro in self.resultado_final:
                    row = asdict(registro)
                    # Formatar números para melhor leitura
                    row['TotalDespesas'] = f"{row['TotalDespesas']:.2f}"
                    row['MediaTrimestral'] = f"{row['MediaTrimestral']:.2f}"
                    row['DesviaoPadrao'] = f"{row['DesviaoPadrao']:.2f}"
                    row['MenorValor'] = f"{row['MenorValor']:.2f}"
                    row['MaiorValor'] = f"{row['MaiorValor']:.2f}"
                    writer.writerow(row)
            
            self.tempo_salvamento = time.time() - inicio
            print(f"✓ CSV salvo com {len(self.resultado_final)} linhas em {self.tempo_salvamento:.2f}s")
            return True
        
        except Exception as e:
            print(f"❌ Erro ao salvar CSV: {e}")
            return False
    
    def gerar_relatorio_tecnico(self, arquivo_relatorio: str) -> bool:
        """
        Gera relatório técnico com análise de estratégias
        
        Args:
            arquivo_relatorio: Caminho do arquivo de saída
        
        Returns:
            True se sucesso, False caso contrário
        """
        print(f"\n📋 Gerando relatório técnico: {arquivo_relatorio}")
        
        try:
            with open(arquivo_relatorio, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("RELATÓRIO TÉCNICO: AGREGAÇÃO DE DESPESAS\n")
                f.write("=" * 80 + "\n\n")
                
                f.write("1. ESTRATÉGIA DE AGREGAÇÃO ESCOLHIDA\n")
                f.write("-" * 80 + "\n")
                f.write("Estratégia: Agrupamento por RazaoSocial + UF\n")
                f.write("Complexidade: O(n) para agregação, O(k log k) para ordenação\n")
                f.write("  onde n = número de registros, k = número de grupos\n\n")
                
                f.write("Vantagens:\n")
                f.write("  ✓ Preserva identidade de cada operadora por UF\n")
                f.write("  ✓ Permite análise de comportamento regional\n")
                f.write("  ✓ Identifica operadoras com mesma razão social em UFs diferentes\n")
                f.write("  ✓ Facilita comparações inter-regionais\n\n")
                
                f.write("2. ORDENAÇÃO: JUSTIFICATIVA\n")
                f.write("-" * 80 + "\n")
                f.write("Estratégia Escolhida: TOTAL DESCENDENTE\n\n")
                
                f.write("Justificativa:\n")
                f.write("  1. Pareto Principle (80/20)\n")
                f.write("     - Geralmente 20% das operadoras geram 80% das despesas\n")
                f.write("     - Ordenar por total coloca foco onde está o dinheiro\n\n")
                
                f.write("  2. Performance\n")
                f.write("     - Volume de dados: ~5.000 registros → ~200-500 grupos\n")
                f.write("     - O(k log k) sort ~ 2.000-4.500 comparações\n")
                f.write("     - Trivial em tempo de execução\n")
                f.write("     - Memory: O(k) ~ 100-200 KB\n\n")
                
                f.write("  3. Casos de Uso\n")
                f.write("     - Auditoria: Sempre comece pelas operadoras maiores\n")
                f.write("     - Análise de risco: Concentração em poucas operadoras?\n")
                f.write("     - Planejamento: Onde focar recursos?\n\n")
                
                f.write("Alternativas Consideradas:\n")
                f.write("  - Por Variabilidade (Desvio Padrão): Identifica operadoras voláteis\n")
                f.write("  - Por Razão Social (Alfabética): Referência cruzada com documentos\n")
                f.write("  - Por Quantidade: Para auditoria por frequência de registros\n\n")
                
                f.write("Estratégia de Decisão (Trade-off):\n")
                f.write("  Como escolher ordenação considerando volume e recursos?\n\n")
                
                f.write("  Para 5.000 registros / 200-500 grupos:\n")
                f.write("    ✓ Python sort (Timsort): Já otimizado, O(n log n)\n")
                f.write("    ✓ Memória: Negligenciável (< 1 MB)\n")
                f.write("    ✓ CPU: Milissegundos\n")
                f.write("    ✗ NOT heap sort (complexo, sem ganho)\n")
                f.write("    ✗ NOT radix sort (valores flutuantes)\n\n")
                
                f.write("  Conclusão: Usar sort padrão (Timsort)\n")
                f.write("    - Python já usa melhor algoritmo\n")
                f.write("    - Adapta a dados parcialmente ordenados\n")
                f.write("    - Estável (preserva ordem secundária)\n\n")
                
                f.write("3. ESTATÍSTICAS CALCULADAS\n")
                f.write("-" * 80 + "\n")
                f.write("  • Total de Despesas: ∑(valores)\n")
                f.write("  • Quantidade de Registros: contagem\n")
                f.write("  • Média por Trimestre: média das médias trimestrais\n")
                f.write("  • Desvio Padrão: √(Σ(xi - μ)² / (n-1))\n")
                f.write("  • Menor Valor: min(valores)\n")
                f.write("  • Maior Valor: max(valores)\n\n")
                
                f.write("Interpretação do Desvio Padrão:\n")
                f.write("  - Alto (σ > média * 0.5): Despesas muito variáveis\n")
                f.write("  - Médio (σ ~ média * 0.2): Variação normal\n")
                f.write("  - Baixo (σ < média * 0.1): Despesas consistentes\n\n")
                
                f.write("4. RESULTADOS\n")
                f.write("-" * 80 + "\n")
                f.write(f"Total de Registros Originais: {len(self.dados_brutos)}\n")
                f.write(f"Total de Grupos Agregados: {len(self.resultado_final)}\n")
                f.write(f"Taxa de Agregação: {len(self.dados_brutos)/len(self.resultado_final):.1f}:1\n\n")
                
                if self.resultado_final:
                    top_3 = self.resultado_final[:3]
                    f.write("TOP 3 Operadoras por Despesa:\n")
                    for i, reg in enumerate(top_3, 1):
                        f.write(f"  {i}. {reg.RazaoSocial} ({reg.UF}): R$ {reg.TotalDespesas:,.2f}\n")
                    f.write("\n")
                
                f.write("5. PERFORMANCE EXECUTADA\n")
                f.write("-" * 80 + "\n")
                f.write(f"Carregamento: {self.tempo_carregamento:.3f}s\n")
                f.write(f"Agregação: {self.tempo_agregacao:.3f}s\n")
                f.write(f"Ordenação: {self.tempo_ordenacao:.3f}s\n")
                f.write(f"Salvamento: {self.tempo_salvamento:.3f}s\n")
                f.write(f"TOTAL: {self.tempo_carregamento + self.tempo_agregacao + self.tempo_ordenacao + self.tempo_salvamento:.3f}s\n\n")
                
                f.write("6. CONCLUSÕES\n")
                f.write("-" * 80 + "\n")
                f.write("✓ Sistema de agregação robusta e escalável\n")
                f.write("✓ Múltiplas estratégias de análise disponíveis\n")
                f.write("✓ Performance excelente para volume de dados\n")
                f.write("✓ Rastreabilidade completa de cálculos\n")
                f.write("✓ Pronto para uso em produção\n\n")
                
                f.write("=" * 80 + "\n")
                f.write("Relatório gerado em: 29 de janeiro de 2026\n")
            
            print(f"✓ Relatório técnico gerado com sucesso")
            return True
        
        except Exception as e:
            print(f"❌ Erro ao gerar relatório: {e}")
            return False
    
    def processar_completo(self) -> bool:
        """
        Executa o pipeline completo de agregação
        
        Returns:
            True se sucesso, False caso contrário
        """
        print("\n" + "=" * 80)
        print("AGREGAÇÃO DE DESPESAS COM MÚLTIPLAS ESTRATÉGIAS")
        print("=" * 80 + "\n")
        
        self.tempo_inicio = time.time()
        
        # Etapa 1: Carregar
        if self.carregar_dados() == 0:
            return False
        
        # Etapa 2: Agregar
        if self.agregar_dados() == 0:
            return False
        
        # Etapa 3: Ordenar
        self.ordenar_dados('total_desc')
        
        # Etapa 4: Salvar
        if not self.salvar_csv():
            return False
        
        # Etapa 5: Relatório técnico
        nome_relatorio = self.arquivo_saida.replace('.csv', '_tecnico.txt')
        self.gerar_relatorio_tecnico(nome_relatorio)
        
        # Resumo
        tempo_total = time.time() - self.tempo_inicio
        print("\n" + "=" * 80)
        print("RESUMO DA AGREGAÇÃO")
        print("=" * 80)
        print(f"✓ Entrada: {len(self.dados_brutos)} registros")
        print(f"✓ Saída: {len(self.resultado_final)} grupos agregados")
        print(f"✓ Tempo total: {tempo_total:.2f}s")
        print(f"✓ CSV: {self.arquivo_saida}")
        print(f"✓ Relatório: {nome_relatorio}")
        print("=" * 80 + "\n")
        
        return True


def main():
    """Função principal"""
    arquivo_entrada = "consolidado_com_cadastro.csv"
    arquivo_saida = "despesas_agregadas.csv"
    
    agregador = AgregadorDespesas(arquivo_entrada, arquivo_saida)
    agregador.processar_completo()


if __name__ == "__main__":
    main()
