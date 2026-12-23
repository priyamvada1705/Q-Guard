from fastapi import APIRouter

from app.quantum.rng import run_experiment
from app.schemas import QuantumRequest

router = APIRouter(prefix="/api/quantum", tags=["quantum"])


@router.post("/random")
def quantum_random(body: QuantumRequest | None = None) -> dict:
    body = body or QuantumRequest()
    return run_experiment(body.experiment, body.numQubits, body.shots)
