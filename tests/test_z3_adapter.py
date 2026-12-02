"""Проверки адаптера Z3 и интеграции с парсером и генератором VC."""

from pathlib import Path

import z3

from core.classes import (
    Attribute,
    BinaryOp,
    BoolConstant,
    BoolOp,
    Call,
    Comparison,
    Constant,
    Failed,
    Not,
    Proved,
    Quantifier,
    UnaryOp,
    Unknown,
    VC,
    Variable,
)
from core.parser import parse
from core.vc import generate
from core.z3_adapter import solve, solve_all, to_smtlib


def vc(formula, identifier="test"):
    return VC(identifier, formula, None, "Условие для тестирования")


def compare(op, left, right):
    return Comparison(op, left, right)


def assert_proved(formula, **kwargs):
    result = solve(vc(formula), **kwargs)
    assert isinstance(result.verdict, Proved), result
    return result


def test_valid_formula_and_vc_identifier():
    x = Variable("x")
    formula = compare(">", BinaryOp("+", x, Constant(1)), x)
    result = assert_proved(formula)
    assert result.vc_id == "test"


def test_counterexample_really_violates_the_formula():
    x = Variable("x")
    formula = BoolOp(
        "=>",
        [
            compare(">=", x, Constant(0)),
            compare(">", BinaryOp("-", x, Constant(1)), Constant(0)),
        ],
    )
    verdict = solve(vc(formula)).verdict
    assert isinstance(verdict, Failed)
    value = verdict.model["x"]
    assert value >= 0
    assert value - 1 <= 0


def test_boolean_constants_and_negation():
    assert_proved(Not(BoolConstant(False)))
    verdict = solve(vc(BoolConstant(False))).verdict
    assert isinstance(verdict, Failed)
    assert verdict.model == {}


def test_empty_and_is_true_empty_or_is_false():
    assert_proved(BoolOp("and", []))
    assert isinstance(solve(vc(BoolOp("or", []))).verdict, Failed)


def test_boolean_connectives():
    p = compare("==", Variable("flag"), Constant(True))
    assert_proved(BoolOp("or", [p, Not(p)]), variable_types={"flag": "bool"})
    verdict = solve(
        vc(BoolOp("and", [p, Not(p)])), variable_types={"flag": "bool"}
    ).verdict
    assert isinstance(verdict, Failed)


def test_each_numeric_comparison():
    for op, left, right in [
        ("=", 3, 3),
        ("==", 3, 3),
        ("!=", 2, 3),
        ("<", 2, 3),
        ("<=", 3, 3),
        (">", 3, 2),
        (">=", 3, 3),
    ]:
        assert_proved(compare(op, Constant(left), Constant(right)))


def test_unary_signs_and_abs():
    for number in (-10, 0, 7):
        value = Constant(number)
        assert_proved(compare("==", UnaryOp("+", value), value))
        assert_proved(compare("==", UnaryOp("-", value), Constant(-number)))
        assert_proved(
            compare("==", Call(Variable("abs"), [value]), Constant(abs(number)))
        )


def test_floor_division_and_remainder_match_python():
    # Эталон - встроенная арифметика Python, включая отрицательные делители.
    for left in range(-7, 8):
        for right in (-3, -2, -1, 1, 2, 3):
            for op, expected in (("//", left // right), ("%", left % right)):
                assert_proved(
                    compare(
                        "==",
                        BinaryOp(op, Constant(left), Constant(right)),
                        Constant(expected),
                    )
                )


def test_symbolic_negative_divisor():
    a, b = (Variable("a"), Variable("b"))
    bounds = BoolOp(
        "and", [compare("==", a, Constant(5)), compare("==", b, Constant(-2))]
    )
    quotient = compare("==", BinaryOp("//", a, b), Constant(-3))
    remainder = compare("==", BinaryOp("%", a, b), Constant(-1))
    assert_proved(BoolOp("=>", [bounds, BoolOp("and", [quotient, remainder])]))


def test_true_division_of_integers_is_rational():
    half = BinaryOp("/", Constant(1), Constant(2))
    assert_proved(compare("==", half, Constant(0.5)))


def test_rational_model_is_not_rounded():
    third = BinaryOp("/", Constant(1), Constant(3))
    formula = compare("!=", Variable("x"), third)
    verdict = solve(vc(formula), variable_types={"x": "real"}).verdict
    assert isinstance(verdict, Failed)
    assert verdict.model["x"] == "1/3"


def test_default_int_and_explicit_real_have_different_meanings():
    x = Variable("x")
    twice = BinaryOp("*", Constant(2), x)
    formula = compare("!=", twice, Constant(1))
    assert_proved(formula)
    verdict = solve(vc(formula), default_type="real").verdict
    assert isinstance(verdict, Failed)
    assert verdict.model["x"] == "1/2"


def test_nonlinear_arithmetic():
    x = Variable("x")
    assert_proved(compare(">=", BinaryOp("*", x, x), Constant(0)), default_type="real")


def test_boolean_model():
    formula = compare("==", Variable("flag"), Constant(True))
    verdict = solve(vc(formula), variable_types={"flag": "bool"}).verdict
    assert isinstance(verdict, Failed)
    assert verdict.model["flag"] is False


def test_bool_is_not_silently_interpreted_as_an_int():
    formula = compare("==", Variable("flag"), Constant(True))
    assert isinstance(solve(vc(formula)).verdict, Unknown)


def test_forall_and_exists():
    x, y = (Variable("x"), Variable("y"))
    formula = Quantifier(
        "forall", ["x"], Quantifier("exists", ["y"], compare(">", y, x))
    )
    assert_proved(formula)


def test_bound_variable_does_not_replace_free_variable():
    x = Variable("x")
    formula = BoolOp(
        "and",
        [
            compare("!=", x, Constant(0)),
            Quantifier("forall", ["x"], compare("==", x, x)),
        ],
    )
    verdict = solve(vc(formula)).verdict
    assert isinstance(verdict, Failed)
    assert verdict.model == {"x": 0}


def test_nested_quantifier_shadowing():
    x = Variable("x")
    inner = Quantifier("exists", ["x"], compare("==", x, Constant(0)))
    outer = Quantifier("forall", ["x"], inner)
    assert_proved(outer)


def test_division_by_zero_does_not_produce_a_proof():
    for op in ("/", "//", "%"):
        expression = BinaryOp(op, Constant(1), Constant(0))
        formula = compare("==", expression, expression)
        assert isinstance(solve(vc(formula)).verdict, Unknown)


def test_symbolic_division_requires_nonzero_guard():
    x = Variable("x")
    formula = compare("==", BinaryOp("/", x, x), Constant(1))
    assert isinstance(solve(vc(formula)).verdict, Unknown)
    guarded = BoolOp("=>", [compare("!=", x, Constant(0)), formula])
    assert_proved(guarded)


def test_short_circuit_can_make_division_unreachable():
    undefined = compare("==", BinaryOp("/", Constant(1), Constant(0)), Constant(0))
    assert_proved(BoolOp("or", [BoolConstant(True), undefined]))
    assert_proved(BoolOp("=>", [BoolConstant(False), undefined]))


def test_unknown_functions_and_attributes():
    for expression in (
        Call(Variable("mystery"), [Constant(1)]),
        Attribute(Variable("object"), "field"),
    ):
        verdict = solve(vc(compare("==", expression, Constant(1)))).verdict
        assert isinstance(verdict, Unknown)
        assert verdict.reason


def test_unknown_operators_and_invalid_settings():
    formulas = [BinaryOp("**", Constant(2), Constant(3)), UnaryOp("~", Constant(2))]
    for expression in formulas:
        result = solve(vc(compare("==", expression, Constant(1))))
        assert isinstance(result.verdict, Unknown)
    for formula in [
        BoolOp("xor", []),
        BoolOp("=>", []),
        Quantifier("unique", ["x"], BoolConstant(True)),
        compare("approximately", Constant(1), Constant(1)),
    ]:
        assert isinstance(solve(vc(formula)).verdict, Unknown)
    for timeout in (0, -1, True, "5000"):
        result = solve(vc(BoolConstant(True)), timeout_ms=timeout)
        assert isinstance(result.verdict, Unknown)
    assert isinstance(
        solve(vc(BoolConstant(True)), default_type="complex").verdict, Unknown
    )


def test_unknown_from_solver_and_timeout_forwarding(monkeypatch):
    # Проверяем обработку unknown независимо от скорости компьютера.
    settings = []

    class FakeSolver:

        def set(self, **kwargs):
            settings.append(kwargs)

        def add(self, formula):
            pass

        def check(self):
            return z3.unknown

        def reason_unknown(self):
            return "timeout"

    monkeypatch.setattr(z3, "Solver", FakeSolver)
    result = solve(vc(BoolConstant(True)), timeout_ms=17)
    assert settings == [{"timeout": 17}]
    assert isinstance(result.verdict, Unknown)
    assert result.verdict.reason == "timeout"


def test_smtlib_roundtrip():
    x = Variable("x")
    increasing = compare(">", BinaryOp("+", x, Constant(1)), x)
    for formula, expected in [
        (BoolConstant(True), z3.unsat),
        (BoolConstant(False), z3.sat),
        (increasing, z3.unsat),
        (compare(">", x, Constant(0)), z3.sat),
        (Quantifier("forall", ["x"], increasing), z3.unsat),
    ]:
        text = to_smtlib(vc(formula))
        solver = z3.Solver()
        solver.from_string(text)
        assert solver.check() == expected


def test_solve_all_preserves_order_and_does_not_leak_constraints():
    results = solve_all(
        [
            vc(BoolConstant(True), "first"),
            vc(BoolConstant(False), "second"),
            vc(BoolConstant(True), "third"),
        ]
    )
    assert [r.vc_id for r in results] == ["first", "second", "third"]
    assert [type(r.verdict) for r in results] == [Proved, Failed, Proved]


def test_countdown_loop_through_parser_and_generator():
    source = "def countdown(n):\n    # requires n >= 0\n    # ensures result == 0\n    while n > 0:\n        # invariant n >= 0\n        n -= 1\n    return n\n"
    results = solve_all(generate(parse(source)))
    assert len(results) == 3
    assert all((isinstance(r.verdict, Proved) for r in results)), results


def test_complete_pipeline_on_six_team_programs():
    root = Path(__file__).resolve().parents[1]
    for name in ("poz_z_d", "com_nn_d", "nzer_n_b"):
        for version in ("correct.py", "broken.py"):
            path = root / "programs" / name / version
            results = solve_all(generate(parse(path.read_text(encoding="utf-8-sig"))))
            assert results
            assert not any((isinstance(r.verdict, Unknown) for r in results)), results
            if version == "correct.py":
                assert all((isinstance(r.verdict, Proved) for r in results)), results
            else:
                assert any((isinstance(r.verdict, Failed) for r in results)), results
