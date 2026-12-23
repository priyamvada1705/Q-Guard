import { useEffect, useState } from 'react'
import { api, formatTime, shorten } from '../api'

function Dashboard({ health, healthError, onNavigate }) {
  const [recent, setRecent] = useState(null)
  const [recentError, setRecentError] = useState('')
  const recordCount = health?.blockchain?.recordCount

  useEffect(() => {
    let cancelled = false
    api
      .history(5)
      .then((data) => {
        if (!cancelled) {
          setRecent(data)
          setRecentError('')
        }
      })
      .catch((error) => {
        if (!cancelled) setRecentError(error.message)
      })
    return () => {
      cancelled = true
    }
  }, [recordCount])

  const mldsa = health?.mldsa
  const chain = health?.blockchain
  const quantum = health?.quantum
  const chainOk = chain?.connected && !chain?.error

  return (
    <>
      <section className="welcome">
        <h1>Welcome to Q-Guard</h1>
        <p>
          Explore quantum-safe transaction security
          powered by post-quantum cryptography.
        </p>
      </section>

      {healthError && <div className="message error">{healthError}</div>}

      <section className="cards">

        <div className="card">
          <p>Security Status</p>
          <h2>{mldsa ? mldsa.algorithm : '…'}</h2>
          <span>
            {!mldsa && 'Checking backend…'}
            {mldsa && mldsa.walletReady && <>Wallet <span className="mono">{shorten(mldsa.walletAddress, 8, 6)}</span></>}
            {mldsa && !mldsa.walletReady && 'No wallet yet: generate one in Security Lab'}
          </span>
        </div>

        <div className="card">
          <p>Blockchain Network</p>
          <h2>{chain ? (chainOk ? `Chain ${chain.chainId}` : 'Offline') : '…'}</h2>
          <span>
            {chainOk && <>QGuardLedger · {chain.recordCount} records</>}
            {chain && !chainOk && (chain.error || 'Hardhat node not reachable')}
          </span>
        </div>

        <div className="card">
          <p>Quantum Module</p>
          <h2>{quantum ? 'Qiskit' : '…'}</h2>
          <span>{quantum ? 'Simulator (classical computer)' : ''}</span>
        </div>

      </section>

      <section className="panel">
        <h2>Recent Transactions</h2>
        <p>Read directly from the QGuardLedger contract's events.</p>
        {recentError && <div className="message error">{recentError}</div>}
        {recent && recent.items.length === 0 && (
          <div className="info-box">No transactions recorded on-chain yet.</div>
        )}
        {recent && recent.items.length > 0 && (
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>To</th>
                <th>Amount</th>
                <th>Tx hash</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {recent.items.map((item) => (
                <tr key={item.recordId}>
                  <td>{item.recordId}</td>
                  <td className="mono">{shorten(item.to, 8, 6)}</td>
                  <td>{item.amount}</td>
                  <td className="mono">{shorten(item.txHash)}</td>
                  <td>{formatTime(item.timestamp)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="panel">
        <h2>Explore Q-Guard</h2>

        <p>
          Create a transaction, verify its ML-DSA digital
          signature and explore quantum measurements.
        </p>

        <button
          className="primary-btn"
          onClick={() => onNavigate('Send Transaction')}
        >
          Create Transaction →
        </button>
      </section>
    </>
  )
}

export default Dashboard
