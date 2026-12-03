# analizador-lexico — Compilador de un lenguaje tipo C

Compilador escrito en Python para un lenguaje con sintaxis tipo C (`int`, `float`, `string`,
`void`, `if/else`, `while`, `for`, funciones y la función predefinida `imprimir(...)`).
Traduce el programa fuente a ensamblador **MIPS32** que se ejecuta en el simulador **MARS 4.5**.

## Fases

| Fase | Módulo | Entrada → Salida |
| ---- | ------ | ---------------- |
| 1. Análisis léxico | `lexer.py` | código fuente → tokens + errores léxicos |
| 2. Análisis sintáctico | `sintactico.py` | tokens → AST + errores sintácticos (modo pánico). Gramática en `GRAMATICA.md` |
| 3. Análisis semántico | `semantico.py` | AST → tabla de símbolos + errores semánticos; decora cada expresión con su tipo (`node.type`) |
| 4A. Código intermedio | `intermedio.py` | AST decorado → código de tres direcciones (cuádruplos) |
| 4B. Código objeto | `mips.py` | cuádruplos → archivo `.asm` para MARS |

`main.py` encadena las fases y se detiene en la primera que reporte errores.

## Requisitos

- Python 3.8 o superior (sin dependencias externas).
- Java 8 o superior y `Mars4_5.jar` ([descarga](https://github.com/dpetersanderson/MARS/releases)) para ejecutar el `.asm`.

## Uso

```
python main.py <archivo> [--tokens] [--ast] [--cuadruplos] [--asm]
java -jar Mars4_5.jar nc <archivo>.asm
```

| Opción | Muestra |
| ------ | ------- |
| `--tokens` | la lista de tokens |
| `--ast` | el árbol sintáctico con el tipo de cada expresión (`OpBinaria: * [float]`) |
| `--cuadruplos` | la tabla de cuádruplos (`# \| op \| arg1 \| arg2 \| resultado`) |
| `--asm` | el código MIPS generado (además de escribirlo en el `.asm`) |

El código de tres direcciones se imprime siempre que el programa no tenga errores, y el `.asm` se
escribe junto al archivo fuente (`tests/caso_valido.txt` → `tests/caso_valido.asm`).
En MARS, la opción `nc` omite el aviso de copyright.

## Casos de prueba (`tests/`)

| Archivo | Qué prueba |
| ------- | ---------- |
| `caso_valido_expresiones.txt`, `caso_valido_control.txt`, `caso_valido_funciones.txt`, `caso_valido_fase2.txt` | Fase 2: programas sintácticamente válidos |
| `caso_error_fase2.txt` | Fase 2: errores sintácticos y recuperación |
| `caso_valido.txt` | Fase 3: ámbitos, recursión, promoción int → float |
| `caso_error.txt` | Fase 3: las 6 verificaciones semánticas |
| `caso_fase4_enteros.txt` | Fase 4: solo `int` (lo obligatorio en MIPS) |
| `caso_fase4_float_string.txt` | Fase 4: `float` y `string` |
| `caso_error_division.txt` | Fase 4: error en ejecución por división entre cero |
| `caso_fase4_recursion_infinita.txt` | Fase 4: error en ejecución por desbordamiento de pila |

Los casos de la Fase 4 indican en sus comentarios la salida esperada en MARS.
