"""Проверка общезначимости булевых условий с помощью DPLL."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from core.classes import (
    BoolConstant, BoolOp, Comparison, Constant, Failed, Formula,
    Not, Proved, Unknown, Variable, VC, VCResult, Verdict,
)


class _Unsupported(ValueError):
    """Формула выходит за границы поддерживаемого булева фрагмента."""


class _LimitExceeded(Exception):
    """Исчерпан заданный бюджет работы."""


@dataclass
class _Budget:
    remaining: int

    def tick(self) -> None:
        self.remaining -= 1
        if self.remaining < 0:
            raise _LimitExceeded


def _boolean_names(
    formula: Formula, declared: Iterable[str], budget: _Budget,
) -> set[str]:
    """Проверяет допустимость формулы и собирает имена её переменных."""
    known = set(declared)
    if any(not isinstance(name, str) or not name for name in known):
        raise ValueError("boolean_variables должен содержать непустые имена")
    names: set[str] = set()
    pending = [formula]
    while pending:
        budget.tick()
        item = pending.pop()
        if isinstance(item, BoolConstant):
            if type(item.value) is not bool:
                raise _Unsupported("BoolConstant должен содержать bool")
        elif isinstance(item, Not):
            pending.append(item.operand)
        elif isinstance(item, BoolOp):
            if item.op not in ("and", "or", "=>"):
                raise _Unsupported(f"неподдерживаемая булева операция: {item.op!r}")
            if item.op == "=>" and len(item.operands) != 2:
                raise _Unsupported("импликация должна иметь ровно два операнда")
            pending.extend(item.operands)
        elif isinstance(item, Comparison):
            if item.op not in ("==", "!="):
                raise _Unsupported("арифметические сравнения не поддерживаются")
            group: set[str] = set()
            for term in (item.left, item.right):
                if isinstance(term, Variable):
                    if not isinstance(term.name, str) or not term.name:
                        raise _Unsupported("переменная должна иметь непустое имя")
                    group.add(term.name)
                elif isinstance(term, Constant) and type(term.value) is bool:
                    pass
                else:
                    raise _Unsupported("поддерживаются только флаги и константы True/False")
            names.update(group)
        else:
            raise _Unsupported(f"неподдерживаемый узел формулы: {type(item).__name__}")

    missing = names - known
    if missing:
        raise _Unsupported(
            "не задан булев тип переменных: " + ", ".join(sorted(missing))
            + "; передайте подтверждённые имена через boolean_variables"
        )
    return names


class _Encoder:
    """Строит равносильную КНФ."""

    def __init__(self, names: set[str], budget: _Budget):
        self.variables = {name: i for i, name in enumerate(sorted(names), 1)}
        self.budget = budget

    def _disjoin(
        self, left: list[tuple[int, ...]], right: list[tuple[int, ...]],
    ) -> list[tuple[int, ...]]:
        """Раскрывает дизъюнкцию двух КНФ по закону дистрибутивности."""
        result = []
        seen = set()
        for a in left:
            for b in right:
                self.budget.tick()
                literals = set(a + b)
                if any(-literal in literals for literal in literals):
                    continue
                clause = tuple(sorted(literals, key=lambda n: (abs(n), n)))
                if clause not in seen:
                    result.append(clause)
                    seen.add(clause)
        return result

    def _comparison(self, formula: Comparison, negated: bool) -> list[tuple[int, ...]]:
        left, right = formula.left, formula.right
        equality = (formula.op == "==") != negated
        if isinstance(left, Constant) and isinstance(right, Constant):
            return [] if (left.value == right.value) == equality else [()]
        if isinstance(left, Constant) or isinstance(right, Constant):
            constant = left if isinstance(left, Constant) else right
            variable = right if isinstance(left, Constant) else left
            literal = self.variables[variable.name]
            return [(literal if constant.value == equality else -literal,)]
        a, b = self.variables[left.name], self.variables[right.name]
        if a == b:
            return [] if equality else [()]
        if equality:
            return [(-a, b), (a, -b)]
        return [(a, b), (-a, -b)]

    def encode(self, formula: Formula, negated: bool = False) -> list[tuple[int, ...]]:
        """Переносит отрицания к атомам и строит список дизъюнктов."""
        self.budget.tick()
        if isinstance(formula, BoolConstant):
            return [] if formula.value != negated else [()]
        if isinstance(formula, Not):
            return self.encode(formula.operand, not negated)
        if isinstance(formula, Comparison):
            return self._comparison(formula, negated)

        if formula.op == "=>":
            premise, conclusion = formula.operands
            # После исключения импликации получаем ¬A ∨ B, под отрицанием — A ∧ ¬B.
            left = self.encode(premise, not negated)
            right = self.encode(conclusion, negated)
            return left + right if negated else self._disjoin(left, right)

        conjunction = (formula.op == "and") != negated
        # Пустая КНФ означает истину, один пустой дизъюнкт — ложь.
        clauses = [] if conjunction else [()]
        for operand in formula.operands:
            if conjunction:
                child = self.encode(operand, negated)
                if child == [()]:
                    return child
                clauses.extend(child)
            else:
                if not clauses:
                    break
                clauses = self._disjoin(clauses, self.encode(operand, negated))
        return clauses


def _reduce(
    clauses: list[tuple[int, ...]], literal: int, budget: _Budget,
) -> list[tuple[int, ...]]:
    """Удаляет истинные дизъюнкты и ложный литерал из остальных."""
    reduced = []
    for clause in clauses:
        budget.tick()
        if literal not in clause:
            reduced.append(tuple(item for item in clause if item != -literal))
    return reduced


def _dpll(clauses: list[tuple[int, ...]], budget: _Budget) -> dict[int, bool] | None:
    """Возвращает модель для КНФ или None, если она невыполнима."""
    pending: list[tuple[list[tuple[int, ...]], dict[int, bool]]] = [(clauses, {})]
    while pending:
        clauses, assignment = pending.pop()
        while True:
            budget.tick()
            if not clauses:
                return assignment
            if any(not clause for clause in clauses):
                break  # Пустой дизъюнкт: эта ветвь противоречива.

            literal = next((clause[0] for clause in clauses if len(clause) == 1), None)
            if literal is None:
                signs = {item for clause in clauses for item in clause}
                literal = next((item for item in sorted(signs) if -item not in signs), None)
            if literal is not None:
                assignment[abs(literal)] = literal > 0
                clauses = _reduce(clauses, literal, budget)
                continue

            shortest = min(clauses, key=len)
            frequency = Counter(abs(item) for clause in clauses for item in clause)
            literal = max(shortest, key=lambda item: frequency[abs(item)])
            for choice in (-literal, literal):
                branch = dict(assignment)
                branch[abs(choice)] = choice > 0
                pending.append((_reduce(clauses, choice, budget), branch))
            break
    return None


def solve_verdict(
    vc: VC, *, boolean_variables: Iterable[str] = (), max_steps: int = 200_000,
) -> Verdict:
    """Проверяет общезначимость булевого VC.

    AST не хранит типы, поэтому все имена формулы нужно явно передать
    в boolean_variables. Необъявленные имена и неподдерживаемые операции
    дают Unknown. Параметр max_steps задаёт бюджет шагов.
    """
    if not isinstance(vc, VC):
        raise TypeError("ожидался объект VC")
    if type(max_steps) is not int or max_steps <= 0:
        raise ValueError("max_steps должен быть положительным целым числом")
    if isinstance(boolean_variables, str):
        raise TypeError("передайте коллекцию имён, например {'flag'}, а не строку")
    budget = _Budget(max_steps)
    try:
        names = _boolean_names(vc.formula, boolean_variables, budget)
        encoder = _Encoder(names, budget)
        clauses = encoder.encode(vc.formula, negated=True)
        assignment = _dpll(clauses, budget)
        if assignment is None:
            return Proved()
        # Неопределённые флаги произвольны: оставшиеся дизъюнкты уже истинны.
        model = {name: assignment.get(number, False) for name, number in encoder.variables.items()}
        return Failed(model)
    except _Unsupported as error:
        return Unknown(str(error))
    except _LimitExceeded:
        return Unknown(f"исчерпан бюджет решателя: max_steps={max_steps}")
    except RecursionError:
        return Unknown("превышена допустимая глубина вложенности формулы")


def solve(
    vc: VC, *, boolean_variables: Iterable[str] = (), max_steps: int = 200_000,
) -> VCResult:
    """Интерфейс для UI: исходный идентификатор VC и его вердикт."""
    verdict = solve_verdict(
        vc, boolean_variables=boolean_variables, max_steps=max_steps,
    )
    return VCResult(vc.id, verdict)


__all__ = ["solve", "solve_verdict"]
