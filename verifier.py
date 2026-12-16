from dataclasses import dataclass, replace
from fractions import Fraction
from functools import partial
from collections.abc import Mapping

from core.classes import (
    Assert, Assign, Assume, BinaryOp, Constant, Failed, If, Program, Proved,
    Return, Unknown, Variable, VC, VCResult, While,
)
from core.wp import free_vars, substitute, substitute_expr
from core.parser import POLY_FIELDS, parse
from core.vc import generate
from core import sat_solver


@dataclass(frozen=True)
class Check:
    vc: VC
    z3: VCResult | None
    sat: VCResult | None
    verdict: str


@dataclass(frozen=True)
class Verification:
    program: Program
    checks: list[Check]
    verdict: str

    @property
    def failed_source_lines(self) -> list[int]:
        """Return the unique one-based source lines for failed checks."""
        lines: set[int] = set()
        for check in self.checks:
            line = check.vc.source_line
            if check.verdict == 'Failed' and line is not None:
                lines.add(line)
        return sorted(lines)


def _failure_line(program, vc, model, solve_condition):
    values = {}
    for name, value in model.items():
        if isinstance(value, (bool, int)):
            values[name] = Constant(value)
        elif isinstance(value, str):
            try:
                ratio = Fraction(value)
            except (ValueError, ZeroDivisionError):
                continue
            values[name] = BinaryOp('/', Constant(ratio.numerator), Constant(ratio.denominator))

    pending = list(reversed(program.body))
    while pending:
        command = pending.pop()
        if isinstance(command, Return):
            return command.source_line
        if isinstance(command, While):
            return command.invariant_line
        if isinstance(command, Assign) and isinstance(command.target, Variable):
            values[command.target.name] = substitute_expr(command.value, values)
            continue
        if not isinstance(command, (If, Assert, Assume)):
            return None
        condition = substitute(command.condition, values)
        if free_vars(condition):
            return None
        answer = solve_condition(replace(vc, formula=condition)).verdict
        if isinstance(answer, Unknown):
            return None
        if isinstance(command, If):
            branch = command.then_body if isinstance(answer, Proved) else command.else_body
            pending.extend(reversed(branch))
        elif isinstance(answer, Failed):
            return command.source_line if isinstance(command, Assert) else None
    return None


def verify(source: str, *, backend: str = 'both', variable_types: Mapping[str, str] | None = None, timeout_ms: int = 5000, max_steps: int = 200000) -> Verification:
    if backend not in ('both', 'z3', 'sat'):
        raise ValueError('Unknown backend')
    types = dict(variable_types or {})
    if any(t not in ('int', 'real', 'rat', 'bool', 'poly') for t in types.values()):
        raise ValueError('Unknown variable type')
    boolean_variables = {name for name, kind in types.items() if kind == 'bool'}
    if backend != 'sat':
        from core import z3_adapter
    poly_params = frozenset(name for name, kind in types.items() if kind == 'poly')
    program = parse(source, poly_params=poly_params)
    for name in poly_params:
        del types[name]
        for field in POLY_FIELDS:
            key = f'{name}.{field}'
            if key in types:
                raise ValueError(f'Тип коэффициента {key} задаётся автоматически')
            types[key] = 'int'
    checks = []
    for vc in generate(program):
        z = z3_adapter.solve(vc, variable_types=types, timeout_ms=timeout_ms) if backend != 'sat' else None
        s = sat_solver.solve(vc, boolean_variables=boolean_variables, max_steps=max_steps) if backend != 'z3' else None
        known = [type(r.verdict) for r in (z, s) if r is not None and not isinstance(r.verdict, Unknown)]
        if Proved in known and Failed in known:
            verdict = 'Conflict'
        elif Failed in known:
            verdict = 'Failed'
        elif Proved in known:
            verdict = 'Proved'
        else:
            verdict = 'Unknown'
        if verdict == 'Failed' and vc.id == 'program_correctness':
            if z and isinstance(z.verdict, Failed):
                model = z.verdict.model
                solve_condition = partial(z3_adapter.solve, variable_types=types, timeout_ms=timeout_ms)
            else:
                model = s.verdict.model
                solve_condition = partial(sat_solver.solve, boolean_variables=boolean_variables, max_steps=max_steps)
            line = _failure_line(program, vc, model, solve_condition)
            if line is not None:
                vc = replace(vc, source_line=line)
        checks.append(Check(vc, z, s, verdict))
    statuses = {c.verdict for c in checks}
    verdict = next((v for v in ('Conflict', 'Failed', 'Unknown') if v in statuses), 'Proved')
    return Verification(program, checks, verdict)
