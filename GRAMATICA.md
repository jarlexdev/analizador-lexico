# GRAMATICA.md — Fase 2: Análisis Sintáctico

Gramática del **lenguaje fuente** que analiza el compilador (un lenguaje de sintaxis tipo C:
`int x = 5;`, llaves `{ }`, `void main() { ... }`). El compilador en sí está escrito en Python,
pero los programas que analiza están escritos en este lenguaje, no en Python.

La gramática se implementa en `sintactico.py` como un analizador descendente recursivo:
**una regla = un método** de la clase `Parser`.

Notación EBNF usada:

| Símbolo                                                | Significado                                                       |
| ------------------------------------------------------ | ----------------------------------------------------------------- |
| `A -> B C`                                             | `A` se compone de `B` seguido de `C`                              |
| `A \| B`                                               | alternativa: `A` o `B`                                            |
| `[ X ]`                                                | `X` es opcional (0 o 1 vez)                                       |
| `{ X }`                                                | `X` se repite 0 o más veces                                       |
| `'texto'`                                              | terminal (palabra reservada u operador, se compara por su lexema) |
| `ID`, `INT_LITERAL`, `FLOAT_LITERAL`, `STRING_LITERAL` | terminales que entrega el lexer (se comparan por su tipo)         |

---

## 1. Gramática completa

### 1.1 Programa y sentencias

```ebnf
programa        -> { sentencia } EOF

sentencia       -> declaracion
                 | if
                 | while
                 | for
                 | return
                 | bloque
                 | ';'                       (* sentencia vacía *)
                 | expresion ';'              (* asignación, llamada, etc. *)

bloque          -> '{' { sentencia } '}'
```

### 1.2 Declaraciones

```ebnf
declaracion     -> funcion
                 | declaracion_var ';'

declaracion_var -> tipo_dato variable { ',' variable }
variable        -> ID [ '=' expresion ]

funcion         -> tipo_retorno ID '(' [ parametro { ',' parametro } ] ')' bloque
parametro       -> tipo_dato ID

tipo_dato       -> 'int' | 'float' | 'string'
tipo_retorno    -> tipo_dato | 'void'
```

Para decidir entre `funcion` y `declaracion_var` (ambas empiezan con un tipo) el parser usa
**2 tokens de anticipación (lookahead)**: es función si el tipo es `void` o si la forma es
`tipo ID '('`; en otro caso es una declaración de variables.

### 1.3 Estructuras de control

```ebnf
if              -> 'if' '(' expresion ')' sentencia [ 'else' sentencia ]

while           -> 'while' '(' expresion ')' sentencia

for             -> 'for' '(' [ declaracion_var | expresion ] ';'
                              [ expresion ] ';'
                              [ expresion ] ')' sentencia

return          -> 'return' [ expresion ] ';'
```

- `else if` no necesita regla especial: el `else` va seguido de una `sentencia`, que puede ser otro `if`.
- Las tres partes del `for` son opcionales, así que `for (;;) ;` es válido.

### 1.4 Expresiones (de menor a mayor precedencia)

```ebnf
expresion       -> asignacion

asignacion      -> igualdad [ '=' asignacion ]               (* asociativa a la derecha *)

igualdad        -> relacional      { ( '==' | '!=' ) relacional }
relacional      -> aditiva         { ( '<' | '>' | '<=' | '>=' ) aditiva }
aditiva         -> multiplicativa  { ( '+' | '-' ) multiplicativa }
multiplicativa  -> unaria          { ( '*' | '/' ) unaria }

unaria          -> '-' unaria
                 | primaria

primaria        -> INT_LITERAL
                 | FLOAT_LITERAL
                 | STRING_LITERAL
                 | ID
                 | ID '(' [ argumentos ] ')'                  (* llamada a función *)
                 | '(' expresion ')'

argumentos      -> expresion { ',' expresion }
```

Restricción adicional de `asignacion`: el lado izquierdo de `=` debe ser una variable
(`Identificador`). Si no lo es, el parser reporta
`El lado izquierdo de '=' debe ser una variable`.

---

## 2. Tabla de precedencia y asociatividad

De **menor** a **mayor** precedencia (cada fila se parsea con un método distinto; el nivel más
bajo llama al siguiente, por eso el nivel más profundo se evalúa primero):

|   Nivel   | Operadores                                  | Asociatividad | Método del parser |
| :-------: | ------------------------------------------- | ------------- | ----------------- |
| 1 (menor) | `=`                                         | Derecha       | `assignment`      |
|     2     | `==` `!=`                                   | Izquierda     | `equality`        |
|     3     | `<` `>` `<=` `>=`                           | Izquierda     | `relational`      |
|     4     | `+` `-`                                     | Izquierda     | `additive`        |
|     5     | `*` `/`                                     | Izquierda     | `multiplicative`  |
|     6     | `-` (unario)                                | Derecha       | `unary`           |
| 7 (mayor) | literales, identificadores, llamadas, `( )` | —             | `primary`         |

Cómo queda codificada en la gramática:

- **Precedencia:** un operador de mayor precedencia aparece en una regla _más abajo_.
  Por eso `a + b * 4` se agrupa como `a + (b * 4)`.
- **Asociatividad izquierda:** se escribe con una repetición `{ op siguiente }` y se construye el
  árbol dentro de un ciclo. Así `a - b - 1` es `(a - b) - 1`.
- **Asociatividad derecha:** se escribe con recursión por la derecha. Así `a = b = c = 0` es
  `a = (b = (c = 0))`.
- Los paréntesis no generan nodo propio: solo reagrupan.

### Ausencia de recursión por la izquierda y de ambigüedad

- Ninguna regla comienza con ella misma: las repeticiones se expresan con `{ }`, no con
  `expr -> expr '+' term`.
- **Ambigüedad del `else` ("dangling else"):** se resuelve asociando cada `else` con el `if`
  _más cercano_ que aún no tiene `else`. En el código, el `if` consume el `else` apenas lo ve.
- Las demás decisiones se toman mirando 1 token, salvo declaración de variable vs. función
  (2 tokens, ver 1.2). Se cumple el máximo de 2–3 tokens de lookahead.

---

## 3. Estrategia de recuperación de errores (Modo Pánico)

Objetivo: **no detenerse en el primer error** y reportar todos los que haya en una sola ejecución.

### 3.1 Cómo se detecta un error

Los métodos usan `expect(...)`, `expect_id()` o `error(...)`. Si el token no es el esperado,
lanzan un `ParseError` con el mensaje

```
Se esperaba X pero se encontró Y        (línea y columna del token)
```

Para `;` y `)` faltantes la posición se señala **justo después del token anterior**, que es
donde el programador olvidó escribirlos.

### 3.2 Cómo se recupera

1. `statement_or_recover()` envuelve la llamada a `statement()` en un `try/except ParseError`.
2. Al capturar un error, `recover()` lo guarda en `self.errors` y llama a `synchronize()`.
3. `synchronize()` descarta tokens hasta llegar a un **punto de sincronización**.
4. El análisis continúa con la siguiente sentencia.

### 3.3 Puntos de sincronización

`synchronize()` se detiene (sin consumir) en el primer caso que encuentre:

| Punto                                                                                                              | Motivo                                                     |
| ------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| **Justo después de un `;`**                                                                                        | Terminó la sentencia que falló.                            |
| **Justo antes de `}`**                                                                                             | Termina el bloque actual; no se debe saltar su cierre.     |
| **Justo antes del inicio de una sentencia**: `int`, `float`, `string`, `void`, `if`, `while`, `for`, `return`, `{` | Empieza una sentencia nueva y es seguro retomar desde ahí. |
| **Fin de archivo**                                                                                                 | No hay nada más que analizar.                              |

### 3.4 Garantías

- **Siempre avanza:** si el error ocurrió sin consumir ningún token, `recover()` consume uno
  antes de sincronizar. Así nunca hay un ciclo infinito.
- **Recuperación dentro de bloques:** `block()` también usa `statement_or_recover()`, de modo
  que un error dentro de `{ ... }` no descarta el resto del bloque ni de la función.
- **`else` suelto:** `statement()` reporta `'else' sin 'if' correspondiente` y la recuperación
  continúa normalmente.

### 3.5 Limitaciones

Un error puede provocar errores en cascada (por ejemplo, un `)` faltante puede hacer que se
interprete mal lo que sigue hasta el siguiente punto de sincronización). Es una limitación
normal del modo pánico: se prioriza no detenerse y reportar la mayor cantidad de errores reales.

---

## 4. Nodos del AST (entrada de la Fase 3)

Cada nodo guarda `kind`, `value`, `children`, `line` y `column` de su token de origen.

| Nodo (`kind`)                                                        | `value`                         | Hijos                                                                       |
| -------------------------------------------------------------------- | ------------------------------- | --------------------------------------------------------------------------- |
| `Programa`                                                           | —                               | sentencias de nivel superior                                                |
| `Declaracion`                                                        | tipo (`int`, `float`, `string`) | uno o más `Variable`                                                        |
| `Variable`                                                           | nombre                          | expresión inicial (opcional)                                                |
| `Funcion`                                                            | nombre                          | `TipoRetorno`, `Parametros`, `Bloque`                                       |
| `TipoRetorno`                                                        | tipo                            | —                                                                           |
| `Parametros`                                                         | —                               | uno o más `Parametro`                                                       |
| `Parametro`                                                          | nombre                          | `Tipo`                                                                      |
| `Tipo`                                                               | tipo                            | —                                                                           |
| `Bloque`                                                             | —                               | sentencias                                                                  |
| `If`                                                                 | —                               | `Condicion`, `Entonces`, `SiNo` (opcional)                                  |
| `While`                                                              | —                               | `Condicion`, `Cuerpo`                                                       |
| `For`                                                                | —                               | `Inicio`, `Condicion`, `Actualizacion`, `Cuerpo`                            |
| `Condicion`, `Entonces`, `SiNo`, `Cuerpo`, `Inicio`, `Actualizacion` | —                               | la expresión o sentencia correspondiente (pueden quedar vacíos en el `for`) |
| `Return`                                                             | —                               | expresión (opcional)                                                        |
| `SentenciaExpresion`                                                 | —                               | una expresión                                                               |
| `SentenciaVacia`                                                     | —                               | —                                                                           |
| `Asignacion`                                                         | nombre de la variable           | expresión asignada                                                          |
| `OpBinaria`                                                          | operador                        | operando izquierdo, operando derecho                                        |
| `OpUnaria`                                                           | `-`                             | operando                                                                    |
| `Llamada`                                                            | nombre de la función            | argumentos                                                                  |
| `Identificador`                                                      | nombre                          | —                                                                           |
| `Entero`, `Flotante`, `Cadena`                                       | lexema del literal              | —                                                                           |
