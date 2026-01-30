"""
Arquivo de testes para o validador de dados
Demonstra validações com CNPJs conhecidos e inválidos
"""

from validacao_dados import ValidadorCNPJ, ValidadorValoresNumericos, ValidadorRazaoSocial


def teste_validador_cnpj():
    """Testa validação de CNPJs"""
    print("=" * 80)
    print("TESTE: Validador de CNPJ")
    print("=" * 80)
    
    casos_teste = [
        # (CNPJ, esperado_valido, descricao)
        ("11.222.333/0001-81", True, "CNPJ formatado válido"),
        ("11222333000181", True, "CNPJ sem formatação válido"),
        ("477", False, "CNPJ com 3 dígitos (inválido)"),
        ("00000000000000", False, "CNPJ com todos zeros"),
        ("11111111111111", False, "CNPJ com todos dígitos iguais"),
        ("11.222.333/0001-82", False, "CNPJ com dígito verificador errado"),
        ("", False, "CNPJ vazio"),
        ("12.345.678/0001-99", False, "CNPJ fictício (verificadores errados)"),
        ("34.653.344/0001-05", True, "CNPJ válido exemplo 1"),
        ("11.040.714/0001-46", True, "CNPJ válido exemplo 2"),
    ]
    
    for cnpj, esperado, descricao in casos_teste:
        valido, mensagem = ValidadorCNPJ.validar(cnpj)
        status = "✓ PASS" if valido == esperado else "✗ FAIL"
        print(f"{status} | {descricao}")
        print(f"       CNPJ: '{cnpj}'")
        print(f"       Resultado: {'Válido' if valido else 'Inválido'} - {mensagem}")
        print()


def teste_validador_valores():
    """Testa validação de valores numéricos"""
    print("=" * 80)
    print("TESTE: Validador de Valores Numéricos")
    print("=" * 80)
    
    casos_teste = [
        # (valor, esperado_valido, descricao)
        ("1000.50", True, "Valor positivo com decimais"),
        ("1000", True, "Valor positivo inteiro"),
        ("0.01", True, "Valor positivo muito pequeno"),
        ("0", False, "Valor zero (não é positivo)"),
        ("-100", False, "Valor negativo"),
        ("abc", False, "Valor não numérico"),
        ("", False, "Valor vazio"),
        ("1000.50.50", False, "Valor com múltiplos pontos"),
        ("1,000.50", False, "Valor com separador de milhares"),
    ]
    
    for valor, esperado, descricao in casos_teste:
        valido, mensagem = ValidadorValoresNumericos.validar(valor)
        status = "✓ PASS" if valido == esperado else "✗ FAIL"
        print(f"{status} | {descricao}")
        print(f"       Valor: '{valor}'")
        print(f"       Resultado: {'Válido' if valido else 'Inválido'} - {mensagem}")
        print()


def teste_validador_razao_social():
    """Testa validação de Razão Social"""
    print("=" * 80)
    print("TESTE: Validador de Razão Social")
    print("=" * 80)
    
    casos_teste = [
        # (razao_social, esperado_valido, descricao)
        ("Empresa XYZ Ltda", True, "Razão social válida"),
        ("ABC", True, "Razão social mínima (3 caracteres)"),
        ("AB", False, "Razão social muito curta (2 caracteres)"),
        ("", False, "Razão social vazia"),
        ("   ", False, "Razão social apenas espaços"),
        ("Empresa & Associados S/A", True, "Razão social com caracteres especiais"),
        ("EMPRESA COM NÚMEROS 123", True, "Razão social com números"),
    ]
    
    for razao, esperado, descricao in casos_teste:
        valido, mensagem = ValidadorRazaoSocial.validar(razao)
        status = "✓ PASS" if valido == esperado else "✗ FAIL"
        print(f"{status} | {descricao}")
        print(f"       Razão Social: '{razao}'")
        print(f"       Resultado: {'Válido' if valido else 'Inválido'} - {mensagem}")
        print()


def exemplo_calculo_cnpj():
    """Demonstra cálculo de CNPJ válido"""
    print("=" * 80)
    print("EXEMPLO: Cálculo de Dígitos Verificadores de CNPJ")
    print("=" * 80)
    print()
    
    cnpj_base = "112223330001"  # 12 primeiros dígitos
    print(f"CNPJ Base (12 dígitos): {cnpj_base}")
    print()
    
    # Cálculo do 1º dígito
    print("Cálculo do 1º Dígito Verificador:")
    sequencia1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    print("Primeiros 12 dígitos:", " ".join(cnpj_base))
    print("Sequência:           ", " ".join(map(str, sequencia1)))
    
    produtos = [int(cnpj_base[i]) * sequencia1[i] for i in range(12)]
    soma = sum(produtos)
    resto = soma % 11
    primeiro_digito = 0 if resto < 2 else 11 - resto
    
    print("Produtos:            ", " ".join(map(str, produtos)))
    print(f"Soma: {soma}")
    print(f"Resto (soma % 11): {resto}")
    print(f"1º Dígito: {primeiro_digito}")
    print()
    
    # Cálculo do 2º dígito
    print("Cálculo do 2º Dígito Verificador:")
    cnpj_com_primeiro = cnpj_base + str(primeiro_digito)
    sequencia2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    print("Primeiros 13 dígitos:", " ".join(cnpj_com_primeiro))
    print("Sequência:           ", " ".join(map(str, sequencia2)))
    
    produtos = [int(cnpj_com_primeiro[i]) * sequencia2[i] for i in range(13)]
    soma = sum(produtos)
    resto = soma % 11
    segundo_digito = 0 if resto < 2 else 11 - resto
    
    print("Produtos:            ", " ".join(map(str, produtos)))
    print(f"Soma: {soma}")
    print(f"Resto (soma % 11): {resto}")
    print(f"2º Dígito: {segundo_digito}")
    print()
    
    cnpj_completo = cnpj_com_primeiro + str(segundo_digito)
    print(f"CNPJ Completo: {cnpj_completo}")
    print(f"CNPJ Formatado: {cnpj_completo[:2]}.{cnpj_completo[2:5]}.{cnpj_completo[5:8]}/{cnpj_completo[8:12]}-{cnpj_completo[12:14]}")
    print()
    
    # Validar
    valido, mensagem = ValidadorCNPJ.validar(cnpj_completo)
    print(f"Validação: {'✓ Válido' if valido else '✗ Inválido'}")
    if mensagem:
        print(f"Mensagem: {mensagem}")
    print()


if __name__ == "__main__":
    teste_validador_cnpj()
    print("\n")
    teste_validador_valores()
    print("\n")
    teste_validador_razao_social()
    print("\n")
    exemplo_calculo_cnpj()
    
    print("=" * 80)
    print("TESTES CONCLUÍDOS")
    print("=" * 80)
