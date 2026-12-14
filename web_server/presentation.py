from typing import cast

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
    Variable,
    VCResult,
)
from verifier import Verification

from .contracts import (
    CheckResponse,
    FailedResult,
    ProvedResult,
    SolverResult,
    UnknownResult,
    Verdict,
    VerifyResponse,
)

LOGIC_OPERATORS = {"and": "∧", "or": "∨", "=>": "→"}


def _format_formula(node: Expr | Formula) -> str:
    match node:
        case Variable(name):
            return name
        case Constant(value) | BoolConstant(value):
            return str(value)
        case BinaryOp(op, left, right) | Comparison(op, left, right):
            return f"({_format_formula(left)} {op} {_format_formula(right)})"
        case UnaryOp(op, operand):
            return f"({op}{_format_formula(operand)})"
        case BoolOp(op, operands):
            operator = LOGIC_OPERATORS.get(op, op)
            return "(" + f" {operator} ".join(map(_format_formula, operands)) + ")"
        case Not(operand):
            return f"¬{_format_formula(operand)}"
        case Quantifier(kind, variables, body):
            symbol = "∀" if kind == "forall" else "∃"
            return f"({symbol}{', '.join(variables)}. {_format_formula(body)})"
        case Call(function, args):
            return f"{_format_formula(function)}({', '.join(map(_format_formula, args))})"
        case Attribute(owner, name):
            return f"{_format_formula(owner)}.{name}"
    raise TypeError(f"Неизвестный узел формулы: {type(node).__name__}")


def _solver_result(answer: VCResult | None) -> SolverResult | None:
    if answer is None:
        return None
    match answer.verdict:
        case Proved():
            return ProvedResult()
        case Failed(model):
            return FailedResult(model={name: str(value) for name, value in model.items()})
        case Unknown(reason):
            return UnknownResult(reason=reason)
    raise TypeError(f"Неизвестный вердикт: {type(answer.verdict).__name__}")


def verification_response(result: Verification) -> VerifyResponse:
    return VerifyResponse(
        program=result.program.name,
        verdict=cast(Verdict, result.verdict),
        failed_source_lines=result.failed_source_lines,
        checks=[
            CheckResponse(
                id=check.vc.id,
                description=check.vc.description,
                formula=_format_formula(check.vc.formula),
                line=check.vc.source_line,
                verdict=cast(Verdict, check.verdict),
                z3=_solver_result(check.z3),
                sat=_solver_result(check.sat),
            )
            for check in result.checks
        ],
    )
