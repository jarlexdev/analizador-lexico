"""
MÓDULO: intermedio.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE A)

Generador de Código Intermedio: recorre el AST decorado por la Fase 3 (cada
expresión tiene el atributo .type) y produce Código de Tres Direcciones,
representado internamente como una lista de Cuádruplos (op, arg1, arg2, result).
"""

from typing import Dict, List, NamedTuple, Optional

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Quad(NamedTuple):
    """Cuádruplo: una instrucción de código de tres direcciones."""
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None

    def __str__(self) -> str:
        op, a1, a2, r = self
        if op == '=':
            return f"{r} = {a1}"
        if op in BINARY_OPS:
            return f"{r} = {a1} {op} {a2}"
        if op == 'neg':
            return f"{r} = -{a1}"
        if op == 'itof':
            return f"{r} = (float) {a1}"
        if op == 'label':
            return f"{r}:"
        if op == 'goto':
            return f"goto {r}"
        if op == 'if_false':
            return f"if_false {a1} goto {r}"
        if op == 'param':
            return f"param {a1}"
        if op == 'call':
            return f"{r} = call {a1}, {a2}" if r else f"call {a1}, {a2}"
        if op == 'return':
            return f"return {a1}" if a1 is not None else "return"
        if op == 'func':
            return f"func {a1}({a2 or ''}):"
        return op                                   # end_func, halt


BINARY_OPS = {'+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='}
ARITHMETIC_OPS = {'+', '-', '*', '/'}
DEFAULTS = {'int': '0', 'float': '0.0', 'string': '""'}

# Envoltorios del AST de la Fase 2 que contienen un único hijo (If, While, For).
WRAPPERS = {'Condicion', 'Entonces', 'SiNo', 'Cuerpo'}


def is_temp_name(name: str) -> bool:
    """¿Tiene la forma de un temporal (t1, t2, ...)? Así lo reconoce mips.py."""
    return name[0] == 't' and name[1:].isdigit()

# ==============================================================================
# 2. GENERADOR
# ==============================================================================

class IntermediateCodeGenerator:

    def __init__(self):
        self.code: List[Quad] = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes: List[Dict[str, str]] = [{}]       # nombre fuente -> nombre en el código
        self.rename_count: Dict[str, int] = {}
        self.global_names = set()
        self.functions: Dict[str, ASTNode] = {}
        self.current_return_type: Optional[str] = None
        # Tipo de cada variable y temporal, por función ('' = código global).
        # La generación de MIPS lo necesita para elegir instrucciones de enteros o de float.
        self.current_function = ''
        self.types: Dict[str, Dict[str, str]] = {'': {}}
        self.return_types: Dict[str, str] = {}

    # ---------- utilidades ----------
    def emit(self, op, arg1=None, arg2=None, result=None):
        self.code.append(Quad(op, arg1, arg2, result))

    def new_temp(self, type_: str) -> str:
        self.temp_count += 1
        name = f"t{self.temp_count}"
        self.types[self.current_function][name] = type_
        return name

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def declare(self, name: str, type_: str) -> str:
        """Da a cada variable un nombre único cuando oculta a otra (limite -> limite.1).

        También se renombra una variable del programa que se llame como un
        temporal (t1 -> t1.1), para que no se confunda con los temporales.
        """
        visible = any(name in s for s in self.scopes) or \
            (len(self.scopes) > 1 and name in self.global_names)
        if visible or is_temp_name(name):
            self.rename_count[name] = self.rename_count.get(name, 0) + 1
            ir_name = f"{name}.{self.rename_count[name]}"
        else:
            ir_name = name
        self.scopes[-1][name] = ir_name
        self.types[self.current_function][ir_name] = type_
        return ir_name

    def resolve(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def convert(self, operand: str, from_type: str, to_type: str) -> str:
        """Inserta la conversión implícita int -> float que validó la Fase 3."""
        if from_type == 'int' and to_type == 'float':
            t = self.new_temp('float')
            self.emit('itof', operand, None, t)
            return t
        return operand

    @staticmethod
    def unwrap(node: ASTNode) -> ASTNode:
        """Condicion/Entonces/SiNo/Cuerpo envuelven un solo hijo: se devuelve ese hijo."""
        return node.children[0] if node.kind in WRAPPERS else node

    def condition(self, node: ASTNode) -> str:
        """Evalúa una condición y garantiza un operando int (0 = falso)."""
        value = self.expr(node)
        if node.type == 'float':            # la Fase 3 acepta condiciones float
            t = self.new_temp('int')
            self.emit('!=', value, '0.0', t)
            return t
        return value

    # ---------- programa ----------
    def generate(self, ast: ASTNode) -> List[Quad]:
        """
        Estructura del código generado:
          1. Código global (variables globales y sentencias fuera de funciones)
          2. call main, 0  (si existe main)  y  halt
          3. Cada función: func nombre(params): ... end_func
        """
        functions = [n for n in ast.children if n.kind == 'Funcion']
        for n in ast.children:
            if n.kind == 'Declaracion':
                self.global_names.update(v.value for v in n.children)
        for f in functions:
            self.functions[f.value] = f             # Funcion.value es solo el nombre

        for n in ast.children:
            if n.kind != 'Funcion':
                self.statement(n)
        if 'main' in self.functions:
            self.emit('call', 'main', '0')
        self.emit('halt')
        for f in functions:
            self.function(f)
        return self.code

    def function(self, node: ASTNode):
        """Funcion(nombre) -> [TipoRetorno, Parametros, Bloque]"""
        tipo_retorno, parametros, cuerpo = node.children
        nombre = node.value
        self.current_function = nombre
        self.types[nombre] = {}
        self.return_types[nombre] = tipo_retorno.value
        self.current_return_type = tipo_retorno.value

        self.scopes.append({})                      # parámetros y cuerpo comparten ámbito
        params = [self.declare(p.value, p.children[0].value) for p in parametros.children]
        self.emit('func', nombre, ", ".join(params))   # mips.py separa con ", "
        for sentencia in cuerpo.children:           # sin stmt_Bloque: no abre otro ámbito
            self.statement(sentencia)
        self.emit('end_func')
        self.scopes.pop()

        self.current_function = ''
        self.current_return_type = None

    # ---------- sentencias ----------
    def statement(self, node: ASTNode):
        method = getattr(self, f"stmt_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"Falta el método stmt_{node.kind}")
        method(node)

    def stmt_Declaracion(self, node: ASTNode):
        """Declaracion(tipo) -> [Variable(nombre) -> [inicializador?], ...]"""
        tipo = node.value
        for variable in node.children:
            if variable.children:
                init = variable.children[0]
                # Se evalúa ANTES de declarar: en 'int x = x + 1' el x de la derecha es el exterior.
                valor = self.convert(self.expr(init), init.type, tipo)
            else:
                valor = DEFAULTS[tipo]
            self.emit('=', valor, None, self.declare(variable.value, tipo))

    def stmt_SentenciaExpresion(self, node: ASTNode):
        expr = node.children[0]
        if expr.kind == 'Llamada':
            self.call(expr, want_result=False)      # el valor retornado se descarta
        else:
            self.expr(expr)

    def stmt_SentenciaVacia(self, node: ASTNode):
        pass

    def stmt_Bloque(self, node: ASTNode):
        self.scopes.append({})
        for sentencia in node.children:
            self.statement(sentencia)
        self.scopes.pop()

    def stmt_If(self, node: ASTNode):
        """
        If -> [Condicion, Entonces, SiNo?]

            if_false c goto Lelse          if_false c goto Lfin
            <entonces>                     <entonces>
            goto Lfin                    Lfin:
          Lelse:
            <sino>
          Lfin:
        """
        cond = self.condition(self.unwrap(node.children[0]))
        has_else = len(node.children) == 3
        end = self.new_label()
        else_label = self.new_label() if has_else else end
        self.emit('if_false', cond, None, else_label)
        self.statement(self.unwrap(node.children[1]))
        if has_else:
            self.emit('goto', None, None, end)
            self.emit('label', None, None, else_label)
            self.statement(self.unwrap(node.children[2]))
        self.emit('label', None, None, end)

    # ---------- EJEMPLO RESUELTO (adaptado: Condicion y Cuerpo son envoltorios) ----------
    def stmt_While(self, node: ASTNode):
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        cond = self.condition(self.unwrap(node.children[0]))
        self.emit('if_false', cond, None, end)
        self.statement(self.unwrap(node.children[1]))
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)

    def stmt_For(self, node: ASTNode):
        """
        For -> [Inicio, Condicion, Actualizacion, Cuerpo]  (las tres primeras pueden estar vacías)

            <inicio>
          Linicio:
            if_false c goto Lfin           (solo si hay condición)
            <cuerpo>
            <actualizacion>
            goto Linicio
          Lfin:
        """
        inicio, condicion, actualizacion, cuerpo = node.children
        self.scopes.append({})                      # la variable del for es local al ciclo
        for parte in inicio.children:
            if parte.kind == 'Declaracion':
                self.stmt_Declaracion(parte)
            else:
                self.expr(parte)
        start, end = self.new_label(), self.new_label()
        self.emit('label', None, None, start)
        if condicion.children:
            cond = self.condition(condicion.children[0])
            self.emit('if_false', cond, None, end)
        self.statement(self.unwrap(cuerpo))
        for parte in actualizacion.children:
            self.expr(parte)
        self.emit('goto', None, None, start)
        self.emit('label', None, None, end)
        self.scopes.pop()

    def stmt_Return(self, node: ASTNode):
        if node.children:
            expr = node.children[0]
            valor = self.convert(self.expr(expr), expr.type, self.current_return_type)
            self.emit('return', valor)
        else:
            self.emit('return')

    # ---------- expresiones: retornan el operando que tiene el resultado ----------
    def expr(self, node: ASTNode) -> str:
        kind = node.kind
        if kind in ('Entero', 'Flotante', 'Cadena'):
            return node.value                       # el literal es su propio operando
        if kind == 'Identificador':
            return self.resolve(node.value)
        if kind == 'Asignacion':
            valor_node = node.children[0]
            valor = self.convert(self.expr(valor_node), valor_node.type, node.type)
            destino = self.resolve(node.value)
            self.emit('=', valor, None, destino)
            return destino                          # permite a = b = c
        if kind == 'OpUnaria':
            operando = self.expr(node.children[0])
            t = self.new_temp(node.type)
            self.emit('neg', operando, None, t)
            return t
        if kind == 'OpBinaria':
            return self.binary(node)
        if kind == 'Llamada':
            return self.call(node, want_result=True)
        raise NotImplementedError(f"Expresión no soportada: {kind}")

    def binary(self, node: ASTNode) -> str:
        izq_node, der_node = node.children
        izq, der = self.expr(izq_node), self.expr(der_node)
        # Promoción int -> float: si alguno de los operandos es float, ambos se operan como float
        # (en las comparaciones el resultado sigue siendo int).
        if 'float' in (izq_node.type, der_node.type):
            izq = self.convert(izq, izq_node.type, 'float')
            der = self.convert(der, der_node.type, 'float')
        t = self.new_temp(node.type)
        self.emit(node.value, izq, der, t)
        return t

    def call(self, node: ASTNode, want_result: bool) -> Optional[str]:
        """Evalúa todos los argumentos luego emite los 'param' y al final el 'call'."""
        nombre = node.value
        funcion = self.functions.get(nombre)        # None para imprimir (predefinida)
        if funcion is not None:
            tipos_params = [p.children[0].value for p in funcion.children[1].children]
            tipo_retorno = funcion.children[0].value
        else:
            tipos_params = [arg.type for arg in node.children]   # sin conversiones
            tipo_retorno = 'void'

        args = [self.convert(self.expr(arg), arg.type, tipo)
                for arg, tipo in zip(node.children, tipos_params)]
        for arg in args:
            self.emit('param', arg)
        resultado = None
        if want_result and tipo_retorno != 'void':
            resultado = self.new_temp(tipo_retorno)
        self.emit('call', nombre, str(len(args)), resultado)
        return resultado


def format_code(code: List[Quad]) -> str:
    """Código de tres direcciones numerado; el cuerpo de las funciones va con sangría."""
    lines, inside = [], False
    for i, q in enumerate(code):
        if q.op == 'func':
            inside = True
        indent = "" if q.op in ('func', 'end_func', 'label') or not inside else "    "
        lines.append(f"{i:>4}: {indent}{q}")
        if q.op == 'end_func':
            inside = False
    return "\n".join(lines)


def format_quads(code: List[Quad]) -> str:
    """Tabla de cuádruplos: # | op | arg1 | arg2 | resultado."""
    rows = [(str(i), q.op, q.arg1 or "", q.arg2 or "", q.result or "") for i, q in enumerate(code)]
    headers = ("#", "op", "arg1", "arg2", "resultado")
    widths = [max([len(h)] + [len(r[c]) for r in rows]) for c, h in enumerate(headers)]
    fmt = lambda r: " | ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip()
    return "\n".join([fmt(headers), "-+-".join("-" * w for w in widths)] + [fmt(r) for r in rows])
