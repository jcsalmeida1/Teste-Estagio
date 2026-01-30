#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Exemplos Práticos de Uso do Validador de Dados

Demonstra casos de uso reais e como integrar em seus próprios projetos
"""

import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

from validacao_dados import (
    ValidadorCNPJ,
    ValidadorValoresNumericos,
    ValidadorRazaoSocial,
    ValidadorDados,
    Registro
)


# ============================================================================
# EXEMPLO 1: Validação Individual de Componentes
# ============================================================================
print("=" * 80)
print("EXEMPLO 1: Validação Individual")
print("=" * 80)

# Cenário: Você tem dados de um formulário
dados_formulario = {
    "cnpj": "11.222.333/0001-81",
    "razao_social": "Empresa Teste Ltda",
    "valor": "1500.00"
}

print(f"\nValidando dados do formulário:")
print(f"  CNPJ: {dados_formulario['cnpj']}")
print(f"  Razão Social: {dados_formulario['razao_social']}")
print(f"  Valor: {dados_formulario['valor']}")

valido_cnpj, msg_cnpj = ValidadorCNPJ.validar(dados_formulario['cnpj'])
valido_razao, msg_razao = ValidadorRazaoSocial.validar(dados_formulario['razao_social'])
valido_valor, msg_valor = ValidadorValoresNumericos.validar(dados_formulario['valor'])

print(f"\nResultados:")
print(f"  CNPJ: {'OK - Valido' if valido_cnpj else 'ERRO - Invalido'} - {msg_cnpj}")
print(f"  Razao Social: {'OK - Valido' if valido_razao else 'ERRO - Invalido'} - {msg_razao}")
print(f"  Valor: {'OK - Valido' if valido_valor else 'ERRO - Invalido'} - {msg_valor}")

if valido_cnpj and valido_razao and valido_valor:
    print(f"\nOK - DADOS ACEITOS - Pronto para processar")
else:
    print(f"\nERRO - DADOS REJEITADOS - Corrija os erros acima")


# ============================================================================
# EXEMPLO 2: Processamento em Lote
# ============================================================================
print("\n" + "=" * 80)
print("EXEMPLO 2: Processamento em Lote")
print("=" * 80)

dados_lote = [
    ("11222333000181", "Empresa A Ltda", "1000.00"),
    ("11222333000182", "Empresa B", "-500.00"),  # Valor negativo
    ("477", "Empresa C S/A", "2000.00"),  # CNPJ inválido
    ("12345678000195", "Empresa D", "0"),  # Valor zero
]

resultados = []
for cnpj, razao, valor in dados_lote:
    erros = []
    
    v_cnpj, m_cnpj = ValidadorCNPJ.validar(cnpj)
    if not v_cnpj:
        erros.append(f"CNPJ: {m_cnpj}")
    
    v_razao, m_razao = ValidadorRazaoSocial.validar(razao)
    if not v_razao:
        erros.append(f"RazaoSocial: {m_razao}")
    
    v_valor, m_valor = ValidadorValoresNumericos.validar(valor)
    if not v_valor:
        erros.append(f"ValorDespesas: {m_valor}")
    
    status = "VÁLIDO" if not erros else "INVÁLIDO"
    resultados.append({
        "cnpj": cnpj,
        "razao_social": razao,
        "valor": valor,
        "status": status,
        "erros": erros
    })

print("\nResultados do Lote:")
print(f"{'CNPJ':<20} {'Razao Social':<20} {'Valor':<12} {'Status':<12} {'Erros':<30}")
print("-" * 100)
for r in resultados:
    print(f"{r['cnpj']:<20} {r['razao_social']:<20} {r['valor']:<12} {r['status']:<12} {str(r['erros'][:1]):<30}")


# ============================================================================
# EXEMPLO 3: Integração com Banco de Dados (Simulado)
# ============================================================================
print("\n" + "=" * 80)
print("EXEMPLO 3: Integração com Banco de Dados")
print("=" * 80)

class GerenciadorBD:
    """Simula operações com banco de dados"""
    
    def __init__(self):
        self.dados_validos = []
        self.dados_rejeitados = []
    
    def inserir_registro(self, cnpj, razao, valor):
        """Insere registro apenas se validado"""
        v_cnpj, _ = ValidadorCNPJ.validar(cnpj)
        v_razao, _ = ValidadorRazaoSocial.validar(razao)
        v_valor, _ = ValidadorValoresNumericos.validar(valor)
        
        if v_cnpj and v_razao and v_valor:
            self.dados_validos.append({
                "cnpj": cnpj,
                "razao_social": razao,
                "valor": float(valor)
            })
            return True, "Registro inserido com sucesso"
        else:
            self.dados_rejeitados.append({
                "cnpj": cnpj,
                "motivo": "Validação falhou"
            })
            return False, "Registro rejeitado - validação falhou"
    
    def relatorio(self):
        """Exibe relatório de inserções"""
        print(f"\n  OK - Registros validos: {len(self.dados_validos)}")
        print(f"  ERRO - Registros rejeitados: {len(self.dados_rejeitados)}")

bd = GerenciadorBD()

# Simular inserções
inserções = [
    ("11222333000181", "Empresa A", "1000.00"),
    ("477", "Empresa B", "2000.00"),
    ("12345678000195", "Empresa C", "-100.00"),
]

for cnpj, razao, valor in inserções:
    sucesso, msg = bd.inserir_registro(cnpj, razao, valor)
    print(f"  {'OK' if sucesso else 'ERRO'} {cnpj} - {msg}")

bd.relatorio()


# ============================================================================
# EXEMPLO 4: Processamento com Recuperação de Erros
# ============================================================================
print("\n" + "=" * 80)
print("EXEMPLO 4: Recuperação e Tratamento de Erros")
print("=" * 80)

class ValidadorRobustoComRecuperacao:
    """Validador que tenta corrigir dados antes de rejeitar"""
    
    @staticmethod
    def validar_com_correcao(cnpj, razao_social, valor):
        """Tenta corrigir dados comuns antes de validar"""
        
        erros_originais = []
        erros_corrigidos = []
        
        # Tentar corrigir CNPJ
        if cnpj:
            cnpj_limpo = cnpj.replace(".", "").replace("-", "").replace("/", "").strip()
            v_cnpj, m_cnpj = ValidadorCNPJ.validar(cnpj_limpo)
            if not v_cnpj:
                erros_originais.append(f"CNPJ: {m_cnpj}")
        
        # Tentar corrigir Razão Social (trim de espaços)
        razao_corrigida = razao_social.strip() if razao_social else ""
        v_razao, m_razao = ValidadorRazaoSocial.validar(razao_corrigida)
        if not v_razao:
            erros_originais.append(f"RazaoSocial: {m_razao}")
        else:
            erros_corrigidos.append("RazaoSocial: Corrigido (trim)")
        
        # Tentar corrigir Valor (remover espaços)
        if valor:
            valor_corrigido = valor.strip()
            # Se tem vírgula, pode ser formato europeu
            if "," in valor_corrigido and "." not in valor_corrigido:
                valor_corrigido = valor_corrigido.replace(",", ".")
                erros_corrigidos.append("Valor: Corrigido (formatação europeia)")
            
            v_valor, m_valor = ValidadorValoresNumericos.validar(valor_corrigido)
            if not v_valor:
                erros_originais.append(f"Valor: {m_valor}")
            else:
                erros_corrigidos.append("Valor: Ok")
        
        return {
            "erros_originais": erros_originais,
            "erros_corrigidos": erros_corrigidos,
            "valido": len(erros_originais) == 0
        }

# Testar com dados problemáticos
print("\nTentando corrigir dados problemáticos:")
dados_problematicos = [
    ("11.222.333/0001-81  ", "  Empresa A Ltda  ", "1.500,00"),
    ("477", "Empresa B", "-500"),
]

for cnpj, razao, valor in dados_problematicos:
    resultado = ValidadorRobustoComRecuperacao.validar_com_correcao(cnpj, razao, valor)
    print(f"\nCNPJ: {cnpj}")
    print(f"  Erros originais: {resultado['erros_originais'] if resultado['erros_originais'] else 'Nenhum'}")
    print(f"  Correções aplicadas: {resultado['erros_corrigidos']}")
    print(f"  Status final: {'✓ Válido' if resultado['valido'] else '✗ Inválido'}")


# ============================================================================
# EXEMPLO 5: Análise Estatística
# ============================================================================
print("\n" + "=" * 80)
print("EXEMPLO 5: Análise Estatística de Erros")
print("=" * 80)

class AnalisadorErros:
    """Analisa padrões de erros em validações"""
    
    def __init__(self):
        self.erros_contador = {}
    
    def analisar_lote(self, registros):
        """Analisa lote de registros e coleta estatísticas"""
        
        for registro in registros:
            # Validar cada componente
            v_cnpj, m_cnpj = ValidadorCNPJ.validar(registro.get('cnpj', ''))
            v_razao, m_razao = ValidadorRazaoSocial.validar(registro.get('razao_social', ''))
            v_valor, m_valor = ValidadorValoresNumericos.validar(registro.get('valor', ''))
            
            # Registrar erros
            if not v_cnpj:
                tipo_erro = "CNPJ_INVÁLIDO"
                self.erros_contador[tipo_erro] = self.erros_contador.get(tipo_erro, 0) + 1
            
            if not v_razao:
                tipo_erro = "RAZÃO_SOCIAL_INVÁLIDA"
                self.erros_contador[tipo_erro] = self.erros_contador.get(tipo_erro, 0) + 1
            
            if not v_valor:
                tipo_erro = "VALOR_INVÁLIDO"
                self.erros_contador[tipo_erro] = self.erros_contador.get(tipo_erro, 0) + 1
    
    def relatorio_erros(self):
        """Exibe relatório de erros"""
        print("\nEstatísticas de Erros:")
        if not self.erros_contador:
            print("  Nenhum erro encontrado!")
        else:
            for tipo_erro, quantidade in sorted(self.erros_contador.items(), 
                                               key=lambda x: x[1], reverse=True):
                print(f"  * {tipo_erro}: {quantidade} ocorrencias")

# Testar análise
analisador = AnalisadorErros()
registros_teste = [
    {"cnpj": "477", "razao_social": "Empresa A", "valor": "1000"},
    {"cnpj": "515", "razao_social": "Empresa B", "valor": "2000"},
    {"cnpj": "11222333000181", "razao_social": "A", "valor": "-500"},
]

analisador.analisar_lote(registros_teste)
analisador.relatorio_erros()


# ============================================================================
# CONCLUSÃO
# ============================================================================
print("\n" + "=" * 80)
print("EXEMPLOS PRATICOS CONCLUIDOS")
print("=" * 80)
print("""
Os exemplos demonstraram:
OK - Validacao individual de componentes
OK - Processamento em lote
OK - Integracao com banco de dados
OK - Tratamento e recuperacao de erros
OK - Analise estatistica de erros

Proximos passos:
1. Integre ValidadorDados em sua aplicacao
2. Customize as regras de validacao conforme necessario
3. Monitore os erros e melhore a qualidade dos dados
4. Use a estrategia de Quarentena para dados problematicos
""")
