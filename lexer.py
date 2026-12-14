from errors import BaladyError

# ---- Change these words to rename the language's keywords ----
KEYWORDS = {
    "yalla": "LET",    "ehky": "PRINT",  "lawSamaht": "IF", "walaa": "ELSE",
    "tool": "WHILE",   "sheel": "FUNC",  "rag3": "RETURN",
    "aywa": "TRUE",    "la": "FALSE",
}

# two-character operators first, so '==' is not read as '=' '='
TWO_CHAR = {"==": "EQ", "!=": "NEQ", "<=": "LTE", ">=": "GTE"}
ONE_CHAR = {"+": "PLUS", "-": "MINUS", "*": "MUL", "/": "DIV", "%": "MOD",
            "<": "LT", ">": "GT", "=": "ASSIGN", "(": "LPAREN", ")": "RPAREN",
            "{": "LBRACE", "}": "RBRACE", ",": "COMMA"}


class Token:
    def __init__(self, type, value, line, col):
        self.type, self.value, self.line, self.col = type, value, line, col

    def __repr__(self):
        return f"Token({self.type}, {self.value!r})"


class Lexer:
    def __init__(self, source):
        self.src = source
        self.i, self.line, self.col = 0, 1, 1

    def peek(self, offset=0):
        j = self.i + offset
        return self.src[j] if j < len(self.src) else ""

    def advance(self):
        ch = self.src[self.i]
        self.i += 1
        if ch == "\n":
            self.line, self.col = self.line + 1, 1
        else:
            self.col += 1
        return ch

    def error(self, msg, line, col):
        return BaladyError("Lexical", msg, line, col, self.src)

    def tokenize(self):
        tokens = []
        while self.peek():
            ch = self.peek()
            line, col = self.line, self.col

            if ch in " \t\r\n":                      # whitespace
                self.advance()
            elif ch == "#":                          # comment until end of line
                while self.peek() and self.peek() != "\n":
                    self.advance()
            elif ch.isdigit():                       # numbers: 12 or 3.14
                num = ""
                while self.peek().isdigit() or (self.peek() == "." and "." not in num):
                    num += self.advance()
                tokens.append(Token("NUMBER", float(num) if "." in num else int(num), line, col))
            elif ch.isalpha() or ch == "_":          # identifiers / keywords
                word = ""
                while self.peek().isalnum() or self.peek() == "_":
                    word += self.advance()
                tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line, col))
            elif ch == '"':                          # strings
                self.advance()
                text = ""
                while self.peek() != '"':
                    if not self.peek() or self.peek() == "\n":
                        raise self.error("string was never closed", line, col)
                    text += self.advance()
                self.advance()
                tokens.append(Token("STRING", text, line, col))
            elif ch + self.peek(1) in TWO_CHAR:
                op = self.advance() + self.advance()
                tokens.append(Token(TWO_CHAR[op], op, line, col))
            elif ch in ONE_CHAR:
                tokens.append(Token(ONE_CHAR[ch], self.advance(), line, col))
            else:
                raise self.error(f"illegal character '{ch}'", line, col)

        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens


def print_tokens(tokens):
    """The --tokens flag (our bonus feature)."""
    print(f"{'LINE':<6}{'COL':<6}{'TYPE':<10}VALUE")
    for t in tokens:
        print(f"{t.line:<6}{t.col:<6}{t.type:<10}{t.value!r}")
