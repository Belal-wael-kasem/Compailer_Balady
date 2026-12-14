from errors import BaladyError
from ast_nodes import *


class ReturnSignal(Exception):
    """Used to jump out of a function when 'rag3' runs."""
    def __init__(self, value):
        self.value = value


class Environment:
    """Runtime variables. 'parent' links to the outer scope."""
    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent

    def define(self, name, value):
        self.vars[name] = value

    def lookup_env(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env
            env = env.parent
        return None

    def get(self, name):
        return self.lookup_env(name).vars[name]

    def set(self, name, value):
        self.lookup_env(name).vars[name] = value


class Function:
    def __init__(self, node, env):
        self.node, self.env = node, env          # env = where it was defined (closures)


def show(value):
    """How values are printed."""
    if value is True:  return "aywa"
    if value is False: return "la"
    return str(value)


class Interpreter:
    def __init__(self, source="", out=print):
        self.source, self.out = source, out
        self.globals = Environment()

    def error(self, node, msg):
        return BaladyError("Runtime", msg, node.line, node.col, self.source)

    def run(self, program):
        try:
            for stmt in program.body:
                self.visit(stmt, self.globals)
        except RecursionError:
            raise BaladyError("Runtime", "too many nested calls (infinite recursion?)",
                              1, 1, self.source)

    def visit(self, node, env):
        return getattr(self, "visit_" + type(node).__name__)(node, env)

    def exec_block(self, stmts, env):
        for s in stmts:
            self.visit(s, env)

    # ---- expressions ----
    def visit_Num(self, n, env):  return n.value
    def visit_Str(self, n, env):  return n.value
    def visit_Bool(self, n, env): return n.value
    def visit_Var(self, n, env):  return env.get(n.name)

    def visit_Unary(self, n, env):
        v = self.visit(n.operand, env)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise self.error(n, "cannot use '-' on a non-number")
        return -v

    def visit_BinOp(self, n, env):
        l, r = self.visit(n.left, env), self.visit(n.right, env)
        op = n.op
        if op == "==": return l == r
        if op == "!=": return l != r
        if op == "+" and isinstance(l, str) and isinstance(r, str):
            return l + r
        for v in (l, r):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise self.error(n, f"'{op}' needs numbers (got {show(l)} and {show(r)})")
        if op == "+": return l + r
        if op == "-": return l - r
        if op == "*": return l * r
        if op in ("/", "%"):
            if r == 0:
                raise self.error(n, "division by zero")
            if op == "%": return l % r
            res = l / r
            return int(res) if res.is_integer() else res
        if op == "<":  return l < r
        if op == ">":  return l > r
        if op == "<=": return l <= r
        if op == ">=": return l >= r

    def visit_Call(self, n, env):
        func = env.get(n.name)
        args = [self.visit(a, env) for a in n.args]
        call_env = Environment(func.env)
        for param, value in zip(func.node.params, args):
            call_env.define(param, value)
        try:
            self.exec_block(func.node.body, call_env)
        except ReturnSignal as r:
            return r.value
        return None                                # function ended without rag3

    # ---- statements ----
    def visit_Let(self, n, env):    env.define(n.name, self.visit(n.value, env))
    def visit_Assign(self, n, env): env.set(n.name, self.visit(n.value, env))
    def visit_Print(self, n, env):  self.out(show(self.visit(n.value, env)))
    def visit_Return(self, n, env): raise ReturnSignal(self.visit(n.value, env))
    def visit_FuncDef(self, n, env): env.define(n.name, Function(n, env))

    def visit_If(self, n, env):
        if self.visit(n.cond, env):
            self.exec_block(n.then_body, Environment(env))
        elif n.else_body is not None:
            self.exec_block(n.else_body, Environment(env))

    def visit_While(self, n, env):
        while self.visit(n.cond, env):
            self.exec_block(n.body, Environment(env))
