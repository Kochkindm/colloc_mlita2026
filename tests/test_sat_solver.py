from copy import deepcopy
from itertools import product
from pathlib import Path
import random

import pytest

from core.classes import (
    Attribute, BinaryOp, BoolConstant, BoolOp, Call, Comparison, Constant, Failed, Not,
    Proved, Quantifier, Unknown, Variable, VC, VCResult,
)
from core.parser import parse
from core.sat_solver import _Budget, _Encoder, _dpll, solve, solve_verdict
from core.vc import generate


def atom(name, value=True, op="=="):
    return Comparison(op, Variable(name), Constant(value))


def vc(formula):
    return VC("test_vc", formula, 12, "тест")


def evaluate(formula, model):
    """Прямое вычисление исходной формулы, без КНФ и кода решателя."""
    def term(expression):
        return model[expression.name] if isinstance(expression, Variable) else expression.value

    if isinstance(formula, BoolConstant):
        return formula.value
    if isinstance(formula, Comparison):
        equal = term(formula.left) == term(formula.right)
        return equal if formula.op == "==" else not equal
    if isinstance(formula, Not):
        return not evaluate(formula.operand, model)
    values = [evaluate(item, model) for item in formula.operands]
    if formula.op == "and":
        return all(values)
    if formula.op == "or":
        return any(values)
    return not values[0] or values[1]


def random_formula(rng, depth, names=("p", "q", "r")):
    if depth == 0 or rng.random() < 0.25:
        if rng.random() < 0.2:
            return BoolConstant(rng.choice([False, True]))
        return atom(rng.choice(names), rng.choice([False, True]), rng.choice(["==", "!="]))
    op = rng.choice(["not", "and", "or", "=>", "equality"])
    if op == "not":
        return Not(random_formula(rng, depth - 1, names))
    if op == "equality":
        return Comparison(
            rng.choice(["==", "!="]), Variable(rng.choice(names)), Variable(rng.choice(names)),
        )
    size = 2 if op == "=>" else rng.randrange(4)
    return BoolOp(op, [random_formula(rng, depth - 1, names) for _ in range(size)])


@pytest.mark.parametrize("formula,proved", [
    (BoolConstant(True), True), (BoolConstant(False), False),
    (BoolOp("and", []), True), (BoolOp("or", []), False),
    (BoolOp("or", [atom("p"), Not(atom("p"))]), True),
    (BoolOp("and", [atom("p"), Not(atom("p"))]), False),
    (BoolOp("=>", [atom("p"), atom("p")]), True),
    (BoolOp("=>", [atom("p"), atom("q")]), False),
    (BoolOp("=>", [atom("p", False), Not(atom("p"))]), True),
    (BoolOp("=>", [atom("p", False, "!="), atom("p")]), True),
    (Not(Not(atom("p"))), False),
    (Comparison("==", Constant(True), Constant(False)), False),
    (Comparison("!=", Constant(True), Constant(False)), True),
])
def test_known_formulas(formula, proved):
    result = solve(vc(formula), boolean_variables={"p", "q"})
    assert isinstance(result, VCResult)
    assert result.vc_id == "test_vc"
    assert isinstance(result.verdict, Proved if proved else Failed)
    if not proved:
        assert evaluate(formula, result.verdict.model) is False


def test_500_formulas_agree_with_full_truth_tables():
    rng = random.Random(20261128)
    names = ("p", "q", "r")
    models = [dict(zip(names, row)) for row in product([False, True], repeat=3)]
    for _ in range(500):
        formula = random_formula(rng, 4)
        expected = all(evaluate(formula, model) for model in models)
        verdict = solve_verdict(vc(formula), boolean_variables=names)
        assert isinstance(verdict, Proved if expected else Failed), repr(formula)
        if isinstance(verdict, Failed):
            assert evaluate(formula, verdict.model) is False
            assert all(type(value) is bool for value in verdict.model.values())


def test_all_equality_operands_require_explicit_boolean_types():
    formula = BoolOp("and", [
        Comparison("==", Variable("p"), Variable("q")),
        Comparison("==", Variable("q"), Variable("r")),
        atom("r"),
    ])
    assert isinstance(solve_verdict(vc(formula), boolean_variables={"r"}), Unknown)
    verdict = solve_verdict(vc(formula), boolean_variables={"p", "q", "r"})
    assert isinstance(verdict, Failed)
    assert set(verdict.model) == {"p", "q", "r"}
    assert evaluate(formula, verdict.model) is False


def test_untyped_equality_requires_explicit_boolean_domain():
    formula = Comparison("==", Variable("p"), Variable("p"))
    assert isinstance(solve_verdict(vc(formula)), Unknown)
    assert isinstance(solve_verdict(vc(formula), boolean_variables={"p"}), Proved)


@pytest.mark.parametrize("formula", [
    Comparison(">", Variable("x"), Constant(0)),
    Comparison("==", Variable("x"), Constant(1)),
    Comparison("!=", Constant(0), Constant(False)),
    Comparison("==", BinaryOp("+", Variable("x"), Constant(1)), Constant(True)),
    Comparison("==", Call(Variable("f"), []), Constant(True)),
    Comparison("==", Attribute(Variable("x"), "flag"), Constant(True)),
    Quantifier("forall", ["p"], atom("p")),
    BoolOp("xor", [atom("p"), atom("q")]),
    BoolOp("=>", [atom("p")]),
    BoolConstant(1),
])
def test_unsupported_fragment_returns_unknown(formula):
    verdict = solve_verdict(vc(formula))
    assert isinstance(verdict, Unknown)
    assert verdict.reason


def test_unsupported_formula_is_not_hidden_by_constant_folding():
    arithmetic = Comparison(">", Variable("x"), Constant(0))
    formula = BoolOp("or", [BoolConstant(True), arithmetic])
    assert isinstance(solve_verdict(vc(formula)), Unknown)


def test_model_has_only_original_names_and_input_is_unchanged():
    condition = vc(BoolOp("=>", [atom("p"), atom("q")]))
    before = deepcopy(condition)
    verdict = solve_verdict(condition, boolean_variables={"p", "q"})
    assert isinstance(verdict, Failed)
    assert verdict.model == {"p": True, "q": False}
    assert condition == before
    assert solve_verdict(condition, boolean_variables={"p", "q"}) == verdict


def test_budget_exhaustion_returns_unknown():
    verdict = solve_verdict(vc(atom("p")), boolean_variables={"p"}, max_steps=1)
    assert isinstance(verdict, Unknown)
    assert "бюджет" in verdict.reason


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_invalid_budget_is_a_programming_error(limit):
    with pytest.raises(ValueError):
        solve(vc(BoolConstant(True)), max_steps=limit)


def test_invalid_input_is_a_programming_error():
    with pytest.raises(TypeError):
        solve("not VC")
    with pytest.raises(TypeError):
        solve(vc(atom("p")), boolean_variables="p")


def test_dpll_backtracks_when_first_branch_is_unsatisfiable():
    # Нет чистых литералов и единичных дизъюнктов. Первый выбор p=True
    # приводит к r and not r; только откат к p=False даёт модель.
    clauses = [(1, 2), (-1, 3), (-1, -3), (-2, 1, 4), (-4, 2)]
    model = _dpll(clauses, _Budget(10000))
    assert model is not None
    assert model[1] is False
    assert all(any(model.get(abs(lit), False) == (lit > 0) for lit in c) for c in clauses)


def test_dpll_explores_both_branches_to_prove_unsat():
    clauses = [(1, 2), (1, -2), (-1, 2), (-1, -2)]
    assert _dpll(clauses, _Budget(10000)) is None
    assert _dpll([], _Budget(10)) == {}
    assert _dpll([()], _Budget(10)) is None


def test_very_deep_formula_returns_unknown_instead_of_crashing():
    formula = atom("p")
    for _ in range(2000):
        formula = Not(formula)
    verdict = solve_verdict(vc(formula), boolean_variables={"p"})
    assert isinstance(verdict, Unknown)
    assert "глубина" in verdict.reason


@pytest.mark.parametrize("filename,expected,count", [
    ("correct.py", Proved, 1), ("broken.py", Failed, 1), ("loop.py", Proved, 3),
])
def test_parser_generator_solver_pipeline(filename, expected, count):
    directory = Path(__file__).resolve().parents[1] / "programs" / "boolean_flags"
    source = (directory / filename).read_text(encoding="utf-8")
    conditions = generate(parse(source))
    assert len(conditions) == count
    for condition in conditions:
        verdict = solve_verdict(condition, boolean_variables={"flag"})
        assert isinstance(verdict, expected)
        if isinstance(verdict, Failed):
            assert verdict.model == {"flag": False}
            namespace = {}
            exec(source, namespace)
            assert namespace["boolean_identity"](**verdict.model) != verdict.model["flag"]


def test_boolean_comparison_does_not_prove_parameter_type():
    source = '''def f(p):
    # requires True
    # ensures p == True or p == False
    return 0
'''
    condition, = generate(parse(source))
    # p=2 — допустимый Python-вход: решатель не вправе сам ограничить p.
    verdict = solve_verdict(condition)
    assert isinstance(verdict, Unknown)
    assert "boolean_variables" in verdict.reason
    assert isinstance(solve_verdict(condition, boolean_variables={"p"}), Proved)


def test_annotated_boolean_identity_accepts_explicit_domain():
    source = '''def f(p: bool):
    # requires True
    # ensures result == p
    return p
'''
    condition, = generate(parse(source))
    assert isinstance(solve_verdict(condition), Unknown)
    assert isinstance(solve_verdict(condition, boolean_variables={"p"}), Proved)


def test_missing_domain_is_not_hidden_by_true_operand():
    condition = vc(BoolOp("or", [BoolConstant(True), atom("p")]))
    assert isinstance(solve_verdict(condition), Unknown)


@pytest.mark.parametrize("op", ["==", "!="])
@pytest.mark.parametrize("value", [False, True])
@pytest.mark.parametrize("reverse", [False, True])
def test_boolean_literal_shortcut_preserves_polarity(op, value, reverse):
    a, b = Variable("p"), Constant(value)
    formula = Comparison(op, b if reverse else a, a if reverse else b)
    verdict = solve_verdict(vc(formula), boolean_variables={"p"})
    assert isinstance(verdict, Failed)
    assert evaluate(formula, verdict.model) is False


@pytest.mark.parametrize("op", ["and", "or"])
def test_400_flags_fit_default_budget(op):
    names = {f"p{i}" for i in range(400)}
    formula = BoolOp(op, [atom(name) for name in sorted(names)])
    verdict = solve_verdict(vc(formula), boolean_variables=names)
    assert isinstance(verdict, Failed)
    assert set(verdict.model) == names
    assert evaluate(formula, verdict.model) is False


def test_cnf_distributes_disjunction_after_pushing_negation():
    formula = Not(BoolOp("=>", [
        atom("p"),
        BoolOp("or", [atom("q"), Not(BoolOp("or", [atom("r"), atom("s")]))]),
    ]))
    encoder = _Encoder({"p", "q", "r", "s"}, _Budget(100))
    assert set(encoder.encode(formula, negated=True)) == {
        (-1, 2, -3),
        (-1, 2, -4),
    }


def test_cnf_expansion_respects_budget():
    pairs = [(f"p{i}", f"q{i}") for i in range(12)]
    disjunction = BoolOp("or", [
        BoolOp("and", [atom(a), atom(b)]) for a, b in pairs
    ])
    verdict = solve_verdict(
        vc(Not(disjunction)), boolean_variables={name for pair in pairs for name in pair},
        max_steps=200,
    )
    assert isinstance(verdict, Unknown)
    assert "бюджет" in verdict.reason
