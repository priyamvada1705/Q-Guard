
import { useState } from 'react'
import './App.css'

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [receiver, setReceiver] = useState('')
  const [amount, setAmount] = useState('')

  const menuItems = [
    'Dashboard',
    'Send Transaction',
    'Security Lab',
    'Quantum Lab',
    'Transaction History'
  ]

  function handleTransaction() {
    if (!receiver.trim()) {
      alert('Please enter the receiver address!')
      return
    }

    if (!amount || Number(amount) <= 0) {
      alert('Please enter a valid amount!')
      return
    }

    alert('Transaction details are valid! Ready for security verification.')

    setActivePage('Security Lab')
  }

  return (
    <div className="app">

      {/* Sidebar */}
      <aside className="sidebar">

        <h2 className="logo">🛡 Q-GUARD</h2>
        <p className="tagline">QUANTUM-SAFE BLOCKCHAIN</p>

        <nav>
          {menuItems.map((item) => (
            <button
              key={item}
              className={
                activePage === item
                  ? 'nav-item active'
                  : 'nav-item'
              }
              onClick={() => setActivePage(item)}
            >
              {item}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <span className="online-dot"></span>
          Demo Environment
        </div>

      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <div>
            <p className="small-heading">Q-GUARD / OVERVIEW</p>
            <h2>{activePage}</h2>
          </div>

          <span className="demo-label">DEMO MODE</span>
        </header>

        {/* Dashboard */}
        {activePage === 'Dashboard' && (
          <>
            <section className="welcome">
              <h1>Welcome to Q-Guard</h1>
              <p>
                Explore quantum-safe transaction security
                powered by post-quantum cryptography.
              </p>
            </section>

            <section className="cards">

              <div className="card">
                <p>Security Status</p>
                <h2>Protected Demo</h2>
                <span>ML-DSA verification module</span>
              </div>

              <div className="card">
                <p>Blockchain Network</p>
                <h2>Local Network</h2>
                <span>Hardhat development chain</span>
              </div>

              <div className="card">
                <p>Quantum Module</p>
                <h2>Qiskit</h2>
                <span>Quantum circuit demonstration</span>
              </div>

            </section>

            <section className="panel">
              <h2>Explore Q-Guard</h2>

              <p>
                Create a demo transaction, verify its digital
                signature and explore quantum measurements.
              </p>

              <button
                className="primary-btn"
                onClick={() => setActivePage('Send Transaction')}
              >
                Create Transaction →
              </button>
            </section>
          </>
        )}

        {/* Send Transaction */}
        {activePage === 'Send Transaction' && (
          <section className="panel">

            <h2>Send Demo Transaction</h2>

            <p>
              Enter the details of your demo transaction.
            </p>

            <label>Receiver Address</label>

            <input
              type="text"
              placeholder="Enter receiver address"
              value={receiver}
              onChange={(e) => setReceiver(e.target.value)}
            />

            <label>Demo Token Amount</label>

            <input
              type="number"
              min="1"
              placeholder="Enter amount"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />

            <button
              className="primary-btn"
              onClick={handleTransaction}
            >
              Continue to Verification →
            </button>

          </section>
        )}

        {/* Security Lab */}
        {activePage === 'Security Lab' && (
          <section className="panel">

            <h2>Post-Quantum Security Lab</h2>

            <p>
              Explore ML-DSA digital signatures.
            </p>

            <div className="info-box">
              <h3>Transaction Security</h3>

              <p>
                Your transaction will be signed and verified
                using the ML-DSA algorithm.
              </p>

              <p>
                Backend integration is pending.
              </p>
            </div>

          </section>
        )}

        {/* Quantum Lab */}
        {activePage === 'Quantum Lab' && (
          <section className="panel">

            <h2>Quantum Randomness Lab</h2>

            <p>
              Explore quantum circuit measurements using Qiskit.
            </p>

            <div className="info-box">
              <h3>Quantum Circuit</h3>

              <p>
                Quantum measurement results will appear here
                after backend integration.
              </p>
            </div>

          </section>
        )}

        {/* Transaction History */}
        {activePage === 'Transaction History' && (
          <section className="panel">

            <h2>Transaction History</h2>

            <p>
              Approved blockchain transactions will appear here.
            </p>

            <div className="info-box">
              No transactions loaded yet.
            </div>

          </section>
        )}

        <footer>
          Q-Guard | Quantum-Safe Blockchain Demonstration
        </footer>

      </main>

    </div>
  )
}

export default App
