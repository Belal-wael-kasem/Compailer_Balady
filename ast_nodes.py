from dataclasses import dataclass, fields
from typing import Any, List, Optional

# Every node remembers line/col so later phases can point errors at the source.

@dataclass
class Num:      value: Any; line: int; col: int
@dataclass
class Str:      value: str; line: int; col: int
@dataclass
class Bool:     value: bool; line: int; col: int
@dataclass
class Var:      name: str; line: int; col: int
@dataclass
class BinOp:    op: str; left: Any; right: Any; line: int; col: int
@dataclass
class Unary:    op: str; operand: Any; line: int; col: int
@dataclass
class Call:     name: str; args: List[Any]; line: int; col: int

@dataclass
class Let:      name: str; value: Any; line: int; col: int
@dataclass
class Assign:   name: str; value: Any; line: int; col: int
@dataclass
class Print:    value: Any; line: int; col: int
@dataclass
class If:       cond: Any; then_body: List[Any]; else_body: Optional[List[Any]]; line: int; col: int
@dataclass
class While:    cond: Any; body: List[Any]; line: int; col: int
@dataclass
class FuncDef:  name: str; params: List[str]; body: List[Any]; line: int; col: int
@dataclass
class Return:   value: Any; line: int; col: int
@dataclass
class Program:  body: List[Any]; line: int = 1; col: int = 1


def print_ast(node, indent=0):
    """The --ast flag (our bonus feature): draws the tree."""
    pad = "  " * indent
    if isinstance(node, list):
        for item in node:
            print_ast(item, indent)
    elif hasattr(node, "__dataclass_fields__"):
        simple = [f"{f.name}={getattr(node, f.name)!r}" for f in fields(node)
                  if f.name not in ("line", "col")
                  and not hasattr(getattr(node, f.name), "__dataclass_fields__")
                  and not isinstance(getattr(node, f.name), list)]
        print(f"{pad}{type(node).__name__}({', '.join(simple)})")
        for f in fields(node):
            child = getattr(node, f.name)
            if isinstance(child, list) and child and f.name != "params":
                print(f"{pad}  {f.name}:")
                print_ast(child, indent + 2)
            elif hasattr(child, "__dataclass_fields__"):
                print(f"{pad}  {f.name}:")
                print_ast(child, indent + 2)
