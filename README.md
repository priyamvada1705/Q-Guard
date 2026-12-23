# Q-Guard: Quantum-Safe Blockchain Wallet

Q-Guard is a demo wallet that signs transactions with **ML-DSA-65** (FIPS 204), a
post-quantum digital signature scheme. It verifies those signatures in a FastAPI
backend and records each verified transaction on an Ethereum smart contract.
A separate **Quantum Lab** runs Qiskit circuits to show superposition,
entanglement and quantum randomness.

Built for the IIT Hyderabad Blockchain Hackathon.

## What it does

| Page | What happens |
|---|---|
| Dashboard | Live status of the ML-DSA module, the blockchain connection and Qiskit. Shows wallet address, record count and latest transactions. |
| Send Transaction | Enter a receiver and amount. The backend builds the transaction and signs it with the wallet's ML-DSA-65 secret key. |
| Security Lab | Generate a key pair and inspect the signed transaction. Run tamper tests (changed amount, changed receiver, corrupted signature byte), submit a genuine or tampered transaction, and replay a recorded one. |
| Quantum Lab | Run a superposition or Bell-state circuit on the Qiskit simulator. Shows measured counts against the ideal distribution and the random bits produced. |
| Transaction History | Transactions read back from the smart contract: block, digest, sender, receiver, amount and hashes of the public key and signature. |

## Architecture

```
React (Vite, :5173)
   |  /api  (Vite dev proxy)
   v
FastAPI (:8000)
   |-- ML-DSA-65 keygen / sign / verify      (pqcrypto)
   |-- Qiskit circuits                       (StatevectorSampler simulator)
   |-- web3.py --JSON-RPC--> Hardhat node (:8545)
                               |
                               v
                         QGuardLedger.sol
```

The flow for one transaction:

1. **Prepare.** The backend builds `{version, chainId, from, to, amount, nonce, timestamp}`
   and serialises it as canonical JSON (sorted keys, no whitespace). It then signs
   it with ML-DSA-65 using the context string `Q-Guard-tx-v1`.
2. **Verify.** Anyone can post the transaction, signature and public key to
   `/api/transactions/verify`. Any change to a field, the signature or the key
   makes verification fail.
3. **Submit.** The backend verifies the signature again. It rejects a sender other than
   the wallet (400), an invalid signature (400), the wrong chain (400) or an
   already-recorded digest (409). Only then does it call
   `QGuardLedger.recordTransaction`.
4. **Record.** The contract stores the SHA-256 digest, the sender and receiver
   addresses, the amount, `sha256(publicKey)` and `sha256(signature)`. It rejects a
   digest that is already recorded. The full 3,309-byte signature is kept
   off-chain in `backend/data/signed_transactions.jsonl`.

A Q-Guard address is `qg` followed by the first 40 hex characters of
`sha256(ML-DSA public key)`.

## Security model (what is and is not quantum-safe)

| Component | Quantum-resistant? | Notes |
|---|---|---|
| Wallet transaction signature | **Yes**: ML-DSA-65 | Verified by the backend before recording. |
| Transaction digest, key and signature hashes | SHA-256 | Considered adequate against known quantum attacks at this output size. |
| On-chain verification | **No** | Solidity does **not** verify ML-DSA. The contract trusts one `recorder` account (the backend) to submit only verified transactions. |
| Ethereum transaction that writes the record | **No**: ECDSA (secp256k1) | The backend's recorder account signs it, as with any Ethereum transaction. |
| Wallet key storage | Demo only | Keys are generated and held by the backend in `backend/keys/` (git-ignored). This is a custodial demo, not a production wallet. |
| Quantum Lab randomness | Simulated | Qiskit's `StatevectorSampler` runs on a classical computer using pseudo-random sampling. It is **not** hardware quantum randomness, and it does not secure transactions. Its purpose is to demonstrate quantum behaviour. |

## Requirements

- Windows 10 or 11 with PowerShell 5.1 or later
- [Node.js](https://nodejs.org/) 22 or later (tested with npm 11)
- [Python 3.11](https://www.python.org/downloads/) with the `py` launcher
- Microsoft Edge or Google Chrome (only for the browser end-to-end test)

## Quick start (Windows)

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1   # once
powershell -ExecutionPolicy Bypass -File scripts\start.ps1   # every time
```

`setup.ps1` does the following:

- installs the Hardhat, frontend and e2e packages with `npm ci`
- compiles the contract
- creates `backend\.venv` with Python 3.11 and installs `requirements.txt`
- copies `backend\.env.example` to `backend\.env`

`start.ps1` does the following:

- opens a Hardhat node window
- deploys `QGuardLedger`, which writes `blockchain\deployments\localhost.json`
- opens the backend and frontend windows
- waits until all three ports answer

Then open <http://localhost:5173>.

The first start after setup can take a few minutes while Python compiles Qiskit
and web3. To stop, close the three `Q-Guard:` windows. The Hardhat chain lives in
memory, so each start begins with a fresh contract and an empty history. The
wallet in `backend\keys\` is kept.

## Manual start (four terminals)

```powershell
# 1. Blockchain node
cd blockchain
npm run node

# 2. Deploy the contract (each time the node restarts)
cd blockchain
npm run deploy:local

# 3. Backend
cd backend
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000

# 4. Frontend
cd frontend
npm run dev
```

API docs (Swagger UI) are at <http://127.0.0.1:8000/docs>.

> Opening `http://127.0.0.1:8545` in a browser shows
> `-32700 Parse error: Unexpected end of JSON input`. This is expected. The node
> only accepts JSON-RPC POST requests, and a browser sends an empty GET.

## Configuration

`backend\.env` (created from `.env.example`) holds these settings:

| Variable | Default | Purpose |
|---|---|---|
| `RPC_URL` | `http://127.0.0.1:8545` | Hardhat JSON-RPC endpoint |
| `RECORDER_PRIVATE_KEY` | Hardhat test account #0 | Account that writes to the contract. **This key is public; use it only on a local chain.** |
| `DEPLOYMENT_FILE` | `../blockchain/deployments/localhost.json` | Contract address and ABI written by the deploy script |
| `KEY_DIR` / `DATA_DIR` | `keys` / `data` | ML-DSA wallet keys and the signature archive (both git-ignored) |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | CORS origin, only needed without the Vite proxy |

## Tests

```powershell
# Smart contract (8 tests)
cd blockchain
npm test

# Backend: ML-DSA, encoding, API, quantum (64 tests)
# The 2 live-chain tests skip unless a Hardhat node is running.
cd backend
.\.venv\Scripts\python -m pytest

# Frontend lint and production build
cd frontend
npm run lint
npm run build

# Browser end-to-end test of all five pages (needs start.ps1 running)
cd e2e
npm test                               # Edge
$env:BROWSER = 'chrome'; npm test      # Chrome
```

Results from the last full run are in [docs/test-report.md](docs/test-report.md).

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Status of ML-DSA, blockchain (contract, chain id, record count) and Qiskit |
| GET | `/api/wallet` | Wallet address and public key (never the secret key) |
| POST | `/api/keys/generate` | Create an ML-DSA-65 key pair. Returns 409 if a wallet exists, unless `{"overwrite": true}` is sent. |
| POST | `/api/transactions/prepare` | `{to, amount}`. Returns the transaction, digest, signature and public key. |
| POST | `/api/transactions/verify` | `{tx, signature, publicKey?}`. Returns `{valid, digest, reason}`. |
| POST | `/api/transactions/submit` | `{tx, signature}`. Re-verifies, then records on-chain. Returns 201 with block and transaction hash. |
| GET | `/api/transactions?limit=20&offset=0` | History read from the contract, newest first (limit 1–100) |
| POST | `/api/quantum/random` | `{experiment: "superposition" \| "bell", numQubits, shots}` |

Errors use the shape `{"error": {"code", "message", "details"}}`. Codes include
`VALIDATION_ERROR` (422), `NO_WALLET` (404), `WALLET_EXISTS` (409),
`SENDER_MISMATCH`, `INVALID_TRANSACTION`, `INVALID_SIGNATURE` and `CHAIN_MISMATCH`
(all 400), `DUPLICATE_TRANSACTION` and `CHAIN_REJECTED` (409), and
`CHAIN_UNAVAILABLE` (503).

## Project structure

```
blockchain/   Hardhat project: QGuardLedger.sol, tests, deploy script
backend/      FastAPI app
  app/crypto/     ML-DSA wrapper, canonical encoding, addresses
  app/chain/      web3.py client for QGuardLedger
  app/quantum/    Qiskit experiments
  app/routers/    HTTP endpoints
  tests/          pytest suite
frontend/     React + Vite user interface
e2e/          Browser end-to-end test (playwright-core)
scripts/      setup.ps1 and start.ps1 for Windows
docs/         Test report and demo script
```

## Known limitations

- The backend is a trusted recorder. The contract cannot check ML-DSA
  signatures itself.
- Wallet keys are custodial and stored unencrypted on the backend machine.
- Amounts are demo units. No token or balance is transferred.
- The Hardhat chain is in memory and resets on restart.
- Quantum Lab output comes from a simulator, not quantum hardware.
- Scripts are written for Windows. On macOS or Linux, use the manual steps with
  `.venv/bin/python`.

## Team

- **Priya**: frontend design and React UI
- **Nesta**: FastAPI backend and ML-DSA integration
- **Varshitha**: Qiskit Quantum Lab
- **Bindu**: Solidity smart contract, Hardhat and system integration
