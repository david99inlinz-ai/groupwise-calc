import re
import sys
from fractions import Fraction
from typing import NoReturn

MAX_CHARS = 16384
MAX_LITERAL_DIGITS = 256
MAX_BITS = 4096
MAX_DEPTH = 64

PLAIN = re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
GROUPED = re.compile(r"(?:(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?|\.[0-9]+)")
NAME = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]*")


class CalculationError(ValueError):
    pass


def bounded(value):
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
        raise CalculationError(f"result exceeds the {MAX_BITS}-bit arithmetic limit")
    return value


class _Parser:
    def __init__(self, source):
        self.source = source
        self.pos = 0

    def peek(self):
        while self.pos < len(self.source) and self.source[self.pos].isspace():
            self.pos += 1
        return self.source[self.pos:self.pos+1]

    def fail(self, message) -> NoReturn:
        raise CalculationError(f"{message} at character {self.pos+1}")

    def consume(self, char):
        if self.peek() == char:
            self.pos += 1
            return True
        return False

    def expression(self, grouping, depth):
        result = self.term(grouping, depth)
        while self.peek() in ("+", "-"):
            op = self.source[self.pos]
            self.pos += 1
            other = self.term(grouping, depth)
            result = bounded(result + other if op == "+" else result - other)
        return result

    def term(self, grouping, depth):
        result = self.signed(grouping, depth)
        while self.peek() in ("*", "/"):
            op = self.source[self.pos]
            self.pos += 1
            other = self.signed(grouping, depth)
            if op == "/" and not other:
                self.fail("division by zero")
            result = bounded(result * other if op == "*" else result / other)
        return result

    def signed(self, grouping, depth):
        negative = False
        while self.peek() in ("+", "-"):
            if self.source[self.pos] == "-":
                negative = not negative
            self.pos += 1
        result = self.atom(grouping, depth)
        return -result if negative else result

    def atom(self, grouping, depth):
        if depth > MAX_DEPTH:
            self.fail("nesting limit exceeded")
        if self.consume("("):
            result = self.expression(True, depth+1)
            if not self.consume(")"):
                self.fail("expected closing parenthesis")
            return result
        match = NAME.match(self.source, self.pos)
        if match:
            name = match.group()
            self.pos = match.end()
            if name not in ("min", "max", "abs", "sum"):
                self.fail(f"unknown function {name!r}")
            if not self.consume("("):
                self.fail("expected opening parenthesis after function name")
            return self.call(name, depth+1)
        match = (GROUPED if grouping else PLAIN).match(self.source, self.pos)
        if not match:
            self.fail("expected a number, a function call or '('")
        token = match.group()
        digits = token.replace(",", "").replace(".", "")
        if len(digits) > MAX_LITERAL_DIGITS:
            self.fail("numeric literal is too long")
        self.pos = match.end()
        places = len(token.partition(".")[2])
        return Fraction(int(digits), 10**places)

    def call(self, name, depth):
        result = self.expression(False, depth)
        while self.consume(","):
            if name == "abs":
                self.fail("abs takes exactly one argument")
            other = self.expression(False, depth)
            if name == "sum":
                result = bounded(result + other)
            elif name == "min":
                result = min(result, other)
            else:
                result = max(result, other)
        if not self.consume(")"):
            self.fail("expected ',' or ')' in argument list")
        return abs(result) if name == "abs" else result


def evaluate(expression: str) -> Fraction:
    if not isinstance(expression, str):
        raise CalculationError("expression must be text")
    if len(expression) > MAX_CHARS:
        raise CalculationError(f"expression exceeds {MAX_CHARS} characters")
    parser = _Parser(expression)
    result = parser.expression(True, 0)
    if parser.peek():
        parser.fail(f"unexpected {parser.source[parser.pos]!r}")
    return result


def format_result(value: Fraction) -> str:
    bounded(value)
    n, d = value.numerator, value.denominator
    if d == 1:
        return str(n)
    twos = (d & -d).bit_length() - 1
    tail = d >> twos
    fives = 0
    while tail % 5 == 0:
        tail //= 5
        fives += 1
    if tail != 1:
        return f"{n}/{d}"
    places = max(twos, fives)
    scaled = abs(n) * 2**(places-twos) * 5**(places-fives)
    digits = str(scaled).zfill(places+1)
    return ("-" if n < 0 else "") + digits[:-places] + "." + digits[-places:]


HELP = """Usage: python groupwise.py [EXPRESSION]
       python groupwise.py -     (read one expression from standard input)

Supports decimal numbers, grouping commas, + - * /, parentheses,
and min, max, abs and sum. In a function's argument list commas separate
arguments. Use an extra pair of parentheses to group digits inside a call.
"""


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args in (["--help"], ["-h"]):
        print(HELP, end="")
        return 0
    if len(args) > 1:
        print("error: quote one expression or provide it on stdin", file=sys.stderr)
        return 2
    try:
        expression = sys.stdin.read(MAX_CHARS+1) if not args or args == ["-"] else args[0]
        print(format_result(evaluate(expression)))
    except (CalculationError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
