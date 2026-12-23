"""Request models. Unknown fields are rejected so nothing unexpected reaches the signed payload."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

ADDRESS_PATTERN = r"^qg[0-9a-f]{40}$"
MAX_AMOUNT = 1_000_000


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GenerateKeysRequest(StrictModel):
    overwrite: bool = False


class PrepareRequest(StrictModel):
    to: str = Field(pattern=ADDRESS_PATTERN, description="Receiver's Q-Guard address")
    amount: StrictInt = Field(ge=1, le=MAX_AMOUNT, description="Whole demo tokens")


class Transaction(StrictModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    version: Literal[1]
    chainId: StrictInt = Field(ge=1)
    sender: str = Field(alias="from", pattern=ADDRESS_PATTERN)
    to: str = Field(pattern=ADDRESS_PATTERN)
    amount: StrictInt = Field(ge=1, le=MAX_AMOUNT)
    nonce: str = Field(pattern=r"^[0-9a-f]{32}$")
    timestamp: StrictInt = Field(ge=0)

    def as_dict(self) -> dict:
        """The exact field set that was signed, with the wire name "from"."""
        return self.model_dump(by_alias=True)


class SignedTransactionRequest(StrictModel):
    tx: Transaction
    signature: str = Field(min_length=1, description="Base64 ML-DSA signature")


class VerifyRequest(SignedTransactionRequest):
    publicKey: str | None = Field(
        default=None, description="Base64 ML-DSA public key; defaults to the wallet's key"
    )


class QuantumRequest(StrictModel):
    experiment: Literal["superposition", "bell"] = "superposition"
    numQubits: StrictInt = Field(default=4, ge=1, le=8, description="Ignored for bell (always 2)")
    shots: StrictInt = Field(default=1024, ge=1, le=4096)

