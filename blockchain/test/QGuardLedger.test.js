import { expect } from "chai";
import { network } from "hardhat";

const { ethers } = await network.create();

const sha256 = (text) => ethers.sha256(ethers.toUtf8Bytes(text));
const ML_DSA_65 = 1;

function sampleRecord(overrides = {}) {
  return {
    digest: sha256("canonical-transaction-1"),
    sender: "qg" + "a".repeat(40),
    receiver: "qg" + "b".repeat(40),
    amount: 250n,
    publicKeyHash: sha256("ml-dsa-public-key"),
    signatureHash: sha256("ml-dsa-signature"),
    algorithm: ML_DSA_65,
    ...overrides,
  };
}

function submit(ledger, r) {
  return ledger.recordTransaction(
    r.digest,
    r.sender,
    r.receiver,
    r.amount,
    r.publicKeyHash,
    r.signatureHash,
    r.algorithm,
  );
}

describe("QGuardLedger", function () {
  let ledger;
  let deployer;
  let backend;
  let outsider;

  beforeEach(async function () {
    [deployer, backend, outsider] = await ethers.getSigners();
    ledger = await ethers.deployContract("QGuardLedger");
  });

  it("starts with the deployer as owner and recorder, and no records", async function () {
    expect(await ledger.owner()).to.equal(deployer.address);
    expect(await ledger.recorder()).to.equal(deployer.address);
    expect(await ledger.recordCount()).to.equal(0n);
  });

  it("stores every field of a recorded transaction", async function () {
    const r = sampleRecord();
    const tx = await submit(ledger, r);
    const receipt = await tx.wait();
    const block = await ethers.provider.getBlock(receipt.blockNumber);

    expect(await ledger.recordCount()).to.equal(1n);
    expect(await ledger.isRecorded(r.digest)).to.equal(true);

    const stored = await ledger.getRecord(0);
    expect(stored.digest).to.equal(r.digest);
    expect(stored.sender).to.equal(r.sender);
    expect(stored.receiver).to.equal(r.receiver);
    expect(stored.amount).to.equal(r.amount);
    expect(stored.publicKeyHash).to.equal(r.publicKeyHash);
    expect(stored.signatureHash).to.equal(r.signatureHash);
    expect(stored.algorithm).to.equal(BigInt(ML_DSA_65));
    expect(stored.recordedAt).to.equal(BigInt(block.timestamp));
  });

  it("emits TransactionRecorded with the record id and details", async function () {
    const r = sampleRecord();
    await expect(submit(ledger, r))
      .to.emit(ledger, "TransactionRecorded")
      .withArgs(0n, r.digest, r.sender, r.receiver, r.amount);

    const second = sampleRecord({ digest: sha256("canonical-transaction-2") });
    await expect(submit(ledger, second))
      .to.emit(ledger, "TransactionRecorded")
      .withArgs(1n, second.digest, second.sender, second.receiver, second.amount);
  });

  it("rejects records from any account other than the recorder", async function () {
    await expect(submit(ledger.connect(outsider), sampleRecord()))
      .to.be.revertedWithCustomError(ledger, "NotRecorder");
    expect(await ledger.recordCount()).to.equal(0n);
  });

  it("rejects the same transaction digest twice (replay protection)", async function () {
    const r = sampleRecord();
    await submit(ledger, r);
    await expect(submit(ledger, r))
      .to.be.revertedWithCustomError(ledger, "DuplicateDigest")
      .withArgs(r.digest);
    expect(await ledger.recordCount()).to.equal(1n);
  });

  it("rejects incomplete or inconsistent records", async function () {
    const cases = [
      [{ digest: ethers.ZeroHash }, "empty digest"],
      [{ sender: "" }, "empty sender"],
      [{ receiver: "" }, "empty receiver"],
      [{ receiver: "qg" + "a".repeat(40) }, "sender equals receiver"],
      [{ amount: 0n }, "zero amount"],
      [{ publicKeyHash: ethers.ZeroHash }, "empty public key hash"],
      [{ signatureHash: ethers.ZeroHash }, "empty signature hash"],
      [{ algorithm: 2 }, "unsupported algorithm"],
    ];

    for (const [override, reason] of cases) {
      await expect(submit(ledger, sampleRecord(override)))
        .to.be.revertedWithCustomError(ledger, "InvalidRecord")
        .withArgs(reason);
    }
    expect(await ledger.recordCount()).to.equal(0n);
  });

  it("lets only the owner change the recorder", async function () {
    await expect(ledger.connect(outsider).setRecorder(outsider.address))
      .to.be.revertedWithCustomError(ledger, "NotOwner");
    await expect(ledger.setRecorder(ethers.ZeroAddress))
      .to.be.revertedWithCustomError(ledger, "ZeroAddress");

    await expect(ledger.setRecorder(backend.address))
      .to.emit(ledger, "RecorderChanged")
      .withArgs(deployer.address, backend.address);

    await expect(submit(ledger, sampleRecord()))
      .to.be.revertedWithCustomError(ledger, "NotRecorder");
    await expect(submit(ledger.connect(backend), sampleRecord()))
      .to.emit(ledger, "TransactionRecorded");
  });

  it("reverts when reading a record that does not exist", async function () {
    await expect(ledger.getRecord(0))
      .to.be.revertedWithCustomError(ledger, "RecordNotFound")
      .withArgs(0n);
  });
});
