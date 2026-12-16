import pytest

from core.parser import ParseError
from verifier import verify


POLY = {"p": "poly"}


def test_poly_derivative():
    pytest.importorskip("z3")
    source = """def derivative(p):
    # ensures result == 2 * p.c2
    return p.c2 + p.c2
"""
    assert verify(source, variable_types=POLY).verdict == "Proved"
    assert verify(source, backend="sat", variable_types=POLY).verdict == "Unknown"
    assert verify(source).verdict == "Unknown"


def test_poly_counterexample():
    pytest.importorskip("z3")
    source = """def compare(p, q):
    # requires p.c0 < q.c0
    # ensures result == q.c0
    if p.c0 < q.c0:
        return p.c0
    return q.c0
"""
    result = verify(source, variable_types={"p": "poly", "q": "poly"})
    assert result.verdict == "Failed"
    assert result.failed_source_lines == [5]
    model = result.checks[0].z3.verdict.model
    assert model["p.c0"] < model["q.c0"]


def test_poly_invariant():
    pytest.importorskip("z3")
    source = """def count(p):
    # requires p.c1 >= 0
    # ensures result == p.c1
    i = 0
    while i < p.c1:
        # invariant i <= p.c1
        i += 1
    return i
"""
    result = verify(source, variable_types=POLY)
    assert len(result.checks) == 3
    assert result.verdict == "Proved"
    assert verify(source.replace("i += 1", "i += 2"), variable_types=POLY).verdict == "Failed"


@pytest.mark.parametrize("command", ["return p.c3", "return p", "p = 1", "p.c1 = 1",
                                     "assert forall(lambda p: p.c1 > 0)"])
def test_unsupported_poly_operations(command):
    with pytest.raises(ParseError):
        verify(f"def f(p):\n    {command}", backend="sat", variable_types=POLY)
