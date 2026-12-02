import os
import sys
from lexer import Lexer, Token
from sintactico import Parser
from semantico import SemanticAnalyzer, format_table
from intermedio import IntermediateCodeGenerator, format_code, format_quads
from mips import MipsGenerator

OMITIDO = "Análisis semántico omitido: corrija primero los errores anteriores."

# --- 1. Leer el archivo -------------------------------------------------------
if len(sys.argv) < 2:
    print("Uso: python main.py <archivo> [--tokens] [--ast] [--cuadruplos]")
    sys.exit(1)

ruta = sys.argv[1]
mostrar_tokens = "--tokens" in sys.argv
mostrar_ast = "--ast" in sys.argv
mostrar_cuadruplos = "--cuadruplos" in sys.argv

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
    print("Generación de código omitida: corrija primero los errores semánticos.")
    sys.exit(1)

# --- 5. Código intermedio (Fase 4, parte A) ----------------------------------
generador = IntermediateCodeGenerator()
cuadruplos = generador.generate(programa)

print("\n=== CÓDIGO INTERMEDIO (TRES DIRECCIONES) ===")
print(format_code(cuadruplos))

if mostrar_cuadruplos:
    print("\n=== CUÁDRUPLOS ===")
    print(format_quads(cuadruplos))

# --- 6. Código objeto MIPS (Fase 4, parte B) ---------------------------------
try:
    asm = MipsGenerator(cuadruplos, generador.types, generador.return_types).generate()
except NotImplementedError as e:
    print(f"\nGeneración de MIPS incompleta: {e} (pendiente en mips.py)")
    sys.exit(1)

ruta_asm = os.path.splitext(ruta)[0] + ".asm"      # tests/caso.txt -> tests/caso.asm
with open(ruta_asm, 'w', encoding='utf-8') as archivo:
    archivo.write(asm)

print("\n=== CÓDIGO MIPS ===")
print(f"Archivo generado: {ruta_asm}")
print(f"Ejecutar con: java -jar Mars4_5.jar nc {ruta_asm}")
print("Resultado: COMPILACIÓN EXITOSA")
