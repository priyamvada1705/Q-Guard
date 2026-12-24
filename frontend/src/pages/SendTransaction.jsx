
import { useState } from 'react'
import { api } from '../api'

const ADDRESS_PATTERN = /^qg[0-9a-f]{40}$/

function randomDemoAddress() {
  const bytes = crypto.getRandomValues(new Uint8Array(20))

  return 'qg' + Array.from(bytes, (b) =>
    b.toString(16).padStart(2, '0')
  ).join('')
}

function SendTransaction({
  wallet,
  metamaskAddress,
  onPrepared,
  onNavigate
}) {
  const [receiver, setReceiver] = useState('')
  const [amount, setAmount] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function handleTransaction() {
    const to = receiver.trim()

    setError('')

    if (!metamaskAddress) {
      setError('Please connect MetaMask first.')
      return
    }

    if (!to) {
      setError('Please enter the receiver address.')
      return
    }

    if (!ADDRESS_PATTERN.test(to)) {
      setError(
        "Receiver must be a Q-Guard address: 'qg' followed by 40 lowercase hex characters."
      )
      return
    }

    if (!/^\d+$/.test(amount) || Number(amount) <= 0) {
      setError('Please enter a whole-number amount greater than 0.')
      return
    }

    setBusy(true)

    try {
      const prepared = await api.prepare(to, Number(amount))
      onPrepared(prepared)
    } catch (err) {
      setError(err.message || 'Transaction preparation failed.')
    } finally {
      setBusy(false)
    }
  }

  if (!wallet) {
    return (
      <section className="panel">
        <h2>Send Demo Transaction</h2>

        <div className="info-box">
          You need an ML-DSA wallet before you can sign a transaction.
        </div>

        <button
          className="primary-btn"
          onClick={() => onNavigate('Security Lab')}
        >
          Generate Wallet in Security Lab →
        </button>
      </section>
    )
  }

  return (
    <section className="panel">
      <h2>Send Demo Transaction</h2>

      <p>
        Connect your MetaMask account and enter the transaction details.
        The backend prepares and signs the transaction using your
        ML-DSA-65 key.
      </p>

      <label>Connected MetaMask Account</label>

      <input
        type="text"
        className="mono"
        value={metamaskAddress || 'Not connected'}
        readOnly
      />

      <label>Q-Guard ML-DSA Sender Address</label>

      <input
        type="text"
        className="mono"
        value={wallet}
        readOnly
      />

      <label>Receiver Address</label>

      <div className="input-row">
        <input
          type="text"
          placeholder="qg followed by 40 hex characters"
          value={receiver}
          onChange={(e) => setReceiver(e.target.value)}
        />

        <button
          className="secondary-btn"
          onClick={() => setReceiver(randomDemoAddress())}
          type="button"
        >
          Random demo address
        </button>
      </div>

      <label>Demo Token Amount</label>

      <input
        type="number"
        min="1"
        step="1"
        placeholder="Enter amount"
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
      />

      {error && (
        <div className="message error">
          {error}
        </div>
      )}

      <button
        className="primary-btn"
        onClick={handleTransaction}
        disabled={busy || !metamaskAddress}
      >
        {busy ? 'Preparing…' : 'Continue to Verification →'}
      </button>
    </section>
  )
}

export default SendTransaction
