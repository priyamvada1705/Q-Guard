import { useCallback, useEffect, useState } from 'react'
import { api, formatTime, shorten } from '../api'

function TransactionHistory() {
  const [history, setHistory] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setBusy(true)
    try {
      setHistory(await api.history(50))
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    api
      .history(50)
      .then((data) => !cancelled && setHistory(data))
      .catch((err) => !cancelled && setError(err.message))
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section className="panel">

      <h2>Transaction History</h2>

      <p>
        Approved transactions, read from the QGuardLedger smart contract's
        TransactionRecorded events. Only transactions whose ML-DSA signature
        the backend verified can be recorded.
      </p>

      <button className="secondary-btn" onClick={load} disabled={busy}>
        {busy ? 'Loading…' : 'Refresh'}
      </button>

      {error && <div className="message error">{error}</div>}

      {history && history.items.length === 0 && (
        <div className="info-box">
          No transactions recorded on-chain yet.
        </div>
      )}

      {history && history.items.length > 0 && (
        <>
          <p>{history.total} record{history.total === 1 ? '' : 's'} on-chain{history.total > history.items.length ? `, showing newest ${history.items.length}` : ''}.</p>
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Sender</th>
                <th>Receiver</th>
                <th>Amount</th>
                <th>Blockchain tx hash</th>
                <th>Block</th>
                <th>Time</th>
                <th>Verification</th>
              </tr>
            </thead>
            <tbody>
              {history.items.map((item) => (
                <tr key={item.recordId}>
                  <td>{item.recordId}</td>
                  <td className="mono" title={item.from}>{shorten(item.from, 8, 6)}</td>
                  <td className="mono" title={item.to}>{shorten(item.to, 8, 6)}</td>
                  <td>{item.amount}</td>
                  <td className="mono" title={item.txHash}>{shorten(item.txHash, 12, 8)}</td>
                  <td>{item.blockNumber}</td>
                  <td>{formatTime(item.timestamp)}</td>
                  <td title={`Digest ${item.digest}\nPublic key hash ${item.publicKeyHash}\nSignature hash ${item.signatureHash}`}>
                    <span className={item.verified ? 'badge ok' : 'badge bad'}>
                      {item.algorithm} {item.verified ? 'verified' : 'unverified'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

    </section>
  )
}

export default TransactionHistory
