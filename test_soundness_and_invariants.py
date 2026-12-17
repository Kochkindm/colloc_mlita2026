"""Тесты мутаций корректных программ, недостаточных/неверных инвариантов
и математической корректности верификатора.
"""

import pytest

from core.classes import (
    Assign,
    Comparison,
    Constant,
    Failed,
    Proved,
    Quantifier,
    Return,
    VC,
    Variable,
)
from core.parser import ParseError, parse
from core.sat_solver import solve as sat_solve
from core.vc import generate
from core.wp import FORALL, substitute, wp
from core.z3_adapter import solve as z3_solve
from verifier import verify




def test_mutated_nzer_off_by_one_fails():
    """Ошибка граничного условия: n > 0 вместо n == 0 ломает постусловие."""
    source = """\
def NZER_N_B(n):
    # requires n >= 0
    # ensures (n == 0 and result == 0) or (n > 0 and result == 1)
    if n > 0:
        return 0
    else:
        return 1
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"
    assert result.checks[0].z3 is not None
    assert isinstance(result.checks[0].z3.verdict, Failed)


def test_mutated_poz_swapped_branch_fails():
    """Ошибка в ветвлении POZ_Z_D: при n < 0 возвращается 2 вместо 1."""
    source = """\
def POZ_Z_D(n):
    # requires True
    # ensures (n == 0 and result == 0) or (n < 0 and result == 1) or (n > 0 and result == 2)
    if n == 0:
        return 0
    elif n < 0:
        return 2
    else:
        return 2
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"


def test_mutated_com_nn_d_corrupts_loop_step_fails():
    """Ошибка в теле цикла COM_NN_D: y не уменьшается, инвариант нарушается."""
    source = """\
def COM_NN_D(a, b):
    # requires a >= 0 and b >= 0
    # ensures (a == b and result == 0) or (a < b and result == 1) or (a > b and result == 2)
    x = a
    y = b
    while x // 10 != y // 10:
        # invariant x >= 0 and y >= 0 and ((a == b and x == y) or (a < b and x < y) or (a > b and x > y))
        x = x // 10
    if x > y:
        return 2
    elif x < y:
        return 1
    else:
        return 0
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"
    by_id = {c.vc.id: c.verdict for c in result.checks}
    assert by_id["loop_1_invariant"] == "Failed"


def test_mutated_boolean_flag_fails_on_both_backends():
    """Ошибка в булевой функции: возврат True вместо False ловится и Z3, и SAT."""
    source = """\
def clear_flag(flag):
    # requires flag == True or flag == False
    # ensures result == False
    while flag == True:
        # invariant flag == True or flag == False
        flag = False
    return True
"""
    pytest.importorskip("z3")
    result = verify(source, backend="both", variable_types={"flag": "bool"})
    assert result.verdict == "Failed"
    for check in result.checks:
        if check.verdict == "Failed":
            assert check.z3 is not None and isinstance(check.z3.verdict, Failed)
            assert check.sat is not None and isinstance(check.sat.verdict, Failed)



def test_insufficient_invariant_fails_at_loop_exit():
    """Недостаточный (слишком слабый) инвариант:
    x >= 0 and y >= 0 истинен при входе и сохраняется в цикле,
    но не позволяет доказать постусловие на выходе из цикла (loop_1_exit).
    """
    source = """\
def COM_NN_D(a, b):
    # requires a >= 0 and b >= 0
    # ensures (a == b and result == 0) or (a < b and result == 1) or (a > b and result == 2)
    x = a
    y = b
    while x // 10 != y // 10:
        # invariant x >= 0 and y >= 0
        x = x // 10
        y = y // 10
    if x > y:
        return 2
    elif x < y:
        return 1
    else:
        return 0
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"
    by_id = {c.vc.id: c.verdict for c in result.checks}
    assert by_id["program_correctness"] == "Proved"
    assert by_id["loop_1_invariant"] == "Proved"
    assert by_id["loop_1_exit"] == "Failed"


def test_false_on_entry_invariant_fails_program_correctness():
    """Неверный инвариант, не выполняющийся при входе в цикл (x > 0 при x >= 0)."""
    source = """\
def count_down(n):
    # requires n >= 0
    # ensures result == 0
    x = n
    while x > 0:
        # invariant x > 0
        x = x - 1
    return x
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"
    by_id = {c.vc.id: c.verdict for c in result.checks}
    assert by_id["program_correctness"] == "Failed"


def test_non_inductive_invariant_fails_preservation():
    """Неверный инвариант, который не сохраняется итерацией цикла."""
    source = """\
def count_down(n):
    # requires n >= 10
    # ensures result >= 0
    x = n
    while x > 0:
        # invariant x >= 10
        x = x - 1
    return x
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"
    by_id = {c.vc.id: c.verdict for c in result.checks}
    assert by_id["program_correctness"] == "Proved"
    assert by_id["loop_1_invariant"] == "Failed"


def test_missing_invariant_raises_parse_error():
    """Отсутствие инварианта у цикла while должно отклоняться парсером."""
    source = """\
def bad_loop(n):
    # requires n >= 0
    # ensures result == 0
    while n > 0:
        n = n - 1
    return n
"""
    with pytest.raises(ParseError):
        parse(source)



def test_wp_assignment_and_sequence_soundness():
    """Проверка правила wp(x := e, Q) = Q[e/x] и композиции справа налево."""
    post = Comparison("==", Variable("x"), Constant(5))
    cmds = [
        Assign(Variable("x"), Constant(2)),
        Assign(Variable("x"), Variable("x")),
    ]
    vc = VC(
        id="seq_soundness",
        formula=wp(cmds, post),
        source_line=None,
        description="Проверка композиции wp",
    )
    pytest.importorskip("z3")
    res = z3_solve(vc)
    assert isinstance(res.verdict, Failed)


def test_wp_unreachable_code_after_return_ignored():
    """Команды после return недостижимы: wp(return 1; x = 0, result == 1) == (1 == 1)."""
    post = Comparison("==", Variable("result"), Constant(1))
    cmds = [
        Return(Constant(1)),
        Assign(Variable("result"), Constant(0)),
    ]
    formula = wp(cmds, post)
    assert formula == Comparison("==", Constant(1), Constant(1))


def test_substitute_avoids_variable_capture():
    """Подстановка в кванторную формулу не допускает захвата связанной переменной."""
    f = Quantifier(FORALL, ["d"], Comparison(">", Variable("d"), Variable("x")))
    substituted = substitute(f, {"x": Variable("d")})
    assert isinstance(substituted, Quantifier)
    assert substituted.variables == ["d_1"]
    assert substituted.body == Comparison(">", Variable("d_1"), Variable("d"))


def test_division_by_zero_is_not_proved():
    """Математическая корректность при делении: возможное деление на 0 -> Unknown."""
    source = """\
def div_unsafe(a, b):
    # requires a >= 0
    # ensures result == a // b
    return a // b
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict != "Proved"
    assert result.verdict == "Unknown"


def test_unsatisfiable_postcondition_never_proved():
    """Недостижимое постусловие не может быть доказано (отсутствие ложных Proved)."""
    source = """\
def impossible(x):
    # requires x >= 0
    # ensures result > x and result < x
    return x + 1
"""
    pytest.importorskip("z3")
    result = verify(source)
    assert result.verdict == "Failed"


def test_sat_and_z3_agree_on_propositional_tautology():
    """Собственный SAT-решатель и Z3 согласованы на тавтологии modus tollens."""
    source = """\
def modus_tollens(p, q):
    # requires p == True or p == False
    # requires q == True or q == False
    # ensures implies(implies(p == True, q == True) and q == False, p == False)
    return True
"""
    pytest.importorskip("z3")
    program = parse(source)
    vcs = generate(program)
    for vc in vcs:
        z3_res = z3_solve(vc, variable_types={"p": "bool", "q": "bool"})
        sat_res = sat_solve(vc, boolean_variables={"p", "q"})
        assert isinstance(z3_res.verdict, Proved)
        assert isinstance(sat_res.verdict, Proved)


def test_partial_correctness_does_not_check_termination():
    """Верификатор доказывает частичную корректность (без проверки завершения цикла):
    бесконечный цикл с индуктивным инвариантом даёт Proved.
    """
    source = """\
def infinite_loop(flag):
    # requires flag == True or flag == False
    # ensures result == False
    while flag == True:
        # invariant flag == True or flag == False
        flag = True
    return flag
"""
    pytest.importorskip("z3")
    result = verify(source, backend="both", variable_types={"flag": "bool"})
    assert result.verdict == "Proved"
