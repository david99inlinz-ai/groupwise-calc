import random
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from groupwise import CalculationError, evaluate, format_result


class GroupwiseTests(unittest.TestCase):
    def test_requested_examples(self):
        for expression, expected in [
            ("1,000 + max(2, 3)", "1003"),
            ("1,000.25 * 2", "2000.5"),
            ("1,234,567", "1234567"),
            ("max(1,234)", "234"),
            ("max((1,234), 2)", "1234"),
        ]:
            with self.subTest(expression=expression):
                self.assertEqual(format_result(evaluate(expression)), expected)

    def test_exact_decimal_and_fraction(self):
        for expr, value, display in [
            ("0.1+0.2", Fraction(3,10), "0.3"),
            (" -1 / 8 ", Fraction(-1,8), "-0.125"),
            ("1/3 + 1/6", Fraction(1,2), "0.5"),
            ("-2/6", Fraction(-1,3), "-1/3"),
            ("0.000 - .0", Fraction(0), "0"),
            ("90,071,992,547,409,931 + 0.01", Fraction(9007199254740993101,100), "90071992547409931.01"),
        ]:
            with self.subTest(expr=expr):
                actual=evaluate(expr)
                self.assertEqual(actual, value)
                self.assertEqual(format_result(actual), display)

    def test_operators_functions_and_scope(self):
        cases={"1 - 2 - 3":-4, "12 / 2 / 3":2, "2+3*4":14, "2*(3+4)":14,
               "-(-2)*+3":6, "abs(-.50)":Fraction(1,2), "min(7, -2,3)":-2,
               "sum((2,345), 6, max(7,8))":2359, "max(1,000+2)":2,
               "max((1,000+2), 3)":1002, "max(1,234,567)":567,
               "(1,234 + min(1,234))":1235}
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(evaluate(expression), expected)

    def test_rejects_malformed_grouping_and_syntax(self):
        for expr in ["1.2,345 * 2", "12,34", "1234,567", "1,23,456", "1,0000",
                     "1, 000", "1,,000", "1,000.2,345", "1.", "2 3", "1e3",
                     "max()", "min(1,)", "sum(,2)", "abs(1,2)", "max((12,34), 3)",
                     "(1+2", "1+2)", "7//2", "2(3)", "unknown(1)", "min", "", "2/(2-2)"]:
            with self.subTest(expr=expr), self.assertRaises(CalculationError):
                evaluate(expr)

    def test_limits_fail_explicitly(self):
        for expr in ["1"*257, "("*65+"1"+")"*65, " "*16385, "*".join(["9"*200]*7)]:
            with self.subTest(length=len(expr)), self.assertRaises(CalculationError):
                evaluate(expr)
        self.assertEqual(evaluate("("*64+"1"+")"*64), 1)

    def test_randomized_fraction_oracle(self):
        rng=random.Random(20123)
        for _ in range(250):
            a,b,c=[rng.randrange(-1000000,1000000) for _ in range(3)]
            divisor=rng.randrange(1,9999)
            expr=f"({a:,} + min(({b:,}), ({c:,}))) / ({divisor:,})"
            expected=Fraction(a+min(b,c),divisor)
            self.assertEqual(evaluate(expr),expected)
            self.assertEqual(Fraction(format_result(expected)),expected)

    def test_cli_argument_stdin_help_and_failures(self):
        cli=[sys.executable,"-B",str(Path(__file__).with_name("groupwise.py"))]
        def run(args, stdin=""):
            return subprocess.run([*cli,*args],input=stdin,text=True,capture_output=True)
        result=run(["-3/2"])
        self.assertEqual((result.returncode,result.stdout.strip()),(0,"-1.5"))
        for args in ([],["-"]):
            result=run(args,"1,000 +\nmax(2, 3)\n")
            self.assertEqual((result.returncode,result.stdout.strip()),(0,"1003"))
        self.assertIn("Usage",run(["--help"]).stdout)
        for args in (["1.2,345"],["1","2"],["5/0"]):
            failed=run(args)
            self.assertEqual(failed.returncode,2)
            self.assertEqual(failed.stdout,"")
            self.assertIn("error:",failed.stderr)


if __name__=="__main__":
    unittest.main()
