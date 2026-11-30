import sys
from lexer import Lexer, Token
from sintactico import Parser

# --- 1. Leer el archivo -------------------------------------------------------
if len(sys.argv) < 2:
    print("Uso: python main.py <archivo> [--tokens]")
    sys.exit(1)

ruta = sys.argv[1]
mostrar_tokens = "--tokens" in sys.argv

try:
    with open(ruta, 'r', encoding='utf-8') as archivo:
        codigo = archivo.read()
except FileNotFoundError:
    print(f"Error: No se encontró el archivo '{ruta}'")
    sys.exit(1)

# --- 2. Análisis léxico (Fase 1) ---------------------------------------------
lexer = Lexer(codigo)
tokens, errores_lexicos = lexer.tokenize()

if mostrar_tokens:                       # la lista de tokens ya no se imprime por defecto
    for t in tokens:
        lexema = f"'{t.value}'"
        print(f"[TOKEN] Tipo: {t.type:<16} | Lexema: {lexema:<12} | Posición: [Línea {t.line}, Col {t.column}]")

for e in errores_lexicos:
    print(f"[ERROR LÉXICO] {e.message} '{e.char}' en Posición: [Línea {e.line}, Col {e.column}]")

if errores_lexicos:                      # con tokens inválidos el parser no es confiable
    print(f"Errores léxicos: {len(errores_lexicos)}")
    sys.exit(1)

# --- 3. Análisis sintáctico (Fase 2) -----------------------------------------
programa, errores = Parser(tokens).parse()

if errores:
    for e in errores:
        print(f"[ERROR SINTÁCTICO] {e.message} en Posición: [Línea {e.line}, Col {e.column}]")
    print(f"Errores sintácticos: {len(errores)}")
    sys.exit(1)

print("Análisis sintáctico completado sin errores.")
print(programa.pretty())
print("Errores sintácticos: 0")
print("Resultado: COMPILACIÓN EXITOSA")