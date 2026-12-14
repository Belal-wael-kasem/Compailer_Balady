from errors import BaladyError
from ast_nodes import *

COMPARE = {"EQ": "==", "NEQ": "!=", "LT": "<", "GT": ">", "LTE": "<=", "GTE": ">="}


class Parser:
    """Recursive descent: one method per grammar rule.

    program    : statement* EOF
    statement  : let | print | if | while | func | return | assign | expr
    let        : LET IDENT '=' comparison
    assign     : IDENT '=' comparison
    print      : PRINT comparison
    if         : IF comparison block (ELSE block)?
    while      : WHILE comparison block
    func       : FUNC IDENT '(' params? ')' block
    return     : RETURN comparison
    block      : '{' statement* '}'
    comparison : expr (('=='|'!='|'<'|'>'|'<='|'>=') expr)?
    expr       : term (('+'|'-') term)*
    term       : unary (('*'|'/'|'%') unary)*
    unary      : '-' unary | call
    call       : atom ('(' args? ')')?
    atom       : NUMBER | STRING | TRUE | FALSE | IDENT | '(' comparison ')'
    """

    def __init__(self, tokens, source=""):
        self.tokens, self.pos, self.source = tokens, 0, source

    # ---- helpers ----
    @property
    def cur(self):
        return self.tokens[self.pos]

    def at(self, *types):
        return self.cur.type in types

    def eat(self, type, what=None):
        tok = self.cur
        if tok.type != type:
            found = "end of file" if tok.type == "EOF" else f"'{tok.value}'"
            raise BaladyError("Syntax", f"expected {what or type} but found {found}",
                              tok.line, tok.col, self.source)
        self.pos += 1
        return tok

    # ---- statements ----
    def parse(self):
        body = []
        while not self.at("EOF"):
            body.append(self.statement())
        return Program(body)

    def block(self):
        self.eat("LBRACE", "'{'")
        body = []
        while not self.at("RBRACE", "EOF"):
            body.append(self.statement())
        self.eat("RBRACE", "'}'")
        return body

    def statement(self):
        t = self.cur
        if t.type == "LET":
            self.pos += 1
            name = self.eat("IDENT", "a variable name").value
            self.eat("ASSIGN", "'='")
            return Let(name, self.comparison(), t.line, t.col)
        if t.type == "PRINT":
            self.pos += 1
            return Print(self.comparison(), t.line, t.col)
        if t.type == "IF":
            self.pos += 1
            cond = self.comparison()
            then_body = self.block()
            else_body = None
            if self.at("ELSE"):
                self.pos += 1
                else_body = self.block()
            return If(cond, then_body, else_body, t.line, t.col)
        if t.type == "WHILE":
            self.pos += 1
            cond = self.comparison()
            return While(cond, self.block(), t.line, t.col)
        if t.type == "FUNC":
            self.pos += 1
            name = self.eat("IDENT", "a function name").value
            self.eat("LPAREN", "'('")
            params = []
            if not self.at("RPAREN"):
                params.append(self.eat("IDENT", "a parameter name").value)
                while self.at("COMMA"):
                    self.pos += 1
                    params.append(self.eat("IDENT", "a parameter name").value)
            self.eat("RPAREN", "')'")
            return FuncDef(name, params, self.block(), t.line, t.col)
        if t.type == "RETURN":
            self.pos += 1
            return Return(self.comparison(), t.line, t.col)
        if t.type == "IDENT" and self.tokens[self.pos + 1].type == "ASSIGN":
            self.pos += 2
            return Assign(t.value, self.comparison(), t.line, t.col)
        return self.comparison()          # expression statement, e.g. a function call

    # ---- expressions (precedence: lowest at the top) ----
    def comparison(self):
        left = self.expr()
        if self.at(*COMPARE):
            op = self.cur
            self.pos += 1
            return BinOp(COMPARE[op.type], left, self.expr(), op.line, op.col)
        return left

    def expr(self):
        left = self.term()
        while self.at("PLUS", "MINUS"):
            op = self.cur
            self.pos += 1
            left = BinOp(op.value, left, self.term(), op.line, op.col)
        return left

    def term(self):
        left = self.unary()
        while self.at("MUL", "DIV", "MOD"):
            op = self.cur
            self.pos += 1
            left = BinOp(op.value, left, self.unary(), op.line, op.col)
        return left

    def unary(self):
        if self.at("MINUS"):
            op = self.cur
            self.pos += 1
            return Unary("-", self.unary(), op.line, op.col)
        return self.call()

    def call(self):
        node = self.atom()
        if isinstance(node, Var) and self.at("LPAREN"):
            self.pos += 1
            args = []
            if not self.at("RPAREN"):
                args.append(self.comparison())
                while self.at("COMMA"):
                    self.pos += 1
                    args.append(self.comparison())
            self.eat("RPAREN", "')'")
            return Call(node.name, args, node.line, node.col)
        return node

    def atom(self):
        t = self.cur
        if t.type == "NUMBER":
            self.pos += 1; return Num(t.value, t.line, t.col)
        if t.type == "STRING":
            self.pos += 1; return Str(t.value, t.line, t.col)
        if t.type in ("TRUE", "FALSE"):
            self.pos += 1; return Bool(t.type == "TRUE", t.line, t.col)
        if t.type == "IDENT":
            self.pos += 1; return Var(t.value, t.line, t.col)
        if t.type == "LPAREN":
            self.pos += 1
            node = self.comparison()
            self.eat("RPAREN", "')'")
            return node
        found = "end of file" if t.type == "EOF" else f"'{t.value}'"
        raise BaladyError("Syntax", f"unexpected {found}", t.line, t.col, self.source)
