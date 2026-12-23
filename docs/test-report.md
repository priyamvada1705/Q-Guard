# Q-Guard test report

Date: 2026-12-23. Commit tested: `d4ccd25` (branch `integration`).

All results below come from a **fresh clone** of the repository. It was set up and
started only with `scripts\setup.ps1` and `scripts\start.ps1`.

Environment:

- Windows 11 Home
- Node.js 24.16.0 and npm 11.13.0
- Python 3.11.7
- Microsoft Edge (headless) for the browser test

## Summary

| Suite | Command | Result |
|---|---|---|
| Setup script | `scripts\setup.ps1` | Exit 0, all steps completed |
| Start script | `scripts\start.ps1` | Node, deploy, backend and frontend up; "Q-Guard is running" |
| Smart contract | `npm test` in `blockchain/` | **8 passing** |
| Backend | `python -m pytest` in `backend/` | **64 passed**, including 2 live-chain tests against the running node |
| Frontend lint | `npm run lint` in `frontend/` | Exit 0, no warnings |
| Frontend build | `npm run build` in `frontend/` | Exit 0 |
| Browser end-to-end | `npm test` in `e2e/` | **22/22 checks passed** (23/23 on the first run, which also generates the wallet) |
| Independent chain audit | Audit script, see below | **31/31 checks passed** |

## Smart contract (`QGuardLedger.sol`)

- starts with the deployer as owner and recorder, and no records
- stores every field of a recorded transaction
- emits `TransactionRecorded` with the record id and details
- rejects records from any account other than the recorder
- rejects the same transaction digest twice (replay protection)
- rejects incomplete or inconsistent records
- lets only the owner change the recorder
- reverts when reading a record that does not exist

## Backend (pytest)

| File | Covers |
|---|---|
| `test_mldsa.py` | ML-DSA-65 key and signature sizes, sign and verify round-trip, rejection of a modified message, corrupted signature, another key's signature, wrong-length input and a different context |
| `test_canonical.py` | Canonical JSON is independent of key order, digest format, address derivation |
| `test_api.py` | Every endpoint, including: no secret key in any response, overwrite protection, readable validation messages, tampered and replayed submissions, wrong sender and chain, 503 when the chain is down, history paging |
| `test_quantum.py` | Superposition and Bell circuits, count totals, Bell outcomes limited to 00/11, request limits |
| `test_ledger_live.py` | Recording and reading back from events, and contract-level duplicate rejection, on a running Hardhat node (skipped when no node is running) |

## Browser end-to-end (all five pages, real backend and chain)

- **Dashboard:** live backend status, local chain label, wallet address, recent on-chain transactions.
- **Send Transaction:** inline rejection of an empty or malformed receiver; transaction signed with ML-DSA and self-verified.
- **Security Lab:**
  - the original signature verifies
  - changed amount, changed receiver and a corrupted signature byte are all rejected
  - the backend refuses a tampered transaction before it reaches the chain
  - the genuine transaction is recorded
  - a replay is rejected
  - the transaction hash shown in the UI is a successful transaction on the chain
- **Transaction History:** the new record is first, with the same transaction hash, amount and verification badge.
- **Quantum Lab:** 16 outcome bars for 4 qubits, random bits and circuit diagram shown; the Bell state measures only `00` and `11`.
- **Whole run:** no unexpected browser console errors. The intentional 400 and 409 responses are excluded.

## Independent chain audit

This check does not trust API status codes. A separate Python script reads the
chain directly through web3 and calls `pqcrypto` itself.

1. **A 201 means the transaction is on-chain.**
   - The receipt exists with status 1 and was sent to the ledger address.
   - The record count grew by exactly 1.
   - The stored digest, sender, receiver, amount, signature hash and public-key hash match values recomputed from the signed transaction.
2. **ML-DSA verification is real.**
   - `pqcrypto` accepts the API's signature on its own.
   - A changed amount and a flipped bit are rejected.
   - The API answers correctly for 4 variants.
   - The verify endpoint is confirmed to call `ml_dsa_65.verify`.
3. **The 400 is the tampered-signature rejection.**
   - The response is `INVALID_SIGNATURE`.
   - The record count is unchanged and the tampered digest is absent.
   - Malformed input returns 422, not 400.
4. **The 409 is the replay rejection.**
   - The response is `DUPLICATE_TRANSACTION` and the count is unchanged.
   - The contract itself also reverts on a duplicate digest.
5. **Quantum values come from a Qiskit circuit.**
   - `StatevectorSampler` is executed, on a circuit of 4 H gates followed by 4 measurements.
   - The counts are consistent with a uniform distribution (chi-square 18.8 < 37.7, 15 degrees of freedom).
   - Two runs produce different bits.
   - The Bell state never gives `01` or `10`.
   - The output is labelled as a simulator.
6. **History matches the chain.**
   - The API total, the contract's `recordCount` and the number of events are all 8.
   - Every item matches the events, the contract storage and the receipts.

## Not verified

- A second, clean Windows machine. All runs used one laptop, with a fresh clone and freshly installed dependencies.
- macOS or Linux. The scripts are for Windows only; the manual steps should work but were not run.
- Real quantum hardware. Only the Qiskit simulator is used.
- A public testnet. Only the local Hardhat chain was used.
