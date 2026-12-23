
import { useCallback, useEffect, useState } from 'react'
import './App.css'
import './integration.css'
import { api } from './api'
import Dashboard from './pages/Dashboard'
import QuantumLab from './pages/QuantumLab'
import SecurityLab from './pages/SecurityLab'
import SendTransaction from './pages/SendTransaction'
import TransactionHistory from './pages/TransactionHistory'

const HEALTH_REFRESH_MS = 10000

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState('')
  const [wallet, setWallet] = useState(null)
  const [prepared, setPrepared] = useState(null)

  const menuItems = [
    'Dashboard',
    'Send Transaction',
    'Security Lab',
    'Quantum Lab',
    'Transaction History'
  ]

  const refreshStatus = useCallback(async () => {
    try {
      const status = await api.health()
      setHealth(status)
      setHealthError('')
      setWallet(status.mldsa.walletReady ? await api.wallet() : null)
    } catch (error) {
      setHealth(null)
      setHealthError(error.message)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    async function poll() {
      if (!cancelled) await refreshStatus()
    }
    poll()
    const timer = setInterval(poll, HEALTH_REFRESH_MS)
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [refreshStatus])

  function handlePrepared(result) {
    setPrepared(result)
    setActivePage('Security Lab')
  }

  const chain = health?.blockchain
  const online = Boolean(health)
  const chainLive = online && chain?.connected && !chain?.error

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
          <span className={online ? 'online-dot' : 'offline-dot'}></span>
          {online ? 'Backend online' : 'Backend offline'}
        </div>

      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <div>
            <p className="small-heading">Q-GUARD / OVERVIEW</p>
            <h2>{activePage}</h2>
          </div>

          <span className="demo-label">
            {chainLive ? `LOCAL CHAIN ${chain.chainId}` : 'CHAIN OFFLINE'}
          </span>
        </header>

        {activePage === 'Dashboard' && (
          <Dashboard health={health} healthError={healthError} onNavigate={setActivePage} />
        )}

        {activePage === 'Send Transaction' && (
          <SendTransaction
            wallet={wallet?.address}
            onPrepared={handlePrepared}
            onNavigate={setActivePage}
          />
        )}

        {activePage === 'Security Lab' && (
          <SecurityLab
            key={prepared?.digest ?? 'none'}
            wallet={wallet}
            prepared={prepared}
            onWalletChanged={refreshStatus}
            onSubmitted={refreshStatus}
            onNavigate={setActivePage}
          />
        )}

        {activePage === 'Quantum Lab' && <QuantumLab />}

        {activePage === 'Transaction History' && <TransactionHistory />}

        <footer>
          Q-Guard | Quantum-Safe Blockchain Demonstration
        </footer>

      </main>

    </div>
  )
}

export default App
