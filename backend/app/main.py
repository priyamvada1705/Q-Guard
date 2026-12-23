"""Q-Guard FastAPI application.

Run from the backend/ folder:
    .venv\\Scripts\\python -m uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.archive import SignatureArchive
from app.chain.ledger import LedgerClient
from app.config import Settings, load_settings
from app.errors import register_error_handlers
from app.routers import health, keys, quantum, transactions
from app.wallet import WalletStore


def create_app(settings: Settings | None = None, ledger=None) -> FastAPI:
    """`ledger` can be replaced in tests by an object with the same methods."""
    settings = settings or load_settings()
    app = FastAPI(title="Q-Guard API", version="0.1.0")

    app.state.settings = settings
    app.state.wallets = WalletStore(settings.key_dir)
    app.state.archive = SignatureArchive(settings.data_dir)
    app.state.ledger = ledger or LedgerClient(
        settings.rpc_url, settings.deployment_file, settings.recorder_private_key
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    register_error_handlers(app)
    for module in (health, keys, transactions, quantum):
        app.include_router(module.router)
    return app


app = create_app()
