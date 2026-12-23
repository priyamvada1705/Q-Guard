# Q-Guard demo script (about 5 minutes)

Before the demo, run `scripts\start.ps1` and open <http://localhost:5173>. If the
wallet should be created live, delete `backend\keys\` first.

## 1. The problem (30 s)

Today's blockchain signatures (ECDSA) can be broken by a large quantum computer
running Shor's algorithm. Q-Guard signs wallet transactions with **ML-DSA-65**,
the post-quantum signature standard NIST published as FIPS 204.

## 2. Dashboard (30 s)

- All three modules are green: ML-DSA, blockchain (local chain 31337, contract address) and Qiskit.
- The record count comes straight from the smart contract.

## 3. Keys and signing (1 min)

1. In **Security Lab**, click **Generate ML-DSA Key Pair**. Point out the sizes: public key 1,952 bytes,
   signature 3,309 bytes (an ECDSA signature is about 65 bytes).
2. In **Send Transaction**, enter a receiver (or click **Random demo address**) and an amount.
   Click **Continue to Verification**. The transaction is signed and self-verified.

## 4. Tamper tests (1 min)

Back in **Security Lab**:

1. Click **Verify original**: it **passes**.
2. Run the three tamper tests (amount to 9999, a different receiver, one corrupted signature
   byte). Each **fails** verification.
3. Click **Submit tampered to blockchain**. The backend refuses it with 400 and nothing reaches the chain.
4. Click **Submit to Blockchain**. It is recorded, and the record id and transaction hash appear.
5. Click **Submit again (replay test)**. It is refused with 409 as a duplicate. The contract would also revert.

## 5. History (30 s)

**Transaction History** reads the records back from the contract: digest, sender, receiver,
amount, and hashes of the ML-DSA public key and signature. The full signature is too large to
store cheaply on-chain, so it is archived off-chain. The stored hash proves which one was used.

## 6. Quantum Lab (1 min)

1. **Superposition**, 4 qubits: each Hadamard gate puts a qubit in an equal mix of 0 and 1.
   All 16 outcomes appear close to the dashed ideal line, and the measured bits are random.
2. **Bell state**: the two qubits are entangled, so only `00` and `11` are ever measured.

Say clearly: this runs on Qiskit's **simulator**, not quantum hardware. It demonstrates the
quantum behaviour that motivates post-quantum cryptography. It does not secure the transactions.

## 7. Honest limits (30 s)

- Solidity does not verify ML-DSA. The backend verifies the signature, and the contract only
  accepts records from that one authorised recorder.
- The Ethereum transaction that writes the record is still ECDSA-signed.
- Keys are held by the backend for the demo.

Next steps: on-chain or zero-knowledge verification of ML-DSA, and client-side key custody.
