class BaladyError(Exception):
    """One error class for every phase. 'phase' says who found it."""
    def __init__(self, phase, message, line, col, source=""):
        self.phase, self.message = phase, message
        self.line, self.col, self.source = line, col, source

    def __str__(self):
        text = f"{self.phase} Error at line {self.line}, col {self.col}: {self.message}"
        lines = self.source.split("\n")
        if 1 <= self.line <= len(lines):
            text += f"\n    {lines[self.line - 1]}\n    {' ' * (self.col - 1)}^"
        return text
