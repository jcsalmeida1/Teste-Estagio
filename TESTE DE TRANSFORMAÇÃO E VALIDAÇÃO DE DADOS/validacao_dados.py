"""
Módulo de Validação de Dados para Arquivo CSV de Despesas

Este módulo implementa validações para:
- CNPJs (formato e dígitos verificadores)
- Valores numéricos positivos
- Razão Social não vazia

Estratégia escolhida para CNPJs inválidos: QUARENTENA (Isolamento)
Ver README.md para detalhes dos trade-offs.
"""

import csv
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple, Optional
from datetime import datetime


@dataclass
class Registro:
    """Representa um registro do CSV com seus dados e status de validação"""
    cnpj: str
    razao_social: str
    trimestre: str
    ano: str
    valor_despesas: str
    linha_original: int
    erros: List[str] = None
    
    def __post_init__(self):
        if self.erros is None:
            self.erros = []


class ValidadorCNPJ:
    """Validador de CNPJ com verificação de dígitos verificadores"""
    
    @staticmethod
    def validar_formato(cnpj: str) -> Tuple[bool, Optional[str]]:
        """
        Valida o formato do CNPJ
        Aceita: apenas números, ou formato XX.XXX.XXX/XXXX-XX
        
        Args:
            cnpj: String contendo o CNPJ
            
        Returns:
            Tupla (válido, cnpj_limpo ou mensagem_erro)
        """
        if not cnpj or not isinstance(cnpj, str):
            return False, "CNPJ vazio ou inválido"
        
        # Remove espaços
        cnpj = cnpj.strip()
        
        # Tenta remover formatação padrão
        cnpj_limpo = re.sub(r'\D', '', cnpj)
        
        # Verifica se tem exatamente 14 dígitos
        if len(cnpj_limpo) != 14:
            return False, f"CNPJ deve ter 14 dígitos (tem {len(cnpj_limpo)})"
        
        # Verifica se é uma sequência de dígitos iguais (inválido por padrão)
        if len(set(cnpj_limpo)) == 1:
            return False, "CNPJ com todos os dígitos iguais é inválido"
        
        return True, cnpj_limpo
    
    @staticmethod
    def calcular_digitos_verificadores(cnpj_base: str) -> Tuple[str, str]:
        """
        Calcula os dígitos verificadores do CNPJ
        
        Args:
            cnpj_base: String com 12 dígitos (sem os verificadores)
            
        Returns:
            Tupla (primeiro_digito, segundo_digito)
        """
        # Primeiro dígito verificador
        sequencia = "5432987654321"
        soma = sum(int(cnpj_base[i]) * int(sequencia[i]) for i in range(12))
        resto = soma % 11
        primeiro_digito = 0 if resto < 2 else 11 - resto
        
        # Segundo dígito verificador
        cnpj_com_primeiro = cnpj_base + str(primeiro_digito)
        sequencia = "6543298765432"
        soma = sum(int(cnpj_com_primeiro[i]) * int(sequencia[i]) for i in range(13))
        resto = soma % 11
        segundo_digito = 0 if resto < 2 else 11 - resto
        
        return str(primeiro_digito), str(segundo_digito)
    
    @staticmethod
    def validar_digitos_verificadores(cnpj_limpo: str) -> Tuple[bool, Optional[str]]:
        """
        Valida os dígitos verificadores do CNPJ
        
        Args:
            cnpj_limpo: String com 14 dígitos
            
        Returns:
            Tupla (válido, mensagem_erro)
        """
        cnpj_base = cnpj_limpo[:12]
        primeiro_calc, segundo_calc = ValidadorCNPJ.calcular_digitos_verificadores(cnpj_base)
        
        primeiro_real = cnpj_limpo[12]
        segundo_real = cnpj_limpo[13]
        
        if primeiro_real != primeiro_calc or segundo_real != segundo_calc:
            return False, f"Dígitos verificadores inválidos. Esperado: {primeiro_calc}{segundo_calc}, Obtido: {primeiro_real}{segundo_real}"
        
        return True, None
    
    @staticmethod
    def validar(cnpj: str) -> Tuple[bool, Optional[str]]:
        """
        Valida CNPJ completamente (formato + dígitos verificadores)
        
        Args:
            cnpj: String contendo o CNPJ
            
        Returns:
            Tupla (válido, mensagem_erro)
        """
        valido_formato, resultado = ValidadorCNPJ.validar_formato(cnpj)
        if not valido_formato:
            return False, resultado
        
        cnpj_limpo = resultado
        return ValidadorCNPJ.validar_digitos_verificadores(cnpj_limpo)


class ValidadorValoresNumericos:
    """Validador de valores numéricos positivos"""
    
    @staticmethod
    def validar(valor: str) -> Tuple[bool, Optional[str]]:
        """
        Valida se o valor é numérico e positivo
        
        Args:
            valor: String contendo o valor
            
        Returns:
            Tupla (válido, mensagem_erro)
        """
        if not valor or not isinstance(valor, str):
            return False, "Valor vazio ou inválido"
        
        valor = valor.strip()
        
        try:
            valor_float = float(valor)
        except ValueError:
            return False, f"Valor não é numérico: '{valor}'"
        
        if valor_float <= 0:
            return False, f"Valor não é positivo: {valor_float}"
        
        return True, None


class ValidadorRazaoSocial:
    """Validador de Razão Social"""
    
    @staticmethod
    def validar(razao_social: str) -> Tuple[bool, Optional[str]]:
        """
        Valida se a Razão Social é válida (não vazia e com caracteres significativos)
        
        Args:
            razao_social: String contendo a razão social
            
        Returns:
            Tupla (válido, mensagem_erro)
        """
        if not razao_social or not isinstance(razao_social, str):
            return False, "Razão Social vazia"
        
        razao_social_limpa = razao_social.strip()
        
        if len(razao_social_limpa) == 0:
            return False, "Razão Social contém apenas espaços em branco"
        
        if len(razao_social_limpa) < 3:
            return False, f"Razão Social muito curta (mínimo 3 caracteres): '{razao_social_limpa}'"
        
        return True, None


class ValidadorDados:
    """Orquestrador de validações"""
    
    def __init__(self, caminho_csv: str):
        """
        Inicializa o validador
        
        Args:
            caminho_csv: Caminho para o arquivo CSV
        """
        self.caminho_csv = Path(caminho_csv)
        self.registros = []
        self.registros_validos = []
        self.registros_invalidos = []
        self.registros_quarentena = []
    
    def carregar_csv(self) -> bool:
        """Carrega o arquivo CSV"""
        try:
            with open(self.caminho_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for idx, linha in enumerate(reader, start=2):  # start=2 pois linha 1 é header
                    registro = Registro(
                        cnpj=linha['CNPJ'],
                        razao_social=linha['RazaoSocial'],
                        trimestre=linha['Trimestre'],
                        ano=linha['Ano'],
                        valor_despesas=linha['ValorDespesas'],
                        linha_original=idx
                    )
                    self.registros.append(registro)
            return True
        except Exception as e:
            print(f"Erro ao carregar CSV: {e}")
            return False
    
    def validar_registros(self):
        """Valida todos os registros"""
        for registro in self.registros:
            self._validar_registro(registro)
            
            # Estratégia: QUARENTENA para CNPJs inválidos
            # CNPJs inválidos são separados, mas mantêm os dados para análise
            if "CNPJ" in [e.split(":")[0] for e in registro.erros]:
                self.registros_quarentena.append(registro)
            elif len(registro.erros) == 0:
                self.registros_validos.append(registro)
            else:
                self.registros_invalidos.append(registro)
    
    def _validar_registro(self, registro: Registro):
        """Valida um registro individual"""
        # Validar CNPJ
        valido_cnpj, erro_cnpj = ValidadorCNPJ.validar(registro.cnpj)
        if not valido_cnpj:
            registro.erros.append(f"CNPJ: {erro_cnpj}")
        
        # Validar Razão Social
        valido_razao, erro_razao = ValidadorRazaoSocial.validar(registro.razao_social)
        if not valido_razao:
            registro.erros.append(f"RazaoSocial: {erro_razao}")
        
        # Validar Valor Despesas
        valido_valor, erro_valor = ValidadorValoresNumericos.validar(registro.valor_despesas)
        if not valido_valor:
            registro.erros.append(f"ValorDespesas: {erro_valor}")
    
    def gerar_relatorio_completo(self, caminho_saida: str = None):
        """
        Gera relatório completo de validação
        
        Args:
            caminho_saida: Caminho para salvar o relatório (default: relatorio_validacao.txt)
        """
        if caminho_saida is None:
            caminho_saida = self.caminho_csv.parent / "relatorio_validacao.txt"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("RELATÓRIO DE VALIDAÇÃO DE DADOS\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write(f"Arquivo: {self.caminho_csv.name}\n")
            f.write(f"Total de registros: {len(self.registros)}\n\n")
            
            # Resumo
            f.write("-" * 80 + "\n")
            f.write("RESUMO\n")
            f.write("-" * 80 + "\n")
            f.write(f"✓ Registros VÁLIDOS: {len(self.registros_validos)}\n")
            f.write(f"✗ Registros INVÁLIDOS: {len(self.registros_invalidos)}\n")
            f.write(f"⚠ Registros em QUARENTENA (CNPJ inválido): {len(self.registros_quarentena)}\n")
            f.write(f"Taxa de sucesso: {(len(self.registros_validos) / len(self.registros) * 100):.2f}%\n\n")
            
            # Registros Válidos
            f.write("-" * 80 + "\n")
            f.write(f"REGISTROS VÁLIDOS ({len(self.registros_validos)})\n")
            f.write("-" * 80 + "\n")
            if self.registros_validos:
                f.write("Primeiros 5 registros válidos:\n")
                for i, reg in enumerate(self.registros_validos[:5], 1):
                    f.write(f"  {i}. Linha {reg.linha_original}: CNPJ={reg.cnpj} | {reg.razao_social[:50]}... | R$ {reg.valor_despesas}\n")
                if len(self.registros_validos) > 5:
                    f.write(f"  ... e mais {len(self.registros_validos) - 5} registros\n")
            else:
                f.write("  Nenhum registro válido encontrado.\n")
            f.write("\n")
            
            # Registros Inválidos
            f.write("-" * 80 + "\n")
            f.write(f"REGISTROS INVÁLIDOS ({len(self.registros_invalidos)})\n")
            f.write("-" * 80 + "\n")
            if self.registros_invalidos:
                for reg in self.registros_invalidos[:10]:
                    f.write(f"Linha {reg.linha_original}:\n")
                    for erro in reg.erros:
                        f.write(f"  • {erro}\n")
                    f.write("\n")
                if len(self.registros_invalidos) > 10:
                    f.write(f"... e mais {len(self.registros_invalidos) - 10} registros inválidos\n")
            else:
                f.write("  Nenhum registro inválido encontrado.\n")
            f.write("\n")
            
            # Registros em Quarentena
            f.write("-" * 80 + "\n")
            f.write(f"REGISTROS EM QUARENTENA - CNPJ INVÁLIDO ({len(self.registros_quarentena)})\n")
            f.write("-" * 80 + "\n")
            f.write("Esses registros têm CNPJ inválido mas outros dados podem ser válidos.\n")
            f.write("Estratégia: ISOLAMENTO (Quarentena) - Veja README.md para detalhes.\n\n")
            if self.registros_quarentena:
                for reg in self.registros_quarentena[:10]:
                    f.write(f"Linha {reg.linha_original}:\n")
                    f.write(f"  CNPJ: {reg.cnpj}\n")
                    for erro in reg.erros:
                        if "CNPJ" in erro:
                            f.write(f"  • {erro}\n")
                    f.write(f"  Razão Social: {reg.razao_social[:50]}...\n")
                    f.write(f"  Valor: R$ {reg.valor_despesas}\n\n")
                if len(self.registros_quarentena) > 10:
                    f.write(f"... e mais {len(self.registros_quarentena) - 10} registros em quarentena\n")
            else:
                f.write("  Nenhum registro em quarentena.\n")
        
        print(f"✓ Relatório gerado: {caminho_saida}")
    
    def gerar_csv_processado(self, caminho_saida: str = None):
        """
        Gera CSV separado com status de validação
        
        Args:
            caminho_saida: Caminho para salvar o CSV (default: consolidado_despesas_validado.csv)
        """
        if caminho_saida is None:
            caminho_saida = self.caminho_csv.parent / "consolidado_despesas_validado.csv"
        
        with open(caminho_saida, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['CNPJ', 'RazaoSocial', 'Trimestre', 'Ano', 'ValorDespesas', 'Status', 'Erros'])
            
            for registro in self.registros:
                if len(registro.erros) == 0:
                    status = 'VÁLIDO'
                elif "CNPJ" in [e.split(":")[0] for e in registro.erros]:
                    status = 'QUARENTENA'
                else:
                    status = 'INVÁLIDO'
                
                erros = ' | '.join(registro.erros)
                writer.writerow([
                    registro.cnpj,
                    registro.razao_social,
                    registro.trimestre,
                    registro.ano,
                    registro.valor_despesas,
                    status,
                    erros
                ])
        
        print(f"✓ CSV processado gerado: {caminho_saida}")
    
    def imprimir_resumo(self):
        """Imprime resumo da validação no console"""
        print("\n" + "=" * 80)
        print("RESUMO DE VALIDAÇÃO")
        print("=" * 80)
        print(f"Total de registros: {len(self.registros)}")
        print(f"✓ Válidos: {len(self.registros_validos)} ({len(self.registros_validos)/len(self.registros)*100:.2f}%)")
        print(f"✗ Inválidos: {len(self.registros_invalidos)} ({len(self.registros_invalidos)/len(self.registros)*100:.2f}%)")
        print(f"⚠ Quarentena (CNPJ inválido): {len(self.registros_quarentena)} ({len(self.registros_quarentena)/len(self.registros)*100:.2f}%)")
        print("=" * 80 + "\n")


if __name__ == "__main__":
    # Caminho do arquivo CSV
    caminho_csv = Path(__file__).parent / "consolidado_despesas.csv"
    
    # Criar validador e processar
    validador = ValidadorDados(str(caminho_csv))
    
    print("Carregando dados...")
    if validador.carregar_csv():
        print(f"✓ {len(validador.registros)} registros carregados")
        
        print("Validando registros...")
        validador.validar_registros()
        
        # Exibir resumo
        validador.imprimir_resumo()
        
        # Gerar relatórios
        validador.gerar_relatorio_completo()
        validador.gerar_csv_processado()
        
        print("✓ Processo concluído com sucesso!")
    else:
        print("✗ Erro ao carregar o arquivo CSV")
