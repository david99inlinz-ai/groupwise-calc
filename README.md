# Groupwise Calc

Evaluate one arithmetic expression with exact decimal and rational arithmetic. Grouping commas in numbers and argument separators in functions can appear in the same expression. The parser decides their meaning from the enclosing parentheses.

## Run

Python 3.11+ and the standard library are sufficient. Supply a single quoted expression or send one expression on standard input. A standalone `-` explicitly selects stdin.

```sh
python -B groupwise.py "1,000 + max(2, 3)"
# 1003
python -B groupwise.py "1,000.25 * 2"
# 2000.5
python -B groupwise.py "7 / 3"
# 7/3
python -B -m unittest -v test_groupwise
```

Standard input example:

```sh
echo "min((1,200.50), 950)" | python -B groupwise.py
# 950
```

Success prints the result to stdout and exits 0. Errors print a diagnostic to stderr and exit 2. The command also accepts `--help`.

## How commas work

| Expression | Meaning | Result |
| --- | --- | ---: |
| `1,234,567` | One grouped integer | 1234567 |
| `max(1,234)` | Arguments 1 and 234 | 234 |
| `max((1,234), 2)` | Arguments 1234 and 2 | 1234 |
| `max(1,000 + 2)` | Arguments 1 and (0 + 2) | 2 |
| `max((1,000 + 2), 3)` | Arguments 1002 and 3 | 1002 |
| `1.2,345 * 2` | Group separator after a decimal point | Error |

At the top level and inside ordinary arithmetic parentheses, a grouped number has one to three digits before the first comma and exactly three digits in every following group. Grouping is limited to the integer part and allows no embedded whitespace. The decimal separator is a period. At the direct level of a function call, **every comma is an argument separator**, regardless of adjacent whitespace. Add ordinary parentheses around a grouped literal or grouped subexpression used as an argument. A nested function starts its own argument list.

## Expressions and results

Supported operators are unary `+` and `-`, binary `+`, `-`, `*`, `/`, and parentheses. Multiplication and division take precedence over addition and subtraction. Binary operators at equal precedence associate to the left. The lowercase functions `min`, `max` and `sum` accept one or more arguments; `abs` takes exactly one. Decimal literals such as `.5`, `0.50` and signed numbers are supported. Scientific notation, implicit multiplication, variables, exponentiation and alternate decimal separators are outside this grammar.

```python
from fractions import Fraction
from groupwise import CalculationError, evaluate, format_result

assert evaluate("0.1 + 0.2") == Fraction(3, 10)
assert format_result(evaluate("10 / 6")) == "5/3"
```

`evaluate` returns a reduced `Fraction`. `format_result` emits an integer when possible, an exact terminating decimal for denominators with only factors 2 and 5, or a reduced fraction otherwise. Insignificant trailing zeros are removed. The evaluator never rounds a division to fit a display precision. Invalid syntax and division by zero raise `CalculationError`, a subclass of `ValueError`. The parser accepts up to 16,384 input characters, 256 digits per literal and 64 levels of nesting. Numerators and denominators of intermediate arithmetic results are limited to 4096 bits.

## Origin and license

Groupwise Calc is an original standalone implementation by david99inlinz-ai, built for the ordinary arithmetic use case discussed in Ardia #20123 and #20124. It uses a small grammar and Python's rational arithmetic; it includes no upstream parser code or runtime dependency. See [patch notes and upstream sources](PATCH.md) for the separate Ardia change, and [LICENSE](LICENSE) for the standalone project's license.
