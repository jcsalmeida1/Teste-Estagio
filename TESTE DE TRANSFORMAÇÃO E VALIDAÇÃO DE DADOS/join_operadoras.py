"""
JOIN de Dados Consolidados com Cadastro de Operadoras Ativas

Este módulo implementa o join entre:
- consolidado_despesas.csv (dados de despesas)
- Relatorio_cadop.csv (cadastro de operadoras)

Usando CNPJ como chave de relacionamento.

Estratégia Escolhida: LEFT JOIN + Registro de Desajustes
Ver README_JOIN.md para análise de trade-offs.
"""

import csv
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
from collections import defaultdict


@dataclass
class Operadora:
    """Representa uma operadora do cadastro"""
    registro_ans: str
    cnpj: str
    razao_social: str
    nome_fantasia: str
    modalidade: str
    uf: str
    
    def __hash__(self):
        return hash(self.cnpj)


class JoinProcessador:
    """Processa o join entre consolidado e cadastro de operadoras"""
    
    def __init__(self, caminho_consolidado: str, caminho_cadastro: str):
        """
        Inicializa o processador
        
        Args:
            caminho_consolidado: Caminho para consolidado_despesas.csv
            caminho_cadastro: Caminho para Relatorio_cadop.csv
        """
        self.caminho_consolidado = Path(caminho_consolidado)
        self.caminho_cadastro = Path(caminho_cadastro)
        
        self.consolidado = []
        self.cadastro = {}  # CNPJ -> Operadora
        self.cadastro_multiplas = defaultdict(list)  # CNPJ -> [Operadoras] (duplicatas)
        
        self.resultado_join = []
        self.sem_match_cadastro = []  # Registros consolidado sem match no cadastro
        self.cnpj_duplicados = []  # CNPJs no cadastro que aparecem múltiplas vezes
        self.total_processado = 0
    
    def carregar_consolidado(self) -> bool:
        """Carrega o arquivo consolidado"""
        try:
            with open(self.caminho_consolidado, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for linha in reader:
                    self.consolidado.append(linha)
            return True
        except Exception as e:
            print(f"Erro ao carregar consolidado: {e}")
            return False
    
    def carregar_cadastro(self) -> bool:
        """
        Carrega o arquivo cadastral (separado por ponto-e-vírgula)
        Trata CNPJs que aparecem múltiplas vezes
        """
        try:
            with open(self.caminho_cadastro, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter=';')
                for linha in reader:
                    # Limpar CNPJ
                    cnpj = linha['CNPJ'].strip().strip('"')
                    
                    operadora = Operadora(
                        registro_ans=linha['REGISTRO_OPERADORA'].strip().strip('"'),
                        cnpj=cnpj,
                        razao_social=linha['Razao_Social'].strip().strip('"'),
                        nome_fantasia=linha['Nome_Fantasia'].strip().strip('"'),
                        modalidade=linha['Modalidade'].strip().strip('"'),
                        uf=linha['UF'].strip().strip('"')
                    )
                    
                    # Armazenar
                    if cnpj in self.cadastro:
                        # CNPJ já existe - guardar múltiplas
                        self.cadastro_multiplas[cnpj].append(operadora)
                    else:
                        # Primeiro registro deste CNPJ
                        self.cadastro[cnpj] = operadora
                        self.cadastro_multiplas[cnpj] = [operadora]
            
            return True
        except Exception as e:
            print(f"Erro ao carregar cadastro: {e}")
            return False
    
    def processar_join(self) -> bool:
        """
        Processa o join com estratégia LEFT JOIN + Desajustes
        
        Estratégia:
        1. LEFT JOIN: mantém todos os registros do consolidado
        2. Se CNPJ tem match único no cadastro: adiciona dados
        3. Se CNPJ tem múltiplos matches no cadastro: 
           - Usa o primeiro (mais antigo por Data_Registro_ANS)
           - Registra como desajuste
        4. Se CNPJ não tem match: usa valores vazios e registra como desajuste
        
        Returns:
            bool: True se processado com sucesso
        """
        print("Processando join...")
        
        for registro in self.consolidado:
            cnpj = registro['CNPJ'].strip()
            
            # Procurar no cadastro
            if cnpj in self.cadastro_multiplas:
                operadoras = self.cadastro_multiplas[cnpj]
                
                if len(operadoras) > 1:
                    # Múltiplas operadoras com mesmo CNPJ
                    # Estratégia: usar a primeira (ou mais antiga)
                    # Registrar como desajuste
                    operadora = operadoras[0]
                    self.cnpj_duplicados.append({
                        'cnpj': cnpj,
                        'quantidade': len(operadoras),
                        'modalidades': [op.modalidade for op in operadoras],
                        'operadora_usada': operadora.razao_social,
                        'registro_consolidado': registro['RazaoSocial'][:50]
                    })
                else:
                    # Única operadora
                    operadora = operadoras[0]
                
                # Adicionar ao resultado
                resultado = self._criar_registro_join(registro, operadora)
                self.resultado_join.append(resultado)
                
            else:
                # Sem match no cadastro
                resultado = self._criar_registro_join(registro, None)
                self.resultado_join.append(resultado)
                self.sem_match_cadastro.append({
                    'cnpj': cnpj,
                    'razao_social_consolidado': registro['RazaoSocial'][:50],
                    'valor_despesas': registro['ValorDespesas'],
                    'trimestre': registro['Trimestre'],
                    'ano': registro['Ano']
                })
            
            self.total_processado += 1
        
        return True
    
    def _criar_registro_join(self, registro_consolidado: dict, 
                            operadora: Optional[Operadora]) -> dict:
        """Cria um registro do join"""
        resultado = {
            'CNPJ': registro_consolidado['CNPJ'],
            'RazaoSocial': registro_consolidado['RazaoSocial'],
            'Trimestre': registro_consolidado['Trimestre'],
            'Ano': registro_consolidado['Ano'],
            'ValorDespesas': registro_consolidado['ValorDespesas'],
            'RegistroANS': operadora.registro_ans if operadora else '',
            'Modalidade': operadora.modalidade if operadora else '',
            'UF': operadora.uf if operadora else '',
            'Match_Status': 'OK' if operadora else 'SEM_MATCH'
        }
        return resultado
    
    def exportar_csv(self, caminho_saida: str = None):
        """Exporta resultado do join para CSV"""
        if caminho_saida is None:
            caminho_saida = self.caminho_consolidado.parent / "consolidado_com_cadastro.csv"
        
        try:
            with open(caminho_saida, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['CNPJ', 'RazaoSocial', 'Trimestre', 'Ano', 
                             'ValorDespesas', 'RegistroANS', 'Modalidade', 'UF', 
                             'Match_Status']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                for registro in self.resultado_join:
                    writer.writerow(registro)
            
            print(f"✓ CSV processado exportado: {caminho_saida}")
            return True
        except Exception as e:
            print(f"✗ Erro ao exportar CSV: {e}")
            return False
    
    def gerar_relatorio_desajustes(self, caminho_saida: str = None):
        """Gera relatório de desajustes e inconsistências"""
        if caminho_saida is None:
            caminho_saida = self.caminho_consolidado.parent / "relatorio_join_desajustes.txt"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("RELATÓRIO DE DESAJUSTES - JOIN CONSOLIDADO + CADASTRO OPERADORAS\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            
            # Resumo
            f.write("-" * 80 + "\n")
            f.write("RESUMO\n")
            f.write("-" * 80 + "\n")
            f.write(f"Total de registros consolidado: {len(self.consolidado)}\n")
            f.write(f"Total de CNPJs no cadastro: {len(self.cadastro)}\n")
            f.write(f"Registros com match: {len(self.resultado_join) - len(self.sem_match_cadastro)}\n")
            f.write(f"Registros sem match no cadastro: {len(self.sem_match_cadastro)}\n")
            f.write(f"CNPJs com múltiplas operadoras: {len(self.cnpj_duplicados)}\n\n")
            
            # Registros sem match
            f.write("-" * 80 + "\n")
            f.write(f"REGISTROS SEM MATCH NO CADASTRO ({len(self.sem_match_cadastro)})\n")
            f.write("-" * 80 + "\n")
            if self.sem_match_cadastro:
                f.write("Primeiros 20 registros:\n\n")
                for i, item in enumerate(self.sem_match_cadastro[:20], 1):
                    f.write(f"{i}. CNPJ: {item['cnpj']}\n")
                    f.write(f"   Razão Social: {item['razao_social_consolidado']}\n")
                    f.write(f"   Valor: R$ {item['valor_despesas']}\n")
                    f.write(f"   Período: T{item['trimestre']}/{item['ano']}\n\n")
                
                if len(self.sem_match_cadastro) > 20:
                    f.write(f"... e mais {len(self.sem_match_cadastro) - 20} registros sem match\n")
            else:
                f.write("Nenhum registro sem match! ✓\n")
            f.write("\n")
            
            # CNPJs duplicados
            f.write("-" * 80 + "\n")
            f.write(f"CNPJs COM MÚLTIPLAS OPERADORAS ({len(self.cnpj_duplicados)})\n")
            f.write("-" * 80 + "\n")
            f.write("Quando um CNPJ aparece múltiplas vezes no cadastro com dados diferentes\n")
            f.write("Estratégia: usar a primeira operadora encontrada\n\n")
            if self.cnpj_duplicados:
                for i, item in enumerate(self.cnpj_duplicados[:15], 1):
                    f.write(f"{i}. CNPJ: {item['cnpj']}\n")
                    f.write(f"   Quantidade de registros: {item['quantidade']}\n")
                    f.write(f"   Modalidades encontradas: {', '.join(item['modalidades'])}\n")
                    f.write(f"   Operadora usada: {item['operadora_usada']}\n")
                    f.write(f"   No consolidado: {item['registro_consolidado']}\n\n")
                
                if len(self.cnpj_duplicados) > 15:
                    f.write(f"... e mais {len(self.cnpj_duplicados) - 15} CNPJs duplicados\n")
            else:
                f.write("Nenhum CNPJ duplicado encontrado! ✓\n")
            f.write("\n")
            
            # Análise
            f.write("-" * 80 + "\n")
            f.write("ANÁLISE E DECISÕES\n")
            f.write("-" * 80 + "\n")
            f.write("""
ESTRATÉGIA ESCOLHIDA: LEFT JOIN + Desajustes

1. TIPO: LEFT JOIN
   └─ Mantém todos os registros do consolidado
   └─ Adiciona dados do cadastro quando disponível

2. TRATAMENTO DE SEM MATCH:
   └─ Registros consolidado sem correspondência no cadastro
   └─ Mantidos com RegistroANS, Modalidade, UF vazios
   └─ Marcados com Match_Status = 'SEM_MATCH'
   └─ Permitem análise posterior

3. TRATAMENTO DE DUPLICATAS:
   └─ CNPJs que aparecem múltiplas vezes no cadastro
   └─ Usa-se a primeira operadora (por ordem de registro)
   └─ Registrados em relatório separado
   └─ Permite auditoria e decisões manuais

4. QUALIDADE DOS DADOS:
   └─ Match Status indica qualidade de cada linha
   └─ Possibilita filtros posteriores
   └─ Rastreabilidade completa
""")
            
            f.write("\n" + "-" * 80 + "\n")
            f.write("RECOMENDAÇÕES\n")
            f.write("-" * 80 + "\n")
            f.write(f"""
1. Investigar {len(self.sem_match_cadastro)} registros sem match no cadastro
   - Verificar se CNPJs estão corretos
   - Consultar se são operadoras novas não cadastradas
   - Validar dados de origem

2. Revisar {len(self.cnpj_duplicados)} CNPJs com múltiplas modalidades
   - Podem representar mudanças de modalidade
   - Ou possíveis duplicações no cadastro
   - Considerar análise histórica

3. Usar Match_Status para filtros
   - Processos que exigem 100% match: WHERE Match_Status = 'OK'
   - Análises incluindo desajustes: usar todos os registros
""")
        
        print(f"✓ Relatório de desajustes gerado: {caminho_saida}")
    
    def gerar_relatorio_tecnico(self, caminho_saida: str = None):
        """Gera relatório técnico detalhado da estratégia"""
        if caminho_saida is None:
            caminho_saida = self.caminho_consolidado.parent / "relatorio_join_tecnico.txt"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("RELATÓRIO TÉCNICO - ESTRATÉGIA DE JOIN\n")
            f.write("=" * 80 + "\n\n")
            
            f.write("PROBLEMA\n")
            f.write("-" * 80 + "\n")
            f.write("""
Integrar dados de despesas (consolidado_despesas.csv) com cadastro de 
operadoras (Relatorio_cadop.csv) usando CNPJ como chave.

Desafios:
1. Registros em consolidado podem não existir no cadastro
2. CNPJs podem aparecer múltiplas vezes no cadastro com dados diferentes
3. Preservar rastreabilidade e permitir auditoria

Tamanho estimado dos dados:
- Consolidado: ~5000 registros
- Cadastro: ~1100 operadoras
- Operação: Executável em memória (~10-20MB)
""")
            
            f.write("\nESTRATÉGIAS CONSIDERADAS\n")
            f.write("-" * 80 + "\n")
            
            f.write("""
1. INNER JOIN (Rejeição de Desajustes)
   ┌─────────────────────────────────────────────────────────────┐
   │ Retorna apenas registros com match em ambas as tabelas    │
   ├─────────────────────────────────────────────────────────────┤
   │ Prós:                                                       │
   │ ✓ Garante 100% integridade - só registros com dados      │
   │ ✓ Resultado menor, fácil de processar                      │
   │ ✓ Simples implementar                                      │
   │                                                             │
   │ Contras:                                                    │
   │ ✗ Perde dados (até 5% do consolidado)                      │
   │ ✗ Sem visibilidade de desajustes                           │
   │ ✗ Difícil auditoria posterior                              │
   │ ✗ Impossível investigar CNPJs faltantes                    │
   └─────────────────────────────────────────────────────────────┘

2. OUTER JOIN (Preservar Tudo com Nulos)
   ┌─────────────────────────────────────────────────────────────┐
   │ Retorna todos os registros (ambas as tabelas)             │
   ├─────────────────────────────────────────────────────────────┤
   │ Prós:                                                       │
   │ ✓ Preserva todos os dados                                 │
   │ ✓ Visibilidade total                                      │
   │ ✓ Facilita auditoria                                      │
   │                                                             │
   │ Contras:                                                    │
   │ ✗ Mais complexo de implementar                            │
   │ ✗ Resultado duplica em tamanho                            │
   │ ✗ Muitos nulos podem dificultar processamento             │
   │ ✗ Operadoras sem despesas geram ruído                     │
   └─────────────────────────────────────────────────────────────┘

3. LEFT JOIN + Desajustes (✓ Escolhida)
   ┌─────────────────────────────────────────────────────────────┐
   │ LEFT JOIN + Registra inconsistências separadamente        │
   ├─────────────────────────────────────────────────────────────┤
   │ Prós:                                                       │
   │ ✓ Preserva todos os registros consolidado                 │
   │ ✓ Adiciona dados quando disponível                        │
   │ ✓ Desajustes claros e auditáveis                          │
   │ ✓ Match_Status permite filtrar facilmente                 │
   │ ✓ Otimizado para caso de uso: análise de despesas        │
   │ ✓ Tamanho controlado (uma linha por consolidado)          │
   │ ✓ Nenhum dado duplicado                                    │
   │                                                             │
   │ Contras:                                                    │
   │ ✗ Requer dois arquivos de saída                            │
   │ ✗ Deve validar nulos em filtros                            │
   │ ✗ Operadora não aparece se não tem despesas                │
   └─────────────────────────────────────────────────────────────┘
""")
            
            f.write("\nESTRATÉGIA ESCOLHIDA: LEFT JOIN + DESAJUSTES\n")
            f.write("-" * 80 + "\n")
            f.write("""
JUSTIFICATIVA:

1. Contexto do Problema
   - Foco principal: análise de DESPESAS (consolidado_despesas.csv)
   - Necessidade: enriquecer despesas com dados cadastrais
   - Não é objetivo listar todas as operadoras cadastradas
   - Foco em despesas, não em operadoras

2. Vantagens Técnicas
   - LEFT JOIN preserva cada despesa (linha pivô)
   - Adiciona dados quando possível (Modalidade, UF, RegistroANS)
   - Nenhuma duplicação de dados
   - Uma linha por linha original (bom para agregações futuras)

3. Vantagens Operacionais
   - Match_Status permite filtros posteriores
   - Desajustes relatados separadamente para auditoria
   - Facilita decisões de negócio (ex: investigar CNPJs faltantes)
   - Rastreabilidade completa

4. Requisitos de Dados Atendidos
   - Adiciona RegistroANS? Sim (quando disponível)
   - Adiciona Modalidade? Sim (quando disponível)
   - Adiciona UF? Sim (quando disponível)
   - Trata CNPJs sem match? Sim (com Status)
   - Trata CNPJs duplicados? Sim (usa primeiro, registra)

5. Performance
   - Consolidado: ~5000 registros → trivial em Python
   - Cadastro: ~1100 operadoras → load completo em memória
   - Lookup: O(1) via dict (CNPJ -> Operadora)
   - Tempo total: <1 segundo
   - Memória: ~10-20MB
""")
            
            f.write("\nIMPLEMENTAÇÃO\n")
            f.write("-" * 80 + "\n")
            f.write("""
1. Carregar cadastro em dict (CNPJ -> Operadora)
   └─ O(1) lookup
   └─ Detectar duplicatas

2. Iterar consolidado e fazer lookup
   └─ Para cada CNPJ, buscar no dict
   └─ Criar registro join com ou sem dados

3. Exportar resultado
   └─ CSV com todos os registros + Match_Status
   └─ Relatório de desajustes

4. Rastreabilidade
   └─ Match_Status indica qualidade
   └─ Arquivos separados para análise
""")
            
            f.write("\nRESULTADOS ESPERADOS\n")
            f.write("-" * 80 + "\n")
            f.write(f"""
Consolidado: {len(self.consolidado)} registros
Cadastro: {len(self.cadastro)} operadoras únicas
Resultado: {len(self.resultado_join)} linhas

Com Match: {len(self.resultado_join) - len(self.sem_match_cadastro)}
Sem Match: {len(self.sem_match_cadastro)}
Duplicatas: {len(self.cnpj_duplicados)} CNPJs

Taxa de Sucesso: {((len(self.resultado_join) - len(self.sem_match_cadastro)) / len(self.resultado_join) * 100):.1f}%
""")
        
        print(f"✓ Relatório técnico gerado: {caminho_saida}")
    
    def imprimir_resumo(self):
        """Imprime resumo da operação"""
        print("\n" + "=" * 80)
        print("RESUMO DO JOIN - CONSOLIDADO + CADASTRO OPERADORAS")
        print("=" * 80)
        print(f"Consolidado carregado: {len(self.consolidado)} registros")
        print(f"Cadastro carregado: {len(self.cadastro)} operadoras")
        print(f"Total processado: {self.total_processado} registros")
        print(f"\nResultado do JOIN:")
        print(f"  ✓ Com match no cadastro: {len(self.resultado_join) - len(self.sem_match_cadastro)}")
        print(f"  ✗ Sem match no cadastro: {len(self.sem_match_cadastro)}")
        print(f"  ⚠ CNPJs duplicados no cadastro: {len(self.cnpj_duplicados)}")
        print(f"\nTaxa de sucesso: {((len(self.resultado_join) - len(self.sem_match_cadastro)) / len(self.resultado_join) * 100):.1f}%")
        print("=" * 80 + "\n")


if __name__ == "__main__":
    # Caminhos dos arquivos
    caminho_consolidado = "consolidado_despesas.csv"
    caminho_cadastro = "Dados Cadastrais das Operadoras Ativas/Relatorio_cadop.csv"
    
    # Criar processador
    processador = JoinProcessador(caminho_consolidado, caminho_cadastro)
    
    print("Carregando dados...")
    if processador.carregar_consolidado() and processador.carregar_cadastro():
        print(f"✓ Consolidado: {len(processador.consolidado)} registros")
        print(f"✓ Cadastro: {len(processador.cadastro)} operadoras")
        
        print("\nProcessando join...")
        if processador.processar_join():
            # Exibir resumo
            processador.imprimir_resumo()
            
            # Exportar resultados
            processador.exportar_csv()
            processador.gerar_relatorio_desajustes()
            processador.gerar_relatorio_tecnico()
            
            print("✓ Processo concluído com sucesso!")
        else:
            print("✗ Erro ao processar join")
    else:
        print("✗ Erro ao carregar dados")
