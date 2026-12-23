// Deploys QGuardLedger and writes its address and ABI to deployments/<network>.json,
// which the FastAPI backend reads to find the contract.
//
// Usage (with `npm run node` running in another terminal):
//   npm run deploy:local
import { mkdir, writeFile } from "node:fs/promises";
import { network } from "hardhat";

const { ethers, networkName } = await network.getOrCreate();

const [deployer] = await ethers.getSigners();
const chain = await ethers.provider.getNetwork();

console.log(`Deploying QGuardLedger to "${networkName}" (chain ${chain.chainId})`);
console.log(`Deployer and recorder: ${deployer.address}`);

const ledger = await ethers.deployContract("QGuardLedger");
await ledger.waitForDeployment();

const deploymentTx = ledger.deploymentTransaction();
const receipt = await deploymentTx.wait();
const address = await ledger.getAddress();

const deployment = {
  contract: "QGuardLedger",
  network: networkName,
  chainId: Number(chain.chainId),
  address,
  owner: await ledger.owner(),
  recorder: await ledger.recorder(),
  deploymentTxHash: deploymentTx.hash,
  blockNumber: receipt.blockNumber,
  deployedAt: new Date().toISOString(),
  abi: JSON.parse(ledger.interface.formatJson()),
};

const outFile = new URL(`../deployments/${networkName}.json`, import.meta.url);
await mkdir(new URL("../deployments/", import.meta.url), { recursive: true });
await writeFile(outFile, JSON.stringify(deployment, null, 2) + "\n");

console.log(`QGuardLedger deployed at ${address}`);
console.log(`Deployment transaction: ${deploymentTx.hash} (block ${receipt.blockNumber})`);
console.log(`Saved deployments/${networkName}.json`);
