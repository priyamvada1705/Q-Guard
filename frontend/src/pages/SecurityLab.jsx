import { useState } from 'react'
import { api, shorten } from '../api'

function flipFirstByte(signatureB64) {
  const bytes = Uint8Array.from(atob(signatureB64), (c) => c.charCodeAt(0))
  bytes[0] ^= 0x01
  return btoa(String.fromCharCode(...bytes))
}

const TAMPER_TESTS = [
  {
    label: 'Change amount to 9999',
    make: (p) => ({ tx: { ...p.tx, amount: 9999 }, signature: p.signature }),
  },
  {
    label: 'Change receiver',
    make: (p) => ({ tx: { ...p.tx, to: 'qg' + 'f'.repeat(40) }, signature: p.signature }),
  },
  {
    label: 'Corrupt one signature byte',
    make: (p) => ({ tx: p.tx, signature: flipFirstByte(p.signature) }),
  },
]

function SecurityLab({ wallet, prepared, onWalletChanged, onSubmitted, onNavigate }) {
  const [log, setLog] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [receipt, setReceipt] = useState(null)

  function addLog(ok, label, detail) {
    setLog((entries) => [{ id: Date.now() + Math.random(), ok, label, detail }, ...entries])
  }

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const generateWallet = () =>
    run(async () => {
      const info = await api.generateKeys()
      addLog(true, 'ML-DSA-65 key pair generated', `Address ${info.address}`)
      await onWalletChanged()
    })

  const verifyOriginal = () =>
    run(async () => {
      const result = await api.verify(prepared.tx, prepared.signature)
      addLog(result.valid, 'Verify original transaction', result.reason)
    })

  const tamperTest = (test) =>
    run(async () => {
      const { tx, signature } = test.make(prepared)
      const result = await api.verify(tx, signature)
      addLog(!result.valid, `${test.label}: ${result.valid ? 'ACCEPTED' : 'rejected'}`, result.reason)
    })

  const submitTampered = () =>
    run(async () => {
      try {
        await api.submit({ ...prepared.tx, amount: 9999 }, prepared.signature)
        addLog(false, 'Tampered submit was accepted', 'This should never happen.')
      } catch (err) {
        addLog(err.code === 'INVALID_SIGNATURE', `Submit tampered transaction: backend returned ${err.status}`, err.message)
      }
    })

  const submit = () =>
    run(async () => {
      try {
        const result = await api.submit(prepared.tx, prepared.signature)
        setReceipt(result)
        addLog(true, `Recorded on-chain as record #${result.recordId}`, `Tx ${result.txHash}`)
        onSubmitted()
      } catch (err) {
        addLog(err.code === 'DUPLICATE_TRANSACTION', `Submit: ${err.code}`, err.message)
      }
    })

  return (
    <section className="panel">

      <h2>Post-Quantum Security Lab</h2>

      <p>
        Transactions are signed with ML-DSA-65 (NIST FIPS 204). The
        backend verifies every signature again before anything is
        written to the blockchain.
      </p>

      {error && <div className="message error">{error}</div>}

      <div className="info-box">
        <h3>1. ML-DSA key pair</h3>
        {wallet ? (
          <dl className="kv">
            <dt>Status</dt>
            <dd><span className="badge ok">Generated</span></dd>
            <dt>Algorithm</dt>
            <dd>{wallet.algorithm}</dd>
            <dt>Address</dt>
            <dd className="mono">{wallet.address}</dd>
            <dt>Public key</dt>
            <dd>{wallet.publicKeySize} bytes · SHA-256 <span className="mono">{shorten(wallet.publicKeyHash, 12, 8)}</span></dd>
            <dt>Private key</dt>
            <dd>Stored on the backend only; never sent to the browser</dd>
          </dl>
        ) : (
          <>
            <p><span className="badge bad">No wallet</span> Generate a key pair to start signing.</p>
            <button className="primary-btn" onClick={generateWallet} disabled={busy}>
              Generate ML-DSA Key Pair
            </button>
          </>
        )}
      </div>

      <div className="info-box">
        <h3>2. Signed transaction</h3>
        {!prepared ? (
          <>
            <p>No transaction prepared yet.</p>
            <button className="secondary-btn" onClick={() => onNavigate('Send Transaction')} disabled={!wallet}>
              Create a transaction →
            </button>
          </>
        ) : (
          <dl className="kv">
            <dt>Signing status</dt>
            <dd><span className={prepared.verified ? 'badge ok' : 'badge bad'}>{prepared.verified ? 'Signed and verified' : 'Verification failed'}</span></dd>
            <dt>From</dt>
            <dd className="mono">{prepared.tx.from}</dd>
            <dt>To</dt>
            <dd className="mono">{prepared.tx.to}</dd>
            <dt>Amount</dt>
            <dd>{prepared.tx.amount} demo tokens</dd>
            <dt>Nonce</dt>
            <dd className="mono">{prepared.tx.nonce}</dd>
            <dt>Digest (SHA-256)</dt>
            <dd className="mono">{prepared.digest}</dd>
            <dt>Signature</dt>
            <dd>{prepared.signatureSize} bytes · <span className="mono">{shorten(prepared.signature, 24, 12)}</span></dd>
          </dl>
        )}
      </div>

      {prepared && (
        <div className="info-box">
          <h3>3. Attack tests</h3>
          <p>
            Each test changes the transaction or signature and asks the
            backend to verify it. A secure system must reject all of them.
          </p>
          <div className="button-row">
            <button className="secondary-btn" onClick={verifyOriginal} disabled={busy}>Verify original</button>
            {TAMPER_TESTS.map((test) => (
              <button key={test.label} className="secondary-btn" onClick={() => tamperTest(test)} disabled={busy}>
                {test.label}
              </button>
            ))}
            <button className="secondary-btn" onClick={submitTampered} disabled={busy}>
              Submit tampered to blockchain
            </button>
          </div>
        </div>
      )}

      {prepared && (
        <div className="info-box">
          <h3>4. Record on blockchain</h3>
          <p>
            The backend re-verifies the ML-DSA signature, then records the
            transaction hash, public-key hash and signature hash in the
            QGuardLedger contract.
          </p>
          <div className="button-row">
            <button className="primary-btn" onClick={submit} disabled={busy}>
              {receipt ? 'Submit again (replay test)' : 'Submit to Blockchain →'}
            </button>
            {receipt && (
              <button className="secondary-btn" onClick={() => onNavigate('Transaction History')}>
                View in history →
              </button>
            )}
          </div>
          {receipt && (
            <dl className="kv">
              <dt>Record ID</dt>
              <dd>{receipt.recordId}</dd>
              <dt>Transaction hash</dt>
              <dd className="mono">{receipt.txHash}</dd>
              <dt>Block</dt>
              <dd>{receipt.blockNumber}</dd>
              <dt>Gas used</dt>
              <dd>{receipt.gasUsed.toLocaleString()}</dd>
              <dt>Contract</dt>
              <dd className="mono">{receipt.contractAddress}</dd>
            </dl>
          )}
        </div>
      )}

      {log.length > 0 && (
        <div className="info-box">
          <h3>Results</h3>
          <ul className="log">
            {log.map((entry) => (
              <li key={entry.id}>
                <span className={entry.ok ? 'badge ok' : 'badge bad'}>{entry.ok ? 'PASS' : 'FAIL'}</span>
                <div>
                  <div>{entry.label}</div>
                  <div className="detail mono">{entry.detail}</div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

    </section>
  )
}

export default SecurityLab
