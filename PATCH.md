# Ardia calculator patch

[Issue 20123](https://github.com/ardia-browser/ardia/issues/20123) describes misplaced separators being silently removed. [Issue 20124](https://github.com/ardia-browser/ardia/issues/20124) describes a grouped operand failing when an unrelated function is present. The control is [calc.rs at f68ecd43](https://github.com/ardia-browser/ardia/blob/f68ecd437de37a06cb8f31d5c0d23122f83741c7/crates/omnibox/src/calc.rs). Both cases were reproduced by calling the Rust module directly with invented text.

| Expression | Original display | After patch |
| --- | --- | --- |
| `1.2,345 * 2` | 2.469 | no result |
| `2.3,456 m to cm` | 234.56 cm | no result |
| `1000,000 + 1` | 1000001 | no result |
| `1,000 + max(2, 3)` | no result | 1003 |
| `1,000.25 * 2` | 2000.5 | 2000.5 |
| `max(1,234)` | 234 | 234 |
| `max((1,234),2)` | no result | 1234 |

The tokenizer tracks whether the current parentheses enclose an argument list. Only the integer part of a number outside that immediate argument list can consume groups of three digits. A comma after a fraction or an exponent cannot join digits into that number. A comma directly between function arguments remains a delimiter. Ordinary nested parentheses explicitly allow grouped operands.

## Reproduce with a clean checkout

Use Git and Rust 1.95 with a clean checkout of the [pinned commit](https://github.com/ardia-browser/ardia/tree/f68ecd437de37a06cb8f31d5c0d23122f83741c7). The following POSIX shell commands run from its root. Set `PATCH` to the absolute path of the included [ardia-calc.patch](ardia-calc.patch).

```sh
git rev-parse HEAD
git apply --check "$PATCH"
git apply "$PATCH"
rustc --edition 2024 --test -D warnings crates/omnibox/src/calc.rs -o calculator-tests
./calculator-tests --test-threads=1
git apply --reverse --check "$PATCH"
```

To restore the source before any other changes, use `git apply --reverse "$PATCH"`. The patch touches one file and includes three test groups. The original code failed all three groups. The patched module passed all nine tests including the six original groups. Applying and reverting the patch reproduced the original source bytes.

The standalone Python calculator also has its own tests. Both implementations agreed with reference values on 3,000 integer or exactly representable decimal arithmetic examples and rejected 2,000 syntactically malformed inputs. This comparison covered their shared grammar. Rust retains Ardia's original floating-point arithmetic, display rounding and unit conversions. The independent Python tool uses rational arithmetic and has a smaller grammar. No graphical browser, search service or full application build was used.

## Attribution

Ardia's [NOTICE](https://github.com/ardia-browser/ardia/blob/f68ecd437de37a06cb8f31d5c0d23122f83741c7/NOTICE), [workspace license](https://github.com/ardia-browser/ardia/blob/f68ecd437de37a06cb8f31d5c0d23122f83741c7/Cargo.toml#L57) and [module manifest](https://github.com/ardia-browser/ardia/blob/f68ecd437de37a06cb8f31d5c0d23122f83741c7/crates/omnibox/Cargo.toml#L5) distinguish the standalone source from the bundled application. The patch includes attribution and a change notice. See [NOTICE](NOTICE) and the [Apache 2.0 license](LICENSE).
