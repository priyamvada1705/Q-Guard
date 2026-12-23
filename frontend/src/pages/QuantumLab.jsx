import { useState } from 'react'
import { api } from '../api'

function CountsChart({ counts, expected, shots }) {
  // Sort explicitly: JS objects list integer-like keys such as "1000" before "0000".
  const outcomes = Object.keys(counts).sort()
  const maxCount = Math.max(...Object.values(counts), 1)
  const showLabels = outcomes.length <= 32
  const expectedCounts = outcomes.map((o) => expected[o] * shots)
  const uniformExpected = new Set(expectedCounts.filter((c) => c > 0)).size === 1
  const expectedLine = uniformExpected ? Math.max(...expectedCounts) : null

  return (
    <>
      <div className="bars">
        {expectedLine !== null && (
          <div
            className="expected-line"
            style={{ bottom: `${(expectedLine / maxCount) * 100}%` }}
            title={`Expected about ${expectedLine.toFixed(1)} per outcome`}
          />
        )}
        {outcomes.map((outcome) => (
          <div
            key={outcome}
            className="bar"
            style={{ height: `${(counts[outcome] / maxCount) * 100}%` }}
            title={`${outcome}: ${counts[outcome]}`}
          />
        ))}
      </div>
      {showLabels && (
        <div className="bar-labels">
          {outcomes.map((outcome) => (
            <span key={outcome}>{outcome}</span>
          ))}
        </div>
      )}
    </>
  )
}

function QuantumLab() {
  const [experiment, setExperiment] = useState('superposition')
  const [numQubits, setNumQubits] = useState(4)
  const [shots, setShots] = useState(1024)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function runExperiment() {
    setBusy(true)
    setError('')
    try {
      setResult(await api.quantum(experiment, Number(numQubits), Number(shots)))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel">

      <h2>Quantum Randomness Lab</h2>

      <p>
        Explore quantum circuit measurements using Qiskit. Circuits run
        on a simulator on this computer, not on quantum hardware.
      </p>

      <div className="form-grid">
        <div>
          <label>Experiment</label>
          <select value={experiment} onChange={(e) => setExperiment(e.target.value)}>
            <option value="superposition">Random bits (superposition)</option>
            <option value="bell">Entanglement (Bell state)</option>
          </select>
        </div>
        <div>
          <label>Qubits (1–8)</label>
          <input
            type="number"
            min="1"
            max="8"
            value={experiment === 'bell' ? 2 : numQubits}
            disabled={experiment === 'bell'}
            onChange={(e) => setNumQubits(e.target.value)}
          />
        </div>
        <div>
          <label>Shots (1–4096)</label>
          <input type="number" min="1" max="4096" value={shots} onChange={(e) => setShots(e.target.value)} />
        </div>
      </div>

      <button className="primary-btn" onClick={runExperiment} disabled={busy}>
        {busy ? 'Running…' : 'Run Quantum Circuit'}
      </button>

      {error && <div className="message error">{error}</div>}

      {!result && !error && (
        <div className="info-box">
          <h3>Quantum Circuit</h3>
          <p>Run the circuit to see measurement results.</p>
        </div>
      )}

      {result && (
        <>
          <div className="message notice">
            <strong>Source: simulator.</strong> {result.note}
          </div>

          <div className="stats">
            <div className="stat"><span>Qubits</span><strong>{result.circuit.numQubits}</strong></div>
            <div className="stat"><span>Shots</span><strong>{result.shots}</strong></div>
            <div className="stat"><span>Fraction of 1s</span><strong>{result.onesFraction}</strong></div>
            <div className="stat"><span>Qiskit</span><strong>{result.qiskitVersion}</strong></div>
          </div>

          <div className="info-box">
            <h3>Circuit</h3>
            <pre className="circuit">{result.circuit.diagram}</pre>
            <p>Gates: {result.circuit.gates.join(', ')} · depth {result.circuit.depth}</p>
          </div>

          <div className="info-box">
            <h3>Measurement counts</h3>
            <p>
              Each bar is how often one outcome was measured. The dashed line
              is the count the ideal quantum state predicts.
            </p>
            <CountsChart counts={result.counts} expected={result.expectedProbabilities} shots={result.shots} />
          </div>

          {result.randomBits && (
            <div className="info-box">
              <h3>Random bits</h3>
              <p>First {result.randomBits.length} measured bits, in shot order:</p>
              <p className="mono">{result.randomBits}</p>
            </div>
          )}

          <div className="info-box">
            <h3>What happened</h3>
            <ol>
              {result.explanation.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ol>
          </div>
        </>
      )}

    </section>
  )
}

export default QuantumLab
