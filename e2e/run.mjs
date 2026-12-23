// End-to-end test that drives the real Q-Guard UI in a headless browser.
//
// Needs the full stack running (Hardhat node + deployed contract, FastAPI on
// :8000, Vite on :5173). Uses the Edge or Chrome already installed on the
// machine, so no browser download is needed.
//
//   npm test                      -> Microsoft Edge
//   BROWSER=chrome npm test       -> Google Chrome
//   SCREENSHOTS=shots npm test    -> also save full-page screenshots
import { mkdir } from 'node:fs/promises'
import { chromium } from 'playwright-core'

const APP_URL = process.env.APP_URL ?? 'http://localhost:5173'
const RPC_URL = process.env.RPC_URL ?? 'http://127.0.0.1:8545'
const CHANNEL = process.env.BROWSER === 'chrome' ? 'chrome' : 'msedge'
const SCREENSHOTS = process.env.SCREENSHOTS

const results = []
function check(name, ok, detail = '') {
  results.push(ok)
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  - ' + detail : ''}`)
}

const browser = await chromium.launch({ channel: CHANNEL, headless: true })
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } })
const consoleErrors = []
page.on('console', (m) => m.type() === 'error' && consoleErrors.push(m.text()))
page.on('pageerror', (e) => consoleErrors.push(String(e)))

const nav = (name) => page.locator('nav').getByRole('button', { name, exact: true }).click()
const snap = async (name) => SCREENSHOTS && page.screenshot({ path: `${SCREENSHOTS}/${name}.png`, fullPage: true })

try {
  if (SCREENSHOTS) await mkdir(SCREENSHOTS, { recursive: true })

  await page.goto(APP_URL)
  await page.getByText('Backend online').waitFor({ timeout: 15000 })
  check('Dashboard shows live backend status', true)
  check('Top bar shows the local chain', /^LOCAL CHAIN \d+$/.test(await page.locator('.demo-label').innerText()))
  await snap('1-dashboard')

  // Wallet: generate one in the UI if the backend has none yet.
  await nav('Security Lab')
  const generate = page.getByRole('button', { name: 'Generate ML-DSA Key Pair' })
  if (await generate.isVisible()) {
    await generate.click()
    await page.getByText('Generated', { exact: true }).waitFor()
    check('ML-DSA key pair generated from the UI', true)
  }
  const address = await page.locator('dd.mono').first().innerText()
  check('Wallet address shown', /^qg[0-9a-f]{40}$/.test(address), address)

  // Inline validation
  await nav('Send Transaction')
  const cont = page.getByRole('button', { name: 'Continue to Verification →' })
  await cont.click()
  check('Empty receiver rejected inline', await page.getByText('Please enter the receiver address.').isVisible())
  await page.getByPlaceholder('qg followed by 40 hex characters').fill('0x1234')
  await cont.click()
  check('Malformed address rejected inline', await page.getByText('Receiver must be a Q-Guard address').isVisible())

  // Sign a real transaction
  await page.getByRole('button', { name: 'Random demo address' }).click()
  await page.getByPlaceholder('Enter amount').fill('250')
  await cont.click()
  await page.getByText('Signed and verified').waitFor()
  check('Transaction signed with ML-DSA and self-verified', true)
  await snap('2-security-lab-signed')

  const latestLog = page.locator('ul.log li').first()
  await page.getByRole('button', { name: 'Verify original' }).click()
  await page.getByText('Verify original transaction').waitFor()
  check('Original signature verifies', (await latestLog.innerText()).startsWith('PASS'))

  for (const label of ['Change amount to 9999', 'Change receiver', 'Corrupt one signature byte']) {
    await page.getByRole('button', { name: label }).click()
    await page.getByText(`${label}: rejected`).waitFor()
    check(`Tampering rejected: ${label}`, true)
  }

  await page.getByRole('button', { name: 'Submit tampered to blockchain' }).click()
  await page.getByText('Submit tampered transaction: backend returned 400').waitFor()
  check('Tampered transaction refused by backend before reaching the chain', true)

  await page.getByRole('button', { name: 'Submit to Blockchain →' }).click()
  await page.getByText(/Recorded on-chain as record #\d+/).waitFor({ timeout: 30000 })
  const txHash = await page.locator('dt:text-is("Transaction hash") + dd').innerText()
  check('Verified transaction recorded on-chain', /^0x[0-9a-f]{64}$/.test(txHash), txHash)
  await snap('3-security-lab-recorded')

  await page.getByRole('button', { name: 'Submit again (replay test)' }).click()
  await page.getByText('Submit: DUPLICATE_TRANSACTION').waitFor()
  check('Replay of the same signed transaction rejected', true)

  const receipt = await fetch(RPC_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'eth_getTransactionReceipt', params: [txHash] }),
  }).then((r) => r.json())
  check('Tx hash shown in the UI is a successful transaction on the chain', receipt.result?.status === '0x1')

  // History
  await page.getByRole('button', { name: 'View in history →' }).click()
  const firstRow = page.locator('table.data-table tbody tr').first()
  await firstRow.waitFor()
  check('History shows the new record first with the same tx hash', (await firstRow.locator('td').nth(4).getAttribute('title')) === txHash)
  check('History row shows amount and ML-DSA verification', /250[\s\S]*ML-DSA-65 verified/.test(await firstRow.innerText()))
  await snap('4-history')

  // Quantum Lab
  await nav('Quantum Lab')
  await page.getByRole('button', { name: 'Run Quantum Circuit' }).click()
  await page.getByText('Source: simulator.').waitFor({ timeout: 30000 })
  check('Superposition: 16 outcome bars for 4 qubits', (await page.locator('.bars .bar').count()) === 16)
  const bits = await page.locator('.info-box:has(h3:text-is("Random bits")) p.mono').innerText()
  check('Random bits displayed', /^[01]{64}$/.test(bits))
  check('Circuit diagram displayed', (await page.locator('pre.circuit').innerText()).includes('H'))
  await snap('5-quantum-superposition')

  await page.locator('select').selectOption('bell')
  await page.getByRole('button', { name: 'Run Quantum Circuit' }).click()
  await page.getByText('01 and 10 never appear').waitFor()
  const bars = await page.locator('.bars .bar').evaluateAll((els) => els.map((e) => e.title))
  const count = (o) => Number(bars.find((t) => t.startsWith(o + ':')).split(': ')[1])
  check('Bell state: only 00 and 11 measured', count('01') === 0 && count('10') === 0 && count('00') + count('11') === 1024)
  await snap('6-quantum-bell')

  // Dashboard
  await nav('Dashboard')
  await page.locator('table.data-table tbody tr').first().waitFor()
  check('Dashboard lists recent on-chain transactions', true)

  // The tampered submit (400) and replay (409) are expected failed requests.
  const unexpected = consoleErrors.filter((e) => !/status of (400|409)/.test(e))
  check('No unexpected browser errors', unexpected.length === 0, unexpected.join(' | '))
} catch (err) {
  check('Unexpected failure', false, String(err).split('\n')[0])
  await snap('error')
} finally {
  await browser.close()
  const failed = results.filter((ok) => !ok).length
  console.log(`\n${results.length - failed}/${results.length} checks passed`)
  process.exitCode = failed ? 1 : 0
}
