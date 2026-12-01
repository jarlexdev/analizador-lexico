"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3
(Plantilla)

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
        # TODO: Si el nombre ya está en el ámbito actual (self.scopes[-1][1]),
        #       retornar el símbolo existente (es una redeclaración).
        #       Si no, guardarlo, agregarlo a self.all_symbols (excepto las
        #       predefinidas, cuyo scope es '-') y retornar None.
        raise NotImplementedError("TODO: SymbolTable.declare")

    def lookup(self, name: str) -> Optional[Symbol]:
        """Busca desde el ámbito actual hacia el global."""
        # TODO: Recorrer self.scopes del último al primero y retornar el primer
        #       símbolo con ese nombre, o None si no existe en ningún ámbito.
        raise NotImplementedError("TODO: SymbolTable.lookup")

# ==============================================================================
# 2. REGLAS DE TIPOS
# ==============================================================================

ERROR = 'error'      # tipo de una expresión que ya generó un error (evita cascadas)
NUMERIC = ('int', 'float')

# TODO: Implementar las reglas del punto 2.4 del enunciado, por ejemplo:
# def assignable(target, value) -> bool:     (¿se puede guardar 'value' en 'target'?)
# def binary_result(op, left, right) -> str: (tipo resultante o ERROR)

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
            raise NotImplementedError(f"TODO: visit_{node.kind}")
        return method(node)

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)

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

    # TODO: Implementar los demás visit_... Recomendaciones:
    #   - visit_Funcion: registrar la función ANTES de visitar el cuerpo (recursión),
    #     abrir su ámbito, declarar los parámetros y visitar las sentencias del cuerpo.
    #   - visit_Bloque y visit_For: abrir un ámbito nuevo y cerrarlo al terminar.
    #   - visit_Identificador / visit_Asignacion / visit_Llamada: usar self.table.lookup().
    #   - visit_Return: comparar contra self.current_function.
    #   - Una llamada a función void solo es válida como sentencia (SentenciaExpresion).


def format_table(table: SymbolTable) -> str:
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
