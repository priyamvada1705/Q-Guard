from fastapi import APIRouter, Request

from app.crypto import mldsa
from app.quantum import rng

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(request: Request) -> dict:
    state = request.app.state
    wallet = state.wallets.load()
    blockchain = state.ledger.status()
    all_ok = wallet is not None and blockchain["connected"] and blockchain["error"] is None
    return {
        "status": "ok" if all_ok else "degraded",
        "mldsa": {
            "ready": True,
            "algorithm": mldsa.ALGORITHM,
            "walletReady": wallet is not None,
            "walletAddress": wallet.address if wallet else None,
        },
        "blockchain": blockchain,
        "quantum": {"ready": True, "source": "simulator", "backend": rng.BACKEND_NAME},
    }
