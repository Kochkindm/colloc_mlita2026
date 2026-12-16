from keyword import iskeyword
from typing import Annotated, Literal
from unicodedata import normalize

from pydantic import BaseModel, Field, field_validator

Backend = Literal["both", "z3", "sat"]
VariableType = Literal["int", "real", "rat", "bool", "poly"]
Verdict = Literal["Proved", "Failed", "Unknown", "Conflict"]


class VerifyRequest(BaseModel):
    source: str = Field(min_length=1)
    backend: Backend = "both"
    variable_types: dict[str, VariableType] = Field(default_factory=dict)

    @field_validator("variable_types")
    @classmethod
    def normalize_names(cls, types: dict[str, VariableType]) -> dict[str, VariableType]:
        normalized: dict[str, VariableType] = {}
        for name, kind in types.items():
            identifier = normalize("NFKC", name)
            if not name.isidentifier() or iskeyword(name):
                raise ValueError(f"Недопустимое имя переменной «{name}».")
            if identifier in normalized and normalized[identifier] != kind:
                raise ValueError(f"Для переменной «{identifier}» указаны разные типы.")
            normalized[identifier] = kind
        return normalized


class Example(BaseModel):
    id: str
    label: str
    source: str
    variable_types: dict[str, VariableType] = Field(default_factory=dict)


class ProvedResult(BaseModel):
    verdict: Literal["Proved"] = "Proved"


class FailedResult(BaseModel):
    verdict: Literal["Failed"] = "Failed"
    model: dict[str, str]


class UnknownResult(BaseModel):
    verdict: Literal["Unknown"] = "Unknown"
    reason: str


SolverResult = Annotated[
    ProvedResult | FailedResult | UnknownResult, Field(discriminator="verdict")
]


class CheckResponse(BaseModel):
    id: str
    description: str
    formula: str
    line: int | None
    verdict: Verdict
    z3: SolverResult | None
    sat: SolverResult | None


class VerifyResponse(BaseModel):
    program: str
    verdict: Verdict
    failed_source_lines: list[int]
    checks: list[CheckResponse]


class Issue(BaseModel):
    message: str
    line: int | None = None
    column: int | None = None


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class VerificationError(BaseModel):
    detail: Issue | list[ValidationIssue]
