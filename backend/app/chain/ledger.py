"""Client for the QGuardLedger smart contract, using web3.py.

This is the only module that talks to the blockchain. It:
- loads the contract address and ABI written by blockchain/scripts/deploy.js,
- sends recordTransaction calls signed with the recorder account's key,
- reads transaction history back from TransactionRecorded event logs.
"""

import json
import threading
from dataclasses import dataclass
from pathlib import Path

from eth_account import Account
from eth_utils import keccak
from web3 import Web3
from web3.exceptions import ContractCustomError, ContractLogicError, Web3Exception

ALGORITHM_IDS = {"ML-DSA-65": 1}
ALGORITHM_NAMES = {value: name for name, value in ALGORITHM_IDS.items()}


class ChainUnavailableError(Exception):
    """The node cannot be reached, or the contract is not deployed on it."""


class ChainRejectedError(Exception):
    """The contract refused the transaction (it reverted)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class _Deployment:
    address: str
    chain_id: int
    network: str
    from_block: int
    contract: object
    error_names: dict  # 4-byte selector (hex) -> custom error name


class LedgerClient:
    def __init__(self, rpc_url: str, deployment_file: Path, recorder_private_key: str | None):
        self.rpc_url = rpc_url
        self.deployment_file = deployment_file
        self.w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 10}))
        self._account = Account.from_key(recorder_private_key) if recorder_private_key else None
        self._send_lock = threading.Lock()  # one transaction at a time keeps nonces in order
        self._cached: tuple[float, _Deployment] | None = None

    # ---------- loading the deployed contract ----------

    def _deployment(self) -> _Deployment:
        if not self.deployment_file.is_file():
            raise ChainUnavailableError(
                "Contract not deployed: run `npm run deploy:local` in blockchain/."
            )
        mtime = self.deployment_file.stat().st_mtime
        if self._cached is None or self._cached[0] != mtime:
            data = json.loads(self.deployment_file.read_text(encoding="utf-8"))
            address = Web3.to_checksum_address(data["address"])
            contract = self.w3.eth.contract(address=address, abi=data["abi"])
            error_names = {
                "0x" + keccak(text=_error_signature(item)).hex()[:8]: item["name"]
                for item in data["abi"]
                if item.get("type") == "error"
            }
            deployment = _Deployment(
                address=address,
                chain_id=int(data["chainId"]),
                network=data.get("network", "unknown"),
                from_block=int(data.get("blockNumber", 0)),
                contract=contract,
                error_names=error_names,
            )
            self._cached = (mtime, deployment)
        deployment = self._cached[1]
        with _rpc_errors():
            if self.w3.eth.get_code(deployment.address) in (b"", b"\x00"):
                raise ChainUnavailableError(
                    "No contract at the deployed address. The node was probably restarted: "
                    "run `npm run deploy:local` again."
                )
        return deployment

    # ---------- read operations ----------

    def status(self) -> dict:
        """Never raises; reports what is and is not working."""
        info = {
            "connected": False,
            "rpcUrl": self.rpc_url,
            "network": None,
            "chainId": None,
            "contractAddress": None,
            "blockNumber": None,
            "recordCount": None,
            "recorderConfigured": self._account is not None,
            "recorderAuthorized": False,
            "error": None,
        }
        try:
            with _rpc_errors():
                info["blockNumber"] = self.w3.eth.block_number
                info["chainId"] = self.w3.eth.chain_id
                info["connected"] = True
            deployment = self._deployment()
            contract = deployment.contract
            with _rpc_errors():
                info["network"] = deployment.network
                info["contractAddress"] = deployment.address
                info["recordCount"] = contract.functions.recordCount().call()
                recorder = contract.functions.recorder().call()
            info["recorderAuthorized"] = bool(self._account and self._account.address == recorder)
            if self._account and not info["recorderAuthorized"]:
                info["error"] = "RECORDER_PRIVATE_KEY is not the contract's recorder account."
        except ChainUnavailableError as exc:
            info["error"] = str(exc)
        return info

    def chain_id(self) -> int:
        return self._deployment().chain_id

    def is_recorded(self, digest: str) -> bool:
        deployment = self._deployment()
        with _rpc_errors():
            return deployment.contract.functions.isRecorded(_bytes32(digest)).call()

    def history(self, limit: int = 20, offset: int = 0) -> dict:
        deployment = self._deployment()
        contract = deployment.contract
        with _rpc_errors():
            logs = list(contract.events.TransactionRecorded.get_logs(from_block=deployment.from_block))
            logs.sort(key=lambda log: log["args"]["recordId"], reverse=True)  # newest first
            items = [self._history_item(contract, log) for log in logs[offset : offset + limit]]
        return {"items": items, "total": len(logs), "limit": limit, "offset": offset}

    @staticmethod
    def _history_item(contract, log) -> dict:
        record_id = log["args"]["recordId"]
        record = contract.functions.getRecord(record_id).call()
        digest, sender, receiver, amount, pk_hash, sig_hash, algorithm, recorded_at = record
        return {
            "recordId": record_id,
            "from": sender,
            "to": receiver,
            "amount": amount,
            "digest": Web3.to_hex(digest),
            "publicKeyHash": Web3.to_hex(pk_hash),
            "signatureHash": Web3.to_hex(sig_hash),
            "algorithm": ALGORITHM_NAMES.get(algorithm, f"unknown({algorithm})"),
            "timestamp": recorded_at,
            "txHash": Web3.to_hex(log["transactionHash"]),
            "blockNumber": log["blockNumber"],
            # Only the backend's recorder can write, and it records only after ML-DSA
            # verification succeeds, so every on-chain record was verified off-chain.
            "verified": True,
        }

    # ---------- write operation ----------

    def record(
        self,
        digest: str,
        sender: str,
        receiver: str,
        amount: int,
        public_key_hash: str,
        signature_hash: str,
        algorithm: str = "ML-DSA-65",
    ) -> dict:
        if self._account is None:
            raise ChainUnavailableError("RECORDER_PRIVATE_KEY is not set in backend/.env.")
        deployment = self._deployment()
        call = deployment.contract.functions.recordTransaction(
            _bytes32(digest),
            sender,
            receiver,
            amount,
            _bytes32(public_key_hash),
            _bytes32(signature_hash),
            ALGORITHM_IDS[algorithm],
        )
        with self._send_lock, _rpc_errors(deployment.error_names):
            tx = call.build_transaction(
                {
                    "from": self._account.address,
                    "nonce": self.w3.eth.get_transaction_count(self._account.address, "pending"),
                    "chainId": deployment.chain_id,
                }
            )
            signed = self._account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
        if receipt["status"] != 1:
            raise ChainRejectedError("Transaction reverted on-chain.")
        events = deployment.contract.events.TransactionRecorded().process_receipt(receipt)
        return {
            "recordId": events[0]["args"]["recordId"],
            "txHash": Web3.to_hex(tx_hash),
            "blockNumber": receipt["blockNumber"],
            "gasUsed": receipt["gasUsed"],
            "contractAddress": deployment.address,
        }


def _bytes32(hex_value: str) -> bytes:
    raw = bytes.fromhex(hex_value.removeprefix("0x"))
    if len(raw) != 32:
        raise ValueError(f"Expected 32 bytes, got {len(raw)}")
    return raw


def _error_signature(abi_item: dict) -> str:
    return f"{abi_item['name']}({','.join(i['type'] for i in abi_item.get('inputs', []))})"


class _rpc_errors:
    """Translate web3/network exceptions into the two errors the API layer understands."""

    def __init__(self, error_names: dict | None = None):
        self.error_names = error_names or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc is None or isinstance(exc, (ChainUnavailableError, ChainRejectedError)):
            return False
        if isinstance(exc, ContractCustomError):
            data = exc.data if isinstance(exc.data, str) else str(exc.data)
            name = self.error_names.get(data[:10], "unknown custom error")
            raise ChainRejectedError(f"Contract rejected the transaction: {name}") from exc
        if isinstance(exc, ContractLogicError):
            raise ChainRejectedError(f"Contract rejected the transaction: {exc}") from exc
        if isinstance(exc, (OSError, Web3Exception, TimeoutError)):
            raise ChainUnavailableError(f"Blockchain node unavailable: {exc}") from exc
        return False
