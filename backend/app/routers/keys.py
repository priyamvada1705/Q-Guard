from fastapi import APIRouter, Request

from app.errors import ApiError
from app.schemas import GenerateKeysRequest
from app.wallet import WalletExistsError

router = APIRouter(prefix="/api", tags=["wallet"])


@router.get("/wallet")
def get_wallet(request: Request) -> dict:
    wallet = request.app.state.wallets.load()
    if wallet is None:
        raise ApiError(404, "NO_WALLET", "No wallet yet. Generate an ML-DSA key pair first.")
    return wallet.public_info()


@router.post("/keys/generate", status_code=201)
def generate_keys(request: Request, body: GenerateKeysRequest | None = None) -> dict:
    overwrite = body.overwrite if body else False
    try:
        wallet = request.app.state.wallets.generate(overwrite=overwrite)
    except WalletExistsError:
        raise ApiError(
            409, "WALLET_EXISTS", "A wallet already exists. Send {\"overwrite\": true} to replace it."
        )
    return wallet.public_info()
