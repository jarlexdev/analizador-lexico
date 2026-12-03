"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3

Analizador Semántico: recorre el AST de la Fase 2 con un método visit_<Tipo>
por cada tipo de nodo, mantiene una Tabla de Símbolos con ámbitos anidados y
verifica tipos, declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Symbol(NamedTuple):
    """Entrada de la Tabla de Símbolos."""
    name: str
    category: str                   # 'variable', 'parametro' o 'funcion'
    type: str                       # tipo de la variable o tipo de retorno de la función
    scope: str                      # nombre del ámbito donde se declaró
    line: int
    params: Tuple[str, ...] = ()    # solo funciones: tipos de los parámetros
    variadic: bool = False          # solo funciones predefinidas como imprimir(...)

    def type_label(self) -> str:
        if self.category == 'funcion':
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):
    message: str
    line: int
    column: int


class SymbolTable:
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> Symbol."""

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [('global', {})]
        self.all_symbols: List[Symbol] = []     # historial para imprimir la tabla

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):
        self.scopes.append((name, {}))

    def close_scope(self):
        self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:
        """Declara en el ámbito actual. Si ya existía ahí, retorna el anterior."""
        ambito = self.scopes[-1][1]              # diccionario del ámbito actual
        if symbol.name in ambito:                # redeclaración: no se guarda nada
            return ambito[symbol.name]
        ambito[symbol.name] = symbol
        if symbol.scope != '-':                  # '-' marca las funciones predefinidas
            self.all_symbols.append(symbol)
        return None

    def lookup(self, name: str) -> Optional[Symbol]:
        """Busca desde el ámbito actual hacia el global."""
        for _, ambito in reversed(self.scopes):  # del más interno al global
            if name in ambito:
                return ambito[name]
        return None

# ==============================================================================
# 2. REGLAS DE TIPOS
# ==============================================================================

ERROR = 'error'      # tipo de una expresión que ya generó un error (evita cascadas)
NUMERIC = ('int', 'float')

def assignable(target, value) -> bool:
    """¿Se puede guardar un valor de tipo 'value' en una variable de tipo 'target'?"""
    if target == ERROR or value == ERROR:      # ya se reportó un error: no repetir
        return True
    if target == value:                        # int<-int, float<-float, string<-string
        return True
    return target == 'float' and value == 'int'   # promoción int -> float

def binary_result(op, left, right) -> str:
    """Tipo resultante de 'left op right', o ERROR si la combinación no es válida."""
    if left in NUMERIC and right in NUMERIC:
        if op in ('+', '-', '*', '/'):
            return 'float' if 'float' in (left, right) else 'int'
        return 'int'                           # < > <= >= == != entre numéricos
    if left == 'string' and right == 'string':
        if op == '+':
            return 'string'                    # concatenación
        if op in ('==', '!='):
            return 'int'
    return ERROR

# ==============================================================================
# 3. ANALIZADOR SEMÁNTICO
# ==============================================================================

class SemanticAnalyzer:
    """
    Recorre el AST con un método visit_<Tipo> por cada tipo de nodo
    (visit_Funcion, visit_Declaracion, visit_Asignacion, visit_OpBinaria...).
    Los métodos de sentencias no retornan nada; los de expresiones retornan
    el tipo calculado: 'int', 'float', 'string', 'void' o ERROR.

    Tipos de nodo que produce el parser de la Fase 2:
      Programa, Funcion, Parametros, Parametro, Declaracion, Variable, Bloque,
      If, While, For, Return, SentenciaExpresion, SentenciaVacia, Asignacion,
      OpBinaria, OpUnaria, Llamada, Identificador, Entero, Flotante, Cadena.

    Si falta un método visit_..., el programa se detiene indicando cuál.
    """

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None   # para validar 'return'
        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(Symbol('imprimir', 'funcion', 'void', '-', 0, variadic=True))

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Falta el método visit_{node.kind}")
        result = method(node)
        if result is not None:          # solo las expresiones retornan un tipo:
            node.type = result          # se guarda en el nodo (AST decorado para la Fase 4)
        return result

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)
        # El programa arranca en main(): debe existir como función en el ámbito global.
        principal = self.table.scopes[0][1].get('main')
        if principal is None or principal.category != 'funcion':
            self.errors.append(SemanticError("El programa debe tener una función 'main'", 1, 1))

    # ---------- Literales ----------
    def visit_Entero(self, node):
        return 'int'

    def visit_Flotante(self, node):
        return 'float'

    def visit_Cadena(self, node):
        return 'string'

    # ---------- EJEMPLO RESUELTO ----------
    def check_condition(self, cond: ASTNode, keyword: str):
        """Verifica que la condición de if/while/for sea numérica."""
        expr = cond.children[0]
        t = self.visit(expr)
        if t not in NUMERIC and t != ERROR:    # ERROR: ya se reportó, no repetir
            self.error(f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'", expr)

    def visit_If(self, node: ASTNode):
        """If -> [Condicion, Entonces, SiNo?]"""
        self.check_condition(node.children[0], 'if')
        for branch in node.children[1:]:          # Entonces y SiNo
            self.visit(branch.children[0])

    # ---------- Ayudantes ----------
    def declare_symbol(self, name, category, type_, node, params=()):
        """Declara un símbolo en el ámbito actual y reporta si ya existía."""
        simbolo = Symbol(name, category, type_, self.table.current_scope, node.line, params)
        anterior = self.table.declare(simbolo)
        if anterior is not None:
            etiqueta = {'variable': 'Variable', 'parametro': 'Parámetro', 'funcion': 'Función'}[category]
            terminacion = 'o' if category == 'parametro' else 'a'
            self.error(f"{etiqueta} '{name}' ya declarad{terminacion} en este ámbito "
                       f"(Línea {anterior.line})", node)
        return simbolo

    def value_of(self, expr):
        """Tipo de una expresión que debe producir un valor: una llamada 'void' no sirve."""
        tipo = self.visit(expr)
        if tipo == 'void':
            self.error(f"La función '{expr.value}' es de tipo 'void' y no puede usarse "
                       f"en una expresión", expr)
            return ERROR
        return tipo

    # ---------- Variables ----------
    def visit_Identificador(self, node):
        simbolo = self.table.lookup(node.value)
        if simbolo is None:
            self.error(f"Variable '{node.value}' no declarada", node)
            return ERROR
        if simbolo.category == 'funcion':
            self.error(f"'{node.value}' es una función, no una variable", node)
            return ERROR
        return simbolo.type

    def visit_Declaracion(self, node):
        """Declaracion(tipo) -> [Variable(nombre) -> [inicializador?], ...]"""
        tipo = node.value
        for variable in node.children:
            if variable.children:                         # tiene inicializador
                valor = self.value_of(variable.children[0])
                if not assignable(tipo, valor):
                    self.error(f"Tipos incompatibles: no se puede asignar '{valor}' a "
                               f"'{variable.value}' de tipo '{tipo}'", variable)
            self.declare_symbol(variable.value, 'variable', tipo, variable)

    # ---------- Sentencias simples ----------
    def visit_SentenciaExpresion(self, node):
        self.visit(node.children[0])          # aquí sí se permite una llamada 'void'

    def visit_SentenciaVacia(self, node):
        pass

    # ---------- Asignación y operadores ----------
    def visit_Asignacion(self, node):
        """Asignacion(nombre) -> [expresion]"""
        simbolo = self.table.lookup(node.value)
        valor = self.value_of(node.children[0])       # se evalúa siempre, para ver sus errores
        if simbolo is None:
            self.error(f"Variable '{node.value}' no declarada", node)
            return ERROR
        if simbolo.category == 'funcion':
            self.error(f"'{node.value}' es una función, no una variable", node)
            return ERROR
        if not assignable(simbolo.type, valor):
            self.error(f"Tipos incompatibles: no se puede asignar '{valor}' a "
                       f"'{node.value}' de tipo '{simbolo.type}'", node)
        return simbolo.type

    def visit_OpBinaria(self, node):
        """OpBinaria(operador) -> [izquierda, derecha]"""
        izq = self.value_of(node.children[0])
        der = self.value_of(node.children[1])
        if izq == ERROR or der == ERROR:              # ya se reportó: no generar más mensajes
            return ERROR
        resultado = binary_result(node.value, izq, der)
        if resultado == ERROR:
            self.error(f"Operador '{node.value}' no aplicable entre '{izq}' y '{der}'", node)
        return resultado

    def visit_OpUnaria(self, node):
        """OpUnaria('-') -> [operando]"""
        tipo = self.value_of(node.children[0])
        if tipo == ERROR:
            return ERROR
        if tipo not in NUMERIC:
            self.error(f"Operador '{node.value}' no aplicable a '{tipo}'", node)
            return ERROR
        return tipo

    # ---------- Funciones y ámbitos ----------
    def visit_Funcion(self, node):
        """Funcion(nombre) -> [TipoRetorno, Parametros, Bloque]"""
        tipo_retorno, parametros, cuerpo = node.children
        if len(self.table.scopes) > 1:           # solo se permiten funciones en el ámbito global
            self.error(f"La función '{node.value}' debe declararse en el ámbito global, "
                       f"no dentro de otra función o bloque", node)
        tipos_params = tuple(p.children[0].value for p in parametros.children)
        # Se registra ANTES de visitar el cuerpo, para permitir la recursión.
        if node.value == 'main' and tipos_params:   # main se llama sin argumentos (call main, 0)
            self.error("La función 'main' no debe recibir parámetros", node)
        simbolo = self.declare_symbol(node.value, 'funcion', tipo_retorno.value, node, tipos_params)
        anterior = self.current_function
        self.current_function = simbolo
        self.table.open_scope(node.value)                # parámetros y cuerpo comparten ámbito
        for p in parametros.children:
            self.declare_symbol(p.value, 'parametro', p.children[0].value, p)
        for sentencia in cuerpo.children:                # sin visit_Bloque: no abre otro ámbito
            self.visit(sentencia)
        self.table.close_scope()
        self.current_function = anterior

    def visit_Bloque(self, node):
        self.table.open_scope(f"{self.table.current_scope} > bloque L{node.line}")
        self.visit_children(node)
        self.table.close_scope()

    def visit_While(self, node):
        """While -> [Condicion, Cuerpo]"""
        self.check_condition(node.children[0], 'while')
        self.visit(node.children[1].children[0])

    def visit_For(self, node):
        """For -> [Inicio, Condicion, Actualizacion, Cuerpo]  (las tres primeras pueden estar vacías)"""
        inicio, condicion, actualizacion, cuerpo = node.children
        self.table.open_scope(f"{self.table.current_scope} > for L{node.line}")
        for parte in inicio.children:
            self.visit(parte)
        if condicion.children:                           # for (;;) no tiene condición
            self.check_condition(condicion, 'for')
        for parte in actualizacion.children:
            self.visit(parte)
        self.visit(cuerpo.children[0])
        self.table.close_scope()

    def visit_Return(self, node):
        funcion = self.current_function
        if funcion is None:
            self.error("'return' fuera de una función", node)
            return
        if node.children:                                # return con valor
            valor = self.value_of(node.children[0])
            if funcion.type == 'void':
                self.error(f"La función '{funcion.name}' es de tipo 'void' y no puede "
                           f"retornar un valor", node)
            elif not assignable(funcion.type, valor):
                self.error(f"La función '{funcion.name}' debe retornar '{funcion.type}', "
                           f"pero se retorna '{valor}'", node)
        elif funcion.type != 'void':                     # return sin valor
            self.error(f"La función '{funcion.name}' debe retornar un valor de tipo "
                       f"'{funcion.type}'", node)

    # ---------- Llamadas a función ----------
    def visit_Llamada(self, node):
        """Llamada(nombre) -> [argumentos...]"""
        tipos_args = [self.value_of(arg) for arg in node.children]   # se evalúan siempre
        simbolo = self.table.lookup(node.value)
        if simbolo is None:
            self.error(f"Función '{node.value}' no declarada", node)
            return ERROR
        if simbolo.category != 'funcion':
            self.error(f"'{node.value}' es una variable, no una función", node)
            return ERROR
        if simbolo.variadic:                                         # imprimir(...): cualquier cosa
            return simbolo.type
        esperados = len(simbolo.params)
        if len(tipos_args) != esperados:
            self.error(f"La función '{node.value}' espera {esperados} argumento(s) "
                       f"pero recibió {len(tipos_args)}", node)
            return simbolo.type
        for i, (esperado, recibido) in enumerate(zip(simbolo.params, tipos_args), start=1):
            if not assignable(esperado, recibido):
                self.error(f"Argumento {i} de '{node.value}': no se puede pasar '{recibido}' "
                           f"a un parámetro de tipo '{esperado}'", node.children[i - 1])
        return simbolo.type

def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
