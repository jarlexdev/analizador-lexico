"""
MÓDULO: sintactico.py
PROYECTO FINAL: COMPILADORES - FASE 2

Analizador Sintáctico Descendente Recursivo. Cada regla de la gramática
(ver GRAMATICA.md) corresponde a un método de la clase Parser.

Nota: no se llama parser.py porque en Python 3.8 y 3.9 existe un módulo
estándar con ese nombre que tiene prioridad al hacer el import.
"""

from typing import List, Optional, Tuple

from lexer import Token

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class ASTNode:
    """Nodo del Árbol de Sintaxis Abstracta (AST)."""

    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None, line: int = 0, column: int = 0):
        self.kind = kind            # Tipo de nodo: 'Programa', 'If', 'OpBinaria', ...
        self.value = value          # Dato asociado: nombre, operador, literal...
        self.children = children or []
        self.line = line            # Posición del token de origen (para la Fase 3)
        self.column = column
        self.type: Optional[str] = None   # tipo de la expresión (lo asigna la Fase 3)

    def pretty(self, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
        """Devuelve el árbol como texto con sangría."""
        label = self.kind if self.value is None else f"{self.kind}: {self.value}"
        if self.type is not None:           # expresiones decoradas por la Fase 3
            label += f" [{self.type}]"
        if is_root:
            lines, child_prefix = [label], ""
        else:
            lines = [prefix + ("└── " if is_last else "├── ") + label]
            child_prefix = prefix + ("    " if is_last else "│   ")
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return "\n".join(lines)


class ParseError(Exception):
    """Error sintáctico detectado (se lanza para abortar la regla actual)."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

# ==============================================================================
# 2. CONSTANTES DE LA GRAMÁTICA
# ==============================================================================

# Operadores, delimitadores y palabras reservadas se comparan por su LEXEMA
# (token.value) con self.check(...), así no importa cómo se llamen sus tipos
# en el lexer. Identificadores y literales se comparan por su TIPO.
LITERALS = {'INT_LITERAL': 'Entero', 'FLOAT_LITERAL': 'Flotante', 'STRING_LITERAL': 'Cadena'}

# Conjuntos de la gramática: tipos de dato y tokens que inician una sentencia.
TYPES = {'int', 'float', 'string'}
STATEMENT_START = ('int', 'float', 'string', 'void', 'if', 'while', 'for', 'return', '{') 

# ==============================================================================
# 3. CLASE PRINCIPAL DEL ANALIZADOR SINTÁCTICO
# ==============================================================================

class Parser:
    """
    Analizador Sintáctico (Parser) descendente recursivo.
    Transforma una lista de Tokens en un AST y una lista de Errores Sintácticos.

    Regla general: cada regla de la gramática (GRAMATICA.md) es un método.
    Un método consume los tokens de su construcción y retorna un ASTNode;
    si encuentra un token inesperado lanza un ParseError (ver self.expect).
    """

    def __init__(self, tokens: List[Token]):
        # Se agrega un token EOF para no tener que revisar el fin de la lista.
        last = tokens[-1] if tokens else Token('EOF', '', 1, 0)
        eof = Token('EOF', '', last.line, last.column + len(last.value))
        self.tokens = list(tokens) + [eof]
        self.pos = 0
        self.errors: List[ParseError] = []

    # --------------------------------------------------------------------------
    # Utilidades
    # --------------------------------------------------------------------------

    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, k: int = 1) -> Token:
        """Mira k tokens adelante sin consumirlos (lookahead)."""
        return self.tokens[min(self.pos + k, len(self.tokens) - 1)]

    def check(self, *values: str) -> bool:
        """¿El token actual es alguno de estos lexemas? (no aplica a ID ni literales)"""
        tok = self.current
        return tok.type not in ('ID', 'EOF') and tok.type not in LITERALS and tok.value in values

    def at_end(self) -> bool:
        return self.current.type == 'EOF'

    def advance(self) -> Token:
        tok = self.current
        if not self.at_end():
            self.pos += 1
        return tok

    @staticmethod
    def describe(tok: Token) -> str:
        return "fin de archivo" if tok.type == 'EOF' else f"'{tok.value}'"

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = "") -> Token:
        """Consume el lexema esperado o lanza un ParseError."""
        if self.check(value):
            return self.advance()
        msg = f"Se esperaba '{value}'{' ' + context if context else ''} pero se encontró {self.describe(self.current)}"
        # Para ';' y ')' faltantes se señala justo después del token anterior,
        # que es donde el programador olvidó escribirlo.
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = "") -> Token:
        if self.current.type == 'ID':
            return self.advance()
        raise self.error(f"Se esperaba un identificador{' ' + context if context else ''} "
                         f"pero se encontró {self.describe(self.current)}")

    # --------------------------------------------------------------------------
    # Recuperación de errores
    # --------------------------------------------------------------------------

    def synchronize(self):
        """
        Recuperación en Modo Pánico: descarta tokens hasta un punto seguro:
          - justo después de un ';'
          - justo antes de un '}'
          - justo antes del inicio de una nueva sentencia (int, if, while...)
        """
        while not self.at_end():
            if self.pos > 0 and self.tokens[self.pos - 1].value == ';' \
                    and self.tokens[self.pos - 1].type not in LITERALS:
                return
            if self.check('}') or self.check(*STATEMENT_START):
                return
            self.advance()

    def recover(self, err: ParseError, start: int):
        """Guarda el error y sincroniza. Garantiza avanzar (evita ciclos infinitos)."""
        self.errors.append(err)
        if self.pos == start:          # el error ocurrió sin consumir nada
            self.advance()
        self.synchronize()

    def statement_or_recover(self) -> Optional[ASTNode]:
        """Analiza una sentencia; si falla, registra el error y se recupera."""
        start = self.pos
        try:
            return self.statement()
        except ParseError as err:
            self.recover(err, start)
            return None

    # --------------------------------------------------------------------------
    # programa -> { sentencia }
    # --------------------------------------------------------------------------

    def parse(self) -> Tuple[ASTNode, List[ParseError]]:
        """Analiza el programa completo y retorna (AST, errores)."""
        program = ASTNode('Programa')
        while not self.at_end():
            node = self.statement_or_recover()
            if node is not None:
                program.children.append(node)
        return program, self.errors

    # --------------------------------------------------------------------------
    # Sentencias
    # --------------------------------------------------------------------------

    def statement(self) -> ASTNode:
        """
        sentencia -> declaracion | if | while | for | return | bloque
                   | ';' | expresion ';'
        """
        if self.check(*TYPES, 'void'):
            return self.declaration()
        if self.check('if'):
            return self.if_statement()
        if self.check('while'):
            return self.while_statement()
        if self.check('for'):
            return self.for_statement()
        if self.check('return'):
            return self.return_statement()
        if self.check('{'):
            return self.block()
        if self.check(';'):
            tok = self.advance()
            return ASTNode('SentenciaVacia', line=tok.line, column=tok.column)
        if self.check('else'):
            raise self.error("'else' sin 'if' correspondiente")
        # Sentencia de expresión: x = y + 2;   imprimir(x);
        start = self.current
        expr = self.expression()
        self.expect(';')
        return ASTNode('SentenciaExpresion', children=[expr], line=start.line, column=start.column)

    def block(self) -> ASTNode:
        """bloque -> '{' { sentencia } '}'"""
        tok = self.expect('{')
        node = ASTNode('Bloque', line=tok.line, column=tok.column)
        while not self.check('}') and not self.at_end():
            child = self.statement_or_recover()      # un error no tumba todo el bloque
            if child is not None:
                node.children.append(child)
        self.expect('}')
        return node

    # ---------- Declaraciones ----------

    def declaration(self) -> ASTNode:
        """declaracion -> funcion | declaracion_var ';'"""
        is_function = self.check('void') or (
            self.peek(1).type == 'ID' and self.peek(2).type not in LITERALS
            and self.peek(2).value == '(')           # lookahead de 2 tokens: tipo ID '('
        if is_function:
            return self.function_declaration()
        node = self.var_declaration()
        self.expect(';')
        return node

    def var_declaration(self) -> ASTNode:
        """declaracion_var -> tipo variable { ',' variable }     (sin el ';')
           variable        -> ID [ '=' expresion ]"""
        type_tok = self.advance()                                # int | float | string
        decl = ASTNode('Declaracion', type_tok.value, line=type_tok.line, column=type_tok.column)
        while True:
            name = self.expect_id()
            var = ASTNode('Variable', name.value, line=name.line, column=name.column)
            if self.check('='):
                self.advance()
                var.children.append(self.expression())
            decl.children.append(var)
            if not self.check(','):
                break
            self.advance()
        return decl

    def function_declaration(self) -> ASTNode:
        """funcion -> tipo ID '(' [ parametro { ',' parametro } ] ')' bloque"""
        type_tok = self.advance()                                # int | float | string | void
        name = self.expect_id()
        self.expect('(')
        params = ASTNode('Parametros', line=name.line, column=name.column)
        if not self.check(')'):
            params.children.append(self.parameter())
            while self.check(','):
                self.advance()
                params.children.append(self.parameter())
        self.expect(')')
        body = self.block()
        return ASTNode('Funcion', name.value,
                       [ASTNode('TipoRetorno', type_tok.value, line=type_tok.line, column=type_tok.column),
                        params, body],
                       name.line, name.column)

    def parameter(self) -> ASTNode:
        """parametro -> tipo ID"""
        if not self.check(*TYPES):
            raise self.error(f"Se esperaba un tipo pero se encontró {self.describe(self.current)}")
        type_tok = self.advance()
        name = self.expect_id()
        return ASTNode('Parametro', name.value,
                       [ASTNode('Tipo', type_tok.value, line=type_tok.line, column=type_tok.column)],
                       name.line, name.column)

    # ---------- Control de flujo ----------

    def if_statement(self) -> ASTNode:
        """if -> 'if' '(' expresion ')' sentencia ( 'else' sentencia )?"""
        tok = self.advance()                                     # consume 'if'
        self.expect('(')
        cond = self.expression()
        self.expect(')')
        children = [ASTNode('Condicion', children=[cond]),
                    ASTNode('Entonces', children=[self.statement()])]
        if self.check('else'):            # el else se asocia con el if más cercano
            self.advance()
            children.append(ASTNode('SiNo', children=[self.statement()]))
        return ASTNode('If', children=children, line=tok.line, column=tok.column)

    def while_statement(self) -> ASTNode:
        """while -> 'while' '(' expresion ')' sentencia"""
        tok = self.advance()
        self.expect('(')
        cond = self.expression()
        self.expect(')')
        return ASTNode('While', children=[ASTNode('Condicion', children=[cond]),
                                          ASTNode('Cuerpo', children=[self.statement()])],
                       line=tok.line, column=tok.column)

    def for_statement(self) -> ASTNode:
        """for -> 'for' '(' [ declaracion_var | expresion ] ';' [ expresion ] ';' [ expresion ] ')' sentencia"""
        tok = self.advance()
        self.expect('(')
        init, cond, update = [], [], []
        if self.check(*TYPES):
            init.append(self.var_declaration())
        elif not self.check(';'):
            init.append(self.expression())
        self.expect(';')
        if not self.check(';'):
            cond.append(self.expression())
        self.expect(';')
        if not self.check(')'):
            update.append(self.expression())
        self.expect(')')
        body = self.statement()
        return ASTNode('For', children=[ASTNode('Inicio', children=init),
                                        ASTNode('Condicion', children=cond),
                                        ASTNode('Actualizacion', children=update),
                                        ASTNode('Cuerpo', children=[body])],
                       line=tok.line, column=tok.column)

    def return_statement(self) -> ASTNode:
        """return -> 'return' [ expresion ] ';'"""
        tok = self.advance()
        children = []
        if not self.check(';'):
            children.append(self.expression())
        self.expect(';')
        return ASTNode('Return', children=children, line=tok.line, column=tok.column)

    # --------------------------------------------------------------------------
    # Expresiones  (de menor a mayor precedencia)
    # --------------------------------------------------------------------------

    def expression(self) -> ASTNode:
        """expresion -> asignacion"""
        return self.assignment()

    def assignment(self) -> ASTNode:
        """asignacion -> igualdad ( '=' asignacion )?     [asociativa a la derecha]"""
        left = self.equality()
        if self.check('='):
            eq = self.advance()
            if left.kind != 'Identificador':
                raise ParseError("El lado izquierdo de '=' debe ser una variable",
                                 left.line or eq.line, left.column or eq.column)
            right = self.assignment()       # recursión a la DERECHA: a = b = c
            return ASTNode('Asignacion', left.value, [right], left.line, left.column)
        return left

    def _binary_level(self, next_level, operators) -> ASTNode:
        """Patrón común: nivel -> siguiente { operador siguiente }   [asoc. izquierda]"""
        node = next_level()
        while self.check(*operators):
            op = self.advance()
            right = next_level()
            node = ASTNode('OpBinaria', op.value, [node, right], op.line, op.column)
        return node

    def equality(self) -> ASTNode:
        """igualdad -> relacional { ('==' | '!=') relacional }"""
        return self._binary_level(self.relational, ('==', '!='))

    def relational(self) -> ASTNode:
        """relacional -> aditiva { ('<' | '>' | '<=' | '>=') aditiva }"""
        return self._binary_level(self.additive, ('<', '>', '<=', '>='))

    def additive(self) -> ASTNode:
        """aditiva -> multiplicativa { ('+' | '-') multiplicativa }"""
        return self._binary_level(self.multiplicative, ('+', '-'))

    def multiplicative(self) -> ASTNode:
        """multiplicativa -> unaria { ('*' | '/') unaria }"""
        return self._binary_level(self.unary, ('*', '/'))

    def unary(self) -> ASTNode:
        """unaria -> '-' unaria | primaria"""
        if self.check('-'):
            op = self.advance()
            return ASTNode('OpUnaria', op.value, [self.unary()], op.line, op.column)
        return self.primary()

    def primary(self) -> ASTNode:
        """primaria -> literal | ID | ID '(' argumentos? ')' | '(' expresion ')'"""
        tok = self.current
        if tok.type in LITERALS:
            self.advance()
            return ASTNode(LITERALS[tok.type], tok.value, line=tok.line, column=tok.column)
        if tok.type == 'ID':
            self.advance()
            if self.check('('):                              # llamada: ID seguido de '('
                self.advance()
                args = []
                if not self.check(')'):
                    args.append(self.expression())
                    while self.check(','):
                        self.advance()
                        args.append(self.expression())
                self.expect(')')
                return ASTNode('Llamada', tok.value, args, tok.line, tok.column)
            return ASTNode('Identificador', tok.value, line=tok.line, column=tok.column)
        if self.check('('):
            self.advance()
            inner = self.expression()
            self.expect(')')
            return inner                                     # los paréntesis no crean nodo
        raise self.error(f"Se esperaba una expresión pero se encontró {self.describe(tok)}")