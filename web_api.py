from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from core.parser import ParseError
from core.vc import VCGenerationError
from verifier import Verification, verify
from web_server.contracts import (
    Example,
    Issue,
    VariableType,
    VerificationError,
    VerifyRequest,
    VerifyResponse,
)
from web_server.presentation import verification_response

ROOT = Path(__file__).resolve().parent
PROGRAMS = {
    "nzer_n_b": "NZER_N_B",
    "poz_z_d": "POZ_Z_D",
    "com_nn_d": "COM_NN_D",
    "boolean_flags": "Булевы флаги",
}
VARIANTS = {"correct": "корректный", "broken": "с ошибкой", "loop": "с циклом"}

app = FastAPI(title="Верификатор программ")
# Z3Py по умолчанию использует общий контекст.
verify_lock = Lock()


@app.get("/api/examples")
def examples() -> list[Example]:
    items = []
    for folder, title in PROGRAMS.items():
        variable_types: dict[str, VariableType] = {}
        if folder == "boolean_flags":
            variable_types["flag"] = "bool"
        for variant, label in VARIANTS.items():
            path = ROOT / "programs" / folder / f"{variant}.py"
            if not path.is_file():
                continue
            items.append(
                Example(
                    id=f"{folder}/{variant}",
                    label=f"{title} · {label}",
                    source=path.read_text(encoding="utf-8-sig"),
                    variable_types=variable_types,
                )
            )
    return items


def _run_verifier(request: VerifyRequest) -> Verification:
    try:
        with verify_lock:
            return verify(
                request.source, backend=request.backend, variable_types=request.variable_types
            )
    except ParseError as error:
        issue = Issue(message=error.msg, line=error.lineno, column=error.offset)
        raise HTTPException(422, detail=issue.model_dump()) from error
    except (VCGenerationError, ValueError) as error:
        raise HTTPException(422, detail=Issue(message=str(error)).model_dump()) from error


@app.post("/api/verify", responses={422: {"model": VerificationError}})
def verify_source(request: VerifyRequest) -> VerifyResponse:
    try:
        return verification_response(_run_verifier(request))
    except RecursionError as error:
        issue = Issue(message="Формула или программа слишком сложна для проверки.")
        raise HTTPException(422, detail=issue.model_dump()) from error


dist = ROOT / "web" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
