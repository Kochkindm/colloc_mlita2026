"""Сверяет вердикты DPLL с Z3 на одних и тех же булевых условиях."""

import random
from pathlib import Path

import pytest

try:
    import z3
except ImportError as error:
    raise ImportError(
        "Для сравнения с Z3 установите зависимость командой python -m pip install z3-solver."
    ) from error

from core.classes import BoolConstant, Comparison, Failed, Not, Proved, Variable
from core.sat_solver import solve_verdict
from core.parser import parse
from core.vc import generate
from test_sat_solver import evaluate, random_formula, vc


def to_z3(formula, variables):
    def term(expression):
        if isinstance(expression, Variable):
            return variables[expression.name]
        return z3.BoolVal(expression.value)

    if isinstance(formula, BoolConstant):
        return z3.BoolVal(formula.value)
    if isinstance(formula, Comparison):
        a, b = term(formula.left), term(formula.right)
        return a == b if formula.op == "==" else a != b
    if isinstance(formula, Not):
        return z3.Not(to_z3(formula.operand, variables))
    values = [to_z3(item, variables) for item in formula.operands]
    if formula.op == "and":
        return z3.And(*values)
    if formula.op == "or":
        return z3.Or(*values)
    return z3.Implies(*values)


def test_500_formulas_agree_with_z3():
    rng = random.Random(4382)
    names = ("p", "q", "r")
    variables = {name: z3.Bool(name) for name in names}
    for _ in range(500):
        formula = random_formula(rng, 5, names)
        own = solve_verdict(vc(formula), boolean_variables=names)
        solver = z3.Solver()
        solver.add(z3.Not(to_z3(formula, variables)))
        answer = solver.check()
        assert answer in (z3.sat, z3.unsat)
        assert isinstance(own, Proved if answer == z3.unsat else Failed)
        if isinstance(own, Failed):
            assert evaluate(formula, own.model) is False
            solver.push()
            solver.add(*[variables[name] == value for name, value in own.model.items()])
            assert solver.check() == z3.sat
            solver.pop()


@pytest.mark.parametrize("filename,expected,count", [
    ("correct.py", Proved, 1),
    ("broken.py", Failed, 1),
    ("loop.py", Proved, 3),
])
def test_generated_program_vcs_agree_with_z3(filename, expected, count):
    directory = Path(__file__).resolve().parents[1] / "programs" / "boolean_flags"
    source = (directory / filename).read_text(encoding="utf-8")
    conditions = generate(parse(source))
    assert len(conditions) == count
    variables = {"flag": z3.Bool("flag")}
    for condition in conditions:
        own = solve_verdict(condition, boolean_variables={"flag"})
        assert isinstance(own, expected)
        solver = z3.Solver()
        solver.add(z3.Not(to_z3(condition.formula, variables)))
        answer = solver.check()
        assert answer == (z3.unsat if expected is Proved else z3.sat)
        if isinstance(own, Failed):
            solver.add(*[variables[name] == value for name, value in own.model.items()])
            assert solver.check() == z3.sat


def test_explicitly_typed_identity_vc_agrees_with_z3():
    source = '''def identity(p: bool):
    # requires True
    # ensures result == p
    return p
'''
    condition, = generate(parse(source))
    assert isinstance(solve_verdict(condition, boolean_variables={"p"}), Proved)
    solver = z3.Solver()
    solver.add(z3.Not(to_z3(condition.formula, {"p": z3.Bool("p")})))
    assert solver.check() == z3.unsat
