/**
 * Validação de Dados - Versão Java
 * 
 * Implementa validações para:
 * - CNPJs (formato e dígitos verificadores)
 * - Valores numéricos positivos
 * - Razão Social não vazia
 * 
 * Estratégia escolhida: QUARENTENA para CNPJs inválidos
 */

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class ValidadorDados {
    
    static class Registro {
        String cnpj;
        String razaoSocial;
        String trimestre;
        String ano;
        String valorDespesas;
        int linhaOriginal;
        List<String> erros;
        
        Registro(String cnpj, String razaoSocial, String trimestre, String ano, 
                String valorDespesas, int linhaOriginal) {
            this.cnpj = cnpj;
            this.razaoSocial = razaoSocial;
            this.trimestre = trimestre;
            this.ano = ano;
            this.valorDespesas = valorDespesas;
            this.linhaOriginal = linhaOriginal;
            this.erros = new ArrayList<>();
        }
    }
    
    static class ValidadorCNPJ {
        
        static class ResultadoValidacao {
            boolean valido;
            String resultado;
            
            ResultadoValidacao(boolean valido, String resultado) {
                this.valido = valido;
                this.resultado = resultado;
            }
        }
        
        static ResultadoValidacao validarFormato(String cnpj) {
            if (cnpj == null || cnpj.trim().isEmpty()) {
                return new ResultadoValidacao(false, "CNPJ vazio ou inválido");
            }
            
            cnpj = cnpj.trim();
            String cnpjLimpo = cnpj.replaceAll("\\D", "");
            
            if (cnpjLimpo.length() != 14) {
                return new ResultadoValidacao(false, 
                    String.format("CNPJ deve ter 14 dígitos (tem %d)", cnpjLimpo.length()));
            }
            
            if (cnpjLimpo.chars().distinct().count() == 1) {
                return new ResultadoValidacao(false, 
                    "CNPJ com todos os dígitos iguais é inválido");
            }
            
            return new ResultadoValidacao(true, cnpjLimpo);
        }
        
        static int[] calcularDigitosVerificadores(String cnpjBase) {
            // Primeiro dígito
            int[] sequencia1 = {5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
            int soma = 0;
            for (int i = 0; i < 12; i++) {
                soma += Character.getNumericValue(cnpjBase.charAt(i)) * sequencia1[i];
            }
            int resto = soma % 11;
            int primeiroDigito = resto < 2 ? 0 : 11 - resto;
            
            // Segundo dígito
            String cnpjComPrimeiro = cnpjBase + primeiroDigito;
            int[] sequencia2 = {6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
            soma = 0;
            for (int i = 0; i < 13; i++) {
                soma += Character.getNumericValue(cnpjComPrimeiro.charAt(i)) * sequencia2[i];
            }
            resto = soma % 11;
            int segundoDigito = resto < 2 ? 0 : 11 - resto;
            
            return new int[]{primeiroDigito, segundoDigito};
        }
        
        static ResultadoValidacao validarDigitosVerificadores(String cnpjLimpo) {
            String cnpjBase = cnpjLimpo.substring(0, 12);
            int[] digitos = calcularDigitosVerificadores(cnpjBase);
            
            int primeiroReal = Character.getNumericValue(cnpjLimpo.charAt(12));
            int segundoReal = Character.getNumericValue(cnpjLimpo.charAt(13));
            
            if (primeiroReal != digitos[0] || segundoReal != digitos[1]) {
                return new ResultadoValidacao(false,
                    String.format("Dígitos verificadores inválidos. Esperado: %d%d, Obtido: %d%d",
                        digitos[0], digitos[1], primeiroReal, segundoReal));
            }
            
            return new ResultadoValidacao(true, null);
        }
        
        static ResultadoValidacao validar(String cnpj) {
            ResultadoValidacao resultado = validarFormato(cnpj);
            if (!resultado.valido) {
                return resultado;
            }
            
            String cnpjLimpo = resultado.resultado;
            return validarDigitosVerificadores(cnpjLimpo);
        }
    }
    
    static class ValidadorValoresNumericos {
        
        static ResultadoValidacao validar(String valor) {
            if (valor == null || valor.trim().isEmpty()) {
                return new ResultadoValidacao(false, "Valor vazio ou inválido");
            }
            
            try {
                double valorDouble = Double.parseDouble(valor.trim());
                if (valorDouble <= 0) {
                    return new ResultadoValidacao(false,
                        String.format("Valor não é positivo: %.2f", valorDouble));
                }
                return new ResultadoValidacao(true, null);
            } catch (NumberFormatException e) {
                return new ResultadoValidacao(false,
                    String.format("Valor não é numérico: '%s'", valor));
            }
        }
        
        static class ResultadoValidacao {
            boolean valido;
            String resultado;
            
            ResultadoValidacao(boolean valido, String resultado) {
                this.valido = valido;
                this.resultado = resultado;
            }
        }
    }
    
    static class ValidadorRazaoSocial {
        
        static ValidadorCNPJ.ResultadoValidacao validar(String razaoSocial) {
            if (razaoSocial == null || razaoSocial.trim().isEmpty()) {
                return new ValidadorCNPJ.ResultadoValidacao(false, "Razão Social vazia");
            }
            
            String razaoLimpa = razaoSocial.trim();
            
            if (razaoLimpa.length() < 3) {
                return new ValidadorCNPJ.ResultadoValidacao(false,
                    String.format("Razão Social muito curta (mínimo 3 caracteres): '%s'", razaoLimpa));
            }
            
            return new ValidadorCNPJ.ResultadoValidacao(true, null);
        }
    }
    
    static class OrquestradorValidacao {
        List<Registro> registros = new ArrayList<>();
        List<Registro> registrosValidos = new ArrayList<>();
        List<Registro> registrosInvalidos = new ArrayList<>();
        List<Registro> registrosQuarentena = new ArrayList<>();
        
        boolean carregarCSV(String caminhoCSV) {
            try {
                List<String> linhas = Files.readAllLines(Paths.get(caminhoCSV));
                if (linhas.isEmpty()) {
                    System.out.println("Erro: Arquivo CSV vazio");
                    return false;
                }
                
                // Pula header
                for (int i = 1; i < linhas.size(); i++) {
                    String[] partes = linhas.get(i).split(",(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", -1);
                    
                    if (partes.length >= 5) {
                        Registro registro = new Registro(
                            partes[0].trim(),
                            partes[1].trim(),
                            partes[2].trim(),
                            partes[3].trim(),
                            partes[4].trim(),
                            i + 1
                        );
                        registros.add(registro);
                    }
                }
                
                return true;
            } catch (Exception e) {
                System.out.println("Erro ao carregar CSV: " + e.getMessage());
                return false;
            }
        }
        
        void validarRegistros() {
            for (Registro registro : registros) {
                validarRegistro(registro);
                
                boolean temErroCNPJ = registro.erros.stream()
                    .anyMatch(e -> e.startsWith("CNPJ:"));
                
                if (temErroCNPJ) {
                    registrosQuarentena.add(registro);
                } else if (registro.erros.isEmpty()) {
                    registrosValidos.add(registro);
                } else {
                    registrosInvalidos.add(registro);
                }
            }
        }
        
        void validarRegistro(Registro registro) {
            // Validar CNPJ
            ValidadorCNPJ.ResultadoValidacao resultCNPJ = ValidadorCNPJ.validar(registro.cnpj);
            if (!resultCNPJ.valido) {
                registro.erros.add("CNPJ: " + resultCNPJ.resultado);
            }
            
            // Validar Razão Social
            ValidadorCNPJ.ResultadoValidacao resultRazao = 
                ValidadorRazaoSocial.validar(registro.razaoSocial);
            if (!resultRazao.valido) {
                registro.erros.add("RazaoSocial: " + resultRazao.resultado);
            }
            
            // Validar Valor
            ValidadorValoresNumericos.ResultadoValidacao resultValor =
                ValidadorValoresNumericos.validar(registro.valorDespesas);
            if (!resultValor.valido) {
                registro.erros.add("ValorDespesas: " + resultValor.resultado);
            }
        }
        
        void gerarRelatorioCompleto(String caminhoSaida) throws IOException {
            try (PrintWriter writer = new PrintWriter(
                new FileWriter(caminhoSaida, StandardCharsets.UTF_8))) {
                
                writer.println("================================================================================");
                writer.println("RELATÓRIO DE VALIDAÇÃO DE DADOS - VERSÃO JAVA");
                writer.println("================================================================================\n");
                writer.printf("Data/Hora: %s\n", 
                    LocalDateTime.now().format(DateTimeFormatter.ofPattern("dd/MM/yyyy HH:mm:ss")));
                writer.printf("Total de registros: %d\n\n", registros.size());
                
                // Resumo
                writer.println("--------------------------------------------------------------------------------");
                writer.println("RESUMO");
                writer.println("--------------------------------------------------------------------------------");
                writer.printf("✓ Registros VÁLIDOS: %d\n", registrosValidos.size());
                writer.printf("✗ Registros INVÁLIDOS: %d\n", registrosInvalidos.size());
                writer.printf("⚠ Registros em QUARENTENA (CNPJ inválido): %d\n", registrosQuarentena.size());
                double taxa = registros.size() > 0 ? 
                    (registrosValidos.size() * 100.0 / registros.size()) : 0;
                writer.printf("Taxa de sucesso: %.2f%%\n\n", taxa);
                
                // Válidos
                writer.println("--------------------------------------------------------------------------------");
                writer.printf("REGISTROS VÁLIDOS (%d)\n", registrosValidos.size());
                writer.println("--------------------------------------------------------------------------------");
                if (!registrosValidos.isEmpty()) {
                    for (int i = 0; i < Math.min(5, registrosValidos.size()); i++) {
                        Registro r = registrosValidos.get(i);
                        writer.printf("  %d. Linha %d: CNPJ=%s | R$ %s\n",
                            i + 1, r.linhaOriginal, r.cnpj, r.valorDespesas);
                    }
                    if (registrosValidos.size() > 5) {
                        writer.printf("  ... e mais %d registros\n", registrosValidos.size() - 5);
                    }
                } else {
                    writer.println("  Nenhum registro válido encontrado.");
                }
                writer.println();
                
                // Inválidos
                writer.println("--------------------------------------------------------------------------------");
                writer.printf("REGISTROS INVÁLIDOS (%d)\n", registrosInvalidos.size());
                writer.println("--------------------------------------------------------------------------------");
                if (!registrosInvalidos.isEmpty()) {
                    for (int i = 0; i < Math.min(10, registrosInvalidos.size()); i++) {
                        Registro r = registrosInvalidos.get(i);
                        writer.printf("Linha %d:\n", r.linhaOriginal);
                        for (String erro : r.erros) {
                            writer.printf("  • %s\n", erro);
                        }
                        writer.println();
                    }
                    if (registrosInvalidos.size() > 10) {
                        writer.printf("... e mais %d registros inválidos\n", registrosInvalidos.size() - 10);
                    }
                } else {
                    writer.println("  Nenhum registro inválido encontrado.");
                }
                writer.println();
                
                // Quarentena
                writer.println("--------------------------------------------------------------------------------");
                writer.printf("REGISTROS EM QUARENTENA - CNPJ INVÁLIDO (%d)\n", registrosQuarentena.size());
                writer.println("--------------------------------------------------------------------------------");
                writer.println("Estratégia: ISOLAMENTO (Quarentena) - Veja README.md para detalhes.\n");
                if (!registrosQuarentena.isEmpty()) {
                    for (int i = 0; i < Math.min(10, registrosQuarentena.size()); i++) {
                        Registro r = registrosQuarentena.get(i);
                        writer.printf("Linha %d:\n", r.linhaOriginal);
                        writer.printf("  CNPJ: %s\n", r.cnpj);
                        for (String erro : r.erros) {
                            if (erro.startsWith("CNPJ:")) {
                                writer.printf("  • %s\n", erro);
                            }
                        }
                        writer.printf("  Razão Social: %s\n", r.razaoSocial.substring(0, 
                            Math.min(50, r.razaoSocial.length())));
                        writer.printf("  Valor: R$ %s\n\n", r.valorDespesas);
                    }
                    if (registrosQuarentena.size() > 10) {
                        writer.printf("... e mais %d registros em quarentena\n", registrosQuarentena.size() - 10);
                    }
                } else {
                    writer.println("  Nenhum registro em quarentena.");
                }
            }
        }
        
        void imprimirResumo() {
            System.out.println("\n" + "=".repeat(80));
            System.out.println("RESUMO DE VALIDAÇÃO - JAVA");
            System.out.println("=".repeat(80));
            System.out.printf("Total de registros: %d\n", registros.size());
            System.out.printf("✓ Válidos: %d (%.2f%%)\n", registrosValidos.size(),
                registros.size() > 0 ? registrosValidos.size() * 100.0 / registros.size() : 0);
            System.out.printf("✗ Inválidos: %d (%.2f%%)\n", registrosInvalidos.size(),
                registros.size() > 0 ? registrosInvalidos.size() * 100.0 / registros.size() : 0);
            System.out.printf("⚠ Quarentena: %d (%.2f%%)\n", registrosQuarentena.size(),
                registros.size() > 0 ? registrosQuarentena.size() * 100.0 / registros.size() : 0);
            System.out.println("=".repeat(80) + "\n");
        }
    }
    
    public static void main(String[] args) throws IOException {
        String caminhoCSV = "consolidado_despesas.csv";
        
        OrquestradorValidacao validador = new OrquestradorValidacao();
        
        System.out.println("Carregando dados...");
        if (validador.carregarCSV(caminhoCSV)) {
            System.out.printf("✓ %d registros carregados\n", validador.registros.size());
            
            System.out.println("Validando registros...");
            validador.validarRegistros();
            
            validador.imprimirResumo();
            
            String caminhoRelatorio = "relatorio_validacao_java.txt";
            validador.gerarRelatorioCompleto(caminhoRelatorio);
            System.out.printf("✓ Relatório gerado: %s\n", caminhoRelatorio);
            
            System.out.println("✓ Processo concluído com sucesso!");
        } else {
            System.out.println("✗ Erro ao carregar o arquivo CSV");
        }
    }
}
