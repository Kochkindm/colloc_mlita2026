from dataclasses import dataclass
from collections.abc import Mapping

from core.classes import Program, VC, VCResult, Proved, Failed, Unknown
from core.parser import parse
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


def verify(source: str, *, backend: str = 'both', variable_types: Mapping[str, str] | None = None, timeout_ms: int = 5000, max_steps: int = 200000) -> Verification:
    if backend not in ('both', 'z3', 'sat'):
        raise ValueError('Unknown backend')
    types = dict(variable_types or {})
    if any(t not in ('int', 'real', 'rat', 'bool') for t in types.values()):
        raise ValueError('Unknown variable type')
    boolean_variables = {name for name, kind in types.items() if kind == 'bool'}
    if backend != 'sat':
        from core import z3_adapter
    program = parse(source)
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
        checks.append(Check(vc, z, s, verdict))
    statuses = {c.verdict for c in checks}
    verdict = next((v for v in ('Conflict', 'Failed', 'Unknown') if v in statuses), 'Proved')
    return Verification(program, checks, verdict)
