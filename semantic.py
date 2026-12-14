from errors import BaladyError
from ast_nodes import *

# Static types: 'number', 'string', 'bool', or 'unknown'
# ('unknown' = we can't tell before running, e.g. a function parameter or a call result.
#  'unknown' is accepted everywhere, so we never block a valid program.)


class SymbolTable:
    """A stack of scopes. Each scope maps name -> info dict."""
    def __init__(self):
        self.scopes = [{}]

    def push(self):
        self.scopes.append({})

    def pop(self):
        self.scopes.pop()

    def declare(self, name, info):
        self.scopes[-1][name] = info

    def in_current_scope(self, name):
        return name in self.scopes[-1]

    def lookup(self, name):
        for scope in reversed(self.scopes):       # innermost scope first
            if name in scope:
                return scope[name]
        return None


class SemanticAnalyzer:
    def __init__(self, source=""):
        self.source = source
        self.symbols = SymbolTable()
        self.function_depth = 0

    def error(self, node, msg):
        return BaladyError("Semantic", msg, node.line, node.col, self.source)

    def analyze(self, program):
        for stmt in program.body:
            self.visit(stmt)
        return self.symbols

    def visit(self, node):
        return getattr(self, "visit_" + type(node).__name__)(node)

    # ---- expressions: each returns the node's static type ----
    def visit_Num(self, n):  return "number"
    def visit_Str(self, n):  return "string"
    def visit_Bool(self, n): return "bool"

    def visit_Var(self, n):
        info = self.symbols.lookup(n.name)
        if info is None:
            raise self.error(n, f"undefined variable '{n.name}'")
        if info["kind"] == "func":
            raise self.error(n, f"'{n.name}' is a function, call it like {n.name}(...)")
        return info["type"]

    def visit_Unary(self, n):
        t = self.visit(n.operand)
        if t not in ("number", "unknown"):
            raise self.error(n, f"cannot use '-' on a {t}")
        return "number"

    def visit_BinOp(self, n):
        lt, rt = self.visit(n.left), self.visit(n.right)
        known = "unknown" in (lt, rt)
        if n.op == "+":
            if known: return "unknown" if lt != rt or lt == "unknown" else lt
            if lt == rt and lt in ("number", "string"): return lt
            raise self.error(n, f"cannot add {lt} and {rt}")
        if n.op in ("-", "*", "/", "%"):
            for t in (lt, rt):
                if t not in ("number", "unknown"):
                    raise self.error(n, f"'{n.op}' needs numbers, but got {lt} and {rt}")
            return "number"
        if n.op in ("<", ">", "<=", ">="):
            for t in (lt, rt):
                if t not in ("number", "unknown"):
                    raise self.error(n, f"'{n.op}' needs numbers, but got {lt} and {rt}")
            return "bool"
        # == and !=
        if not known and lt != rt:
            raise self.error(n, f"cannot compare {lt} with {rt}")
        return "bool"

    def visit_Call(self, n):
        info = self.symbols.lookup(n.name)
        if info is None:
            raise self.error(n, f"undefined function '{n.name}'")
        if info["kind"] != "func":
            raise self.error(n, f"'{n.name}' is a variable, not a function")
        if len(n.args) != len(info["params"]):
            raise self.error(n, f"'{n.name}' expects {len(info['params'])} argument(s) "
                                f"but got {len(n.args)}")
        for arg in n.args:
            self.visit(arg)
        return "unknown"

    # ---- statements ----
    def visit_Let(self, n):
        t = self.visit(n.value)                    # check the value BEFORE declaring
        if self.symbols.in_current_scope(n.name):
            raise self.error(n, f"'{n.name}' is already declared in this scope")
        self.symbols.declare(n.name, {"kind": "var", "type": t})

    def visit_Assign(self, n):
        info = self.symbols.lookup(n.name)
        if info is None:
            raise self.error(n, f"undefined variable '{n.name}' (declare it with 'yalla' first)")
        if info["kind"] == "func":
            raise self.error(n, f"cannot assign to function '{n.name}'")
        t = self.visit(n.value)
        old = info["type"]
        if old != "unknown" and t != "unknown" and old != t:
            raise self.error(n, f"type mismatch: '{n.name}' is a {old}, cannot assign a {t}")
        if old == "unknown":
            info["type"] = t

    def visit_Print(self, n):
        self.visit(n.value)

    def check_condition(self, node, what):
        t = self.visit(node)
        if t not in ("bool", "unknown"):
            raise self.error(node, f"{what} condition must be true/false, but got a {t}")

    def visit_If(self, n):
        self.check_condition(n.cond, "'lawSamaht'")
        self.block(n.then_body)
        if n.else_body is not None:
            self.block(n.else_body)

    def visit_While(self, n):
        self.check_condition(n.cond, "'tool'")
        self.block(n.body)

    def block(self, stmts):
        self.symbols.push()
        for s in stmts:
            self.visit(s)
        self.symbols.pop()

    def visit_FuncDef(self, n):
        if self.symbols.in_current_scope(n.name):
            raise self.error(n, f"'{n.name}' is already declared in this scope")
        self.symbols.declare(n.name, {"kind": "func", "params": n.params})  # before body -> recursion works
        self.symbols.push()
        for p in n.params:
            self.symbols.declare(p, {"kind": "var", "type": "unknown"})
        self.function_depth += 1
        for s in n.body:
            self.visit(s)
        self.function_depth -= 1
        self.symbols.pop()

    def visit_Return(self, n):
        if self.function_depth == 0:
            raise self.error(n, "'rag3' can only be used inside a function")
        self.visit(n.value)
