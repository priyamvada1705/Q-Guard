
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
const LOCAL_CHAIN_ID = '0x7a69'

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState('')
  const [wallet, setWallet] = useState(null)
  const [prepared, setPrepared] = useState(null)

  const [metaAddress, setMetaAddress] = useState('')
  const [metaMessage, setMetaMessage] = useState('')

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

  useEffect(() => {
    if (!window.ethereum) return

    const handleAccounts = (accounts) => {
      setMetaAddress(accounts[0] || '')
    }

    window.ethereum.request({ method: 'eth_accounts' })
      .then(handleAccounts)
      .catch(() => {})

    window.ethereum.on('accountsChanged', handleAccounts)

    return () => {
      window.ethereum.removeListener('accountsChanged', handleAccounts)
    }
  }, [])

  async function connectMetaMask() {
    try {
      if (!window.ethereum) {
        setMetaMessage('Please install MetaMask first.')
        return
      }

      setMetaMessage('Connecting to MetaMask...')

      const accounts = await window.ethereum.request({
        method: 'eth_requestAccounts'
      })

      if (!accounts.length) {
        setMetaMessage('No wallet account selected.')
        return
      }

      try {
        await window.ethereum.request({
          method: 'wallet_switchEthereumChain',
          params: [{ chainId: LOCAL_CHAIN_ID }]
        })
      } catch (switchError) {
        if (switchError.code === 4902) {
          await window.ethereum.request({
            method: 'wallet_addEthereumChain',
            params: [{
              chainId: LOCAL_CHAIN_ID,
              chainName: 'Q-Guard Localhost',
              rpcUrls: ['http://127.0.0.1:8545'],
              nativeCurrency: {
                name: 'Ether',
                symbol: 'ETH',
                decimals: 18
              }
            }]
          })
        } else {
          throw switchError
        }
      }

      setMetaAddress(accounts[0])
      setMetaMessage('MetaMask connected successfully!')
    } catch (error) {
      setMetaMessage(error.message || 'Wallet connection failed.')
    }
  }

  function handlePrepared(result) {
    setPrepared(result)
    setActivePage('Security Lab')
  }

  const chain = health?.blockchain
  const online = Boolean(health)
  const chainLive = online && chain?.connected && !chain?.error

  return (
    <div className="app">
      <aside className="sidebar">
        <h2 className="logo">🛡 Q-GUARD</h2>
        <p className="tagline">QUANTUM-SAFE BLOCKCHAIN</p>

        <nav>
          {menuItems.map((item) => (
            <button
              key={item}
              className={
                activePage === item ? 'nav-item active' : 'nav-item'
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

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="small-heading">Q-GUARD / OVERVIEW</p>
            <h2>{activePage}</h2>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span className="demo-label">
              {chainLive ? `LOCAL CHAIN ${chain.chainId}` : 'CHAIN OFFLINE'}
            </span>

            <button
              onClick={connectMetaMask}
              style={{
                padding: '10px 16px',
                borderRadius: '8px',
                border: 'none',
                background: '#242424',
                color: 'white',
                cursor: 'pointer',
                fontWeight: 'bold'
              }}
            >
              {metaAddress
                ? `${metaAddress.slice(0, 6)}...${metaAddress.slice(-4)}`
                : 'Connect Wallet'}
            </button>
          </div>
        </header>

        {metaMessage && (
          <p style={{ padding: '8px 20px' }}>{metaMessage}</p>
        )}

        {activePage === 'Dashboard' && (
          <Dashboard
            health={health}
            healthError={healthError}
            onNavigate={setActivePage}
          />
        )}

        {activePage === 'Send Transaction' && (
          <SendTransaction
          wallet={wallet?.address}
          metamaskAddress={metaAddress}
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
