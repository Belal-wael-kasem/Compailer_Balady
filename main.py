import sys
from errors import BaladyError
from lexer import Lexer, print_tokens
from parser import Parser
from ast_nodes import print_ast
from semantic import SemanticAnalyzer
from interpreter import Interpreter


def main():
    args = sys.argv[1:]
    flags = [a for a in args if a.startswith("--")]
    files = [a for a in args if not a.startswith("--")]
    if len(files) != 1:
        print("Usage: python main.py program.balady [--tokens] [--ast]")
        return

    with open(files[0], encoding="utf-8") as f:
        source = f.read()

    try:
        tokens = Lexer(source).tokenize()                 # Phase 1
        if "--tokens" in flags:
            print("=== TOKENS ===")
            print_tokens(tokens)

        tree = Parser(tokens, source).parse()             # Phase 2
        if "--ast" in flags:
            print("=== AST ===")
            print_ast(tree)

        SemanticAnalyzer(source).analyze(tree)            # Phase 3

        if flags:
            print("=== OUTPUT ===")
        Interpreter(source).run(tree)                     # Phase 4
    except BaladyError as e:
        print(e)


if __name__ == "__main__":
    main()
