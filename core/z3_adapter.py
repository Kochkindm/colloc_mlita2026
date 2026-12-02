"""Роль 5: перевод VC в Z3, поиск контрпримера и экспорт SMT-LIB.

Публичный интерфейс: solve(vc) -> VCResult.
Переменные по умолчанию имеют тип Int. Другие типы передаются явно.
Арифметика математическая: / возвращает точное вещественное отношение,
// и % имеют семантику Python для целых чисел, включая отрицательные.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping

import z3

from core.classes import (
    Attribute,
    BinaryOp,
    BoolConstant,
    BoolOp,
    Call,
    Comparison,
    Constant,
    Expr,
    Failed,
    Formula,
    Not,
    Proved,
    Quantifier,
    UnaryOp,
    Unknown,
    VC,
    VCResult,
    Variable,
)

__all__ = ["EncodingError", "solve", "solve_all", "to_smtlib"]


class EncodingError(ValueError):
    """Неподдерживаемая конструкция или несовместимые типы."""


class _Encoder:
    def __init__(
        self,
        variable_types: Mapping[str, str] | None,
        default_type: str,
    ) -> None:
        self.variable_types = dict(variable_types or {})
        self.default_type = default_type
        self.variables: dict[str, z3.ExprRef] = {}
        self._sort(None)
        for name in self.variable_types:
            self._sort(name)

    def _sort(self, name: str | None) -> z3.SortRef:
        kind = (
            self.default_type
            if name is None
            else self.variable_types.get(name, self.default_type)
        )
        if not isinstance(kind, str):
            raise EncodingError("Тип переменной должен быть строкой")
        constructors = {
            "int": z3.IntSort,
            "real": z3.RealSort,
            "rat": z3.RealSort,
            "bool": z3.BoolSort,
        }
        constructor = constructors.get(kind.lower())
        if constructor is None:
            raise EncodingError(f"Неизвестный тип {kind!r} для {name!r}")
        return constructor()

    @staticmethod
    def _numeric(*values: z3.ExprRef) -> None:
        if not all(z3.is_arith(value) for value in values):
            raise EncodingError("Арифметическая операция требует чисел")

    @staticmethod
    def _real(value: z3.ArithRef) -> z3.ArithRef:
        return z3.ToReal(value) if z3.is_int(value) else value

    def expression(
        self, node: Expr, scope: Mapping[str, z3.ExprRef]
    ) -> tuple[z3.ExprRef, z3.BoolRef]:
        """Возвращает значение и условие определённости выражения."""
        true = z3.BoolVal(True)

        if isinstance(node, Variable):
            if node.name in scope:
                return scope[node.name], true
            if node.name not in self.variables:
                self.variables[node.name] = z3.Const(
                    node.name, self._sort(node.name)
                )
            return self.variables[node.name], true

        if isinstance(node, Constant):
            value = node.value
            if isinstance(value, bool):
                return z3.BoolVal(value), true
            if isinstance(value, int):
                return z3.IntVal(value), true
            if isinstance(value, float) and math.isfinite(value):
                return z3.RealVal(str(value)), true
            raise EncodingError(f"Неподдерживаемая константа: {value!r}")

        if isinstance(node, UnaryOp):
            value, defined = self.expression(node.operand, scope)
            self._numeric(value)
            if node.op == "+":
                return value, defined
            if node.op == "-":
                return -value, defined
            raise EncodingError(f"Неизвестная унарная операция: {node.op!r}")

        if isinstance(node, BinaryOp):
            left, ld = self.expression(node.left, scope)
            right, rd = self.expression(node.right, scope)
            self._numeric(left, right)
            defined = z3.And(ld, rd)
            if node.op == "+":
                return left + right, defined
            if node.op == "-":
                return left - right, defined
            if node.op == "*":
                return left * right, defined
            if node.op in ("/", "//", "%"):
                defined = z3.And(defined, right != 0)
                if node.op == "/":
                    return self._real(left) / self._real(right), defined
                if not (z3.is_int(left) and z3.is_int(right)):
                    raise EncodingError("// и % поддерживаются только для int")

                # Z3 div с положительным делителем округляет вниз.
                # Для отрицательного делителя меняем знак обоих операндов.
                quotient = z3.If(right > 0, left / right, (-left) / (-right))
                if node.op == "//":
                    return quotient, defined
                return left - right * quotient, defined
            raise EncodingError(f"Неизвестная операция: {node.op!r}")

        if isinstance(node, Call):
            if (
                isinstance(node.function, Variable)
                and node.function.name == "abs"
                and len(node.args) == 1
            ):
                value, defined = self.expression(node.args[0], scope)
                self._numeric(value)
                return z3.If(value >= 0, value, -value), defined
            raise EncodingError(
                "Вызов функции не поддерживается: известна только abs(x)"
            )

        if isinstance(node, Attribute):
            raise EncodingError("Семантика полей объектов не определена")
        raise EncodingError(f"Неизвестное выражение: {type(node).__name__}")

    def formula(
        self, node: Formula, scope: Mapping[str, z3.ExprRef] | None = None
    ) -> tuple[z3.BoolRef, z3.BoolRef]:
        """Возвращает формулу и достаточное условие её определённости."""
        scope = {} if scope is None else scope

        if isinstance(node, BoolConstant):
            return z3.BoolVal(node.value), z3.BoolVal(True)

        if isinstance(node, Comparison):
            left, ld = self.expression(node.left, scope)
            right, rd = self.expression(node.right, scope)
            if z3.is_bool(left) != z3.is_bool(right):
                raise EncodingError(
                    "Нельзя сравнивать bool и число. "
                    "Для булевой переменной укажите variable_types."
                )
            if node.op in ("=", "=="):
                value = left == right
            elif node.op == "!=":
                value = left != right
            else:
                self._numeric(left, right)
                if node.op == "<":
                    value = left < right
                elif node.op == "<=":
                    value = left <= right
                elif node.op == ">":
                    value = left > right
                elif node.op == ">=":
                    value = left >= right
                else:
                    raise EncodingError(f"Неизвестное сравнение: {node.op!r}")
            return value, z3.And(ld, rd)

        if isinstance(node, Not):
            value, defined = self.formula(node.operand, scope)
            return z3.Not(value), defined

        if isinstance(node, BoolOp):
            if node.op in ("=>", "implies"):
                if len(node.operands) != 2:
                    raise EncodingError("Импликации нужны два операнда")
                left, ld = self.formula(node.operands[0], scope)
                right, rd = self.formula(node.operands[1], scope)
                return (
                    z3.Implies(left, right),
                    z3.And(ld, z3.Implies(left, rd)),
                )
            if node.op not in ("and", "or"):
                raise EncodingError(
                    f"Неизвестная логическая операция: {node.op!r}"
                )
            values, requirements = [], []
            guard = z3.BoolVal(True)
            for operand in node.operands:
                value, defined = self.formula(operand, scope)
                values.append(value)
                requirements.append(z3.Implies(guard, defined))
                next_guard = value if node.op == "and" else z3.Not(value)
                guard = z3.And(guard, next_guard)
            operation = z3.And if node.op == "and" else z3.Or
            return operation(*values), z3.And(*requirements)

        if isinstance(node, Quantifier):
            if node.kind not in ("forall", "exists"):
                raise EncodingError(f"Неизвестный квантор: {node.kind!r}")
            if len(set(node.variables)) != len(node.variables):
                raise EncodingError("В кванторе повторяются переменные")
            local_scope = dict(scope)
            bound = []
            for name in node.variables:
                variable = z3.FreshConst(self._sort(name), prefix=name)
                local_scope[name] = variable
                bound.append(variable)
            body, defined = self.formula(node.body, local_scope)
            if not bound:
                return body, defined
            quantifier = z3.ForAll if node.kind == "forall" else z3.Exists
            return quantifier(bound, body), z3.ForAll(bound, defined)

        raise EncodingError(f"Неизвестная формула: {type(node).__name__}")


def _prepare(vc, variable_types, default_type):
    if not isinstance(vc, VC):
        raise EncodingError("Ожидался объект VC")
    encoder = _Encoder(variable_types, default_type)
    formula, defined = encoder.formula(vc.formula)
    return encoder, formula, z3.simplify(defined)


def _model_value(value: z3.ExprRef) -> object:
    """Обычные значения Python: дроби и алгебраические числа без округления."""
    if z3.is_true(value):
        return True
    if z3.is_false(value):
        return False
    if z3.is_int_value(value):
        return value.as_long()
    if z3.is_rational_value(value):
        numerator = value.numerator_as_long()
        denominator = value.denominator_as_long()
        return numerator if denominator == 1 else f"{numerator}/{denominator}"
    return value.sexpr()


def solve(
    vc: VC,
    *,
    timeout_ms: int = 5000,
    variable_types: Mapping[str, str] | None = None,
    default_type: str = "int",
) -> VCResult:
    """Проверяет VC. unsat -> Proved, sat -> Failed, unknown -> Unknown.

    Проверяется отрицание VC. Если найденное состояние нарушает условие
    определённости (делитель равен нулю), возвращается Unknown.
    timeout_ms ограничивает один вызов Z3.check(), а не всё время трансляции.
    """
    if not isinstance(vc, VC):
        raise TypeError("solve ожидает объект VC")
    try:
        if type(timeout_ms) is not int or timeout_ms <= 0:
            raise EncodingError("timeout_ms должен быть положительным int")
        encoder, formula, defined = _prepare(vc, variable_types, default_type)
        solver = z3.Solver()
        solver.set(timeout=timeout_ms)
        solver.add(z3.Not(z3.And(defined, formula)))
        status = solver.check()

        if status == z3.unsat:
            verdict = Proved()
        elif status == z3.unknown:
            verdict = Unknown(solver.reason_unknown() or "Z3 вернул unknown")
        elif status == z3.sat:
            model = solver.model()
            domain_value = z3.simplify(
                model.eval(defined, model_completion=True)
            )
            if not z3.is_true(domain_value):
                verdict = Unknown(
                    "Формула может содержать деление на ноль. "
                    "Нужно условие, исключающее нулевой делитель."
                )
            else:
                values = {
                    name: _model_value(model.eval(var, model_completion=True))
                    for name, var in sorted(encoder.variables.items())
                }
                verdict = Failed(model=values)
        else:
            verdict = Unknown(f"Неожиданный ответ Z3: {status}")
    except (EncodingError, z3.Z3Exception, TypeError, ValueError, RecursionError) as error:
        verdict = Unknown(str(error))
    return VCResult(vc_id=vc.id, verdict=verdict)


def solve_all(vcs: Iterable[VC], **kwargs) -> list[VCResult]:
    """Проверяет каждый VC отдельно, сохраняя порядок и идентификаторы."""
    return [solve(vc, **kwargs) for vc in vcs]


def to_smtlib(
    vc: VC,
    *,
    variable_types: Mapping[str, str] | None = None,
    default_type: str = "int",
) -> str:
    """Экспортирует тот же запрос, что solve, в SMT-LIB 2.

    Ищется нарушение VC или его определённости. Второй случай в solve
    трактуется как Unknown, а не как достоверный контрпример программы.
    Ошибки кодирования при экспорте вызывают EncodingError.
    """
    _, formula, defined = _prepare(vc, variable_types, default_type)
    solver = z3.Solver()
    solver.add(z3.Not(z3.And(defined, formula)))
    return solver.to_smt2()
