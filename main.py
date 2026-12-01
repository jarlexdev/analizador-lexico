import sys
from lexer import Lexer, Token
from sintactico import Parser
from semantico import SemanticAnalyzer, format_table

OMITIDO = "Análisis semántico omitido: corrija primero los errores anteriores."

# --- 1. Leer el archivo -------------------------------------------------------
if len(sys.argv) < 2:
    print("Uso: python main.py <archivo> [--tokens] [--ast]")
    sys.exit(1)

ruta = sys.argv[1]
mostrar_tokens = "--tokens" in sys.argv
mostrar_ast = "--ast" in sys.argv

try:
    with open(ruta, 'r', encoding='utf-8') as archivo:
        codigo = archivo.read()
except FileNotFoundError:
    print(f"Error: No se encontró el archivo '{ruta}'")
    sys.exit(1)

# --- 2. Análisis léxico (Fase 1) ---------------------------------------------
lexer = Lexer(codigo)
tokens, errores_lexicos = lexer.tokenize()

if mostrar_tokens:
    for t in tokens:
        lexema = f"'{t.value}'"
        print(f"[TOKEN] Tipo: {t.type:<16} | Lexema: {lexema:<12} | Posición: [Línea {t.line}, Col {t.column}]")

for e in errores_lexicos:
    print(f"[ERROR LÉXICO] {e.message} '{e.char}' en Posición: [Línea {e.line}, Col {e.column}]")

if errores_lexicos:
    print(f"Errores léxicos: {len(errores_lexicos)}")
    print(OMITIDO)
    sys.exit(1)

# --- 3. Análisis sintáctico (Fase 2) -----------------------------------------
programa, errores = Parser(tokens).parse()

if errores:
    for e in errores:
        print(f"[ERROR SINTÁCTICO] {e.message} en Posición: [Línea {e.line}, Col {e.column}]")
    print(f"Errores sintácticos: {len(errores)}")
    print(OMITIDO)
    sys.exit(1)

print("Análisis sintáctico completado sin errores.")
if mostrar_ast:                          # el AST ya no se imprime por defecto
    print(programa.pretty())

# --- 4. Análisis semántico (Fase 3) ------------------------------------------
print("\n=== ANÁLISIS SEMÁNTICO ===")
tabla, errores_sem = SemanticAnalyzer().analyze(programa)

if errores_sem:
    for e in errores_sem:
        print(f"[ERROR SEMÁNTICO] {e.message} en Posición: [Línea {e.line}, Col {e.column}]")
else:
    print("Análisis semántico completado sin errores.")

print("\n=== TABLA DE SÍMBOLOS ===")
print(format_table(tabla))

print(f"\nErrores semánticos: {len(errores_sem)}")
if errores_sem:
    print(f"Resultado: {len(errores_sem)} error(es) encontrados")
    sys.exit(1)
print("Resultado: COMPILACIÓN EXITOSA")