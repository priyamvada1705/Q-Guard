// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// @title QGuardLedger
/// @notice On-chain record of Q-Guard transactions that passed ML-DSA verification.
/// @dev ML-DSA signatures are verified off-chain by the Q-Guard backend; this contract
///      does not verify them. It accepts records only from one trusted `recorder`
///      account and stores SHA-256 hashes of the transaction, public key and signature
///      so that anyone holding the originals can re-check a record later.
contract QGuardLedger {
    struct Record {
        bytes32 digest;          // SHA-256 of the canonical transaction JSON
        string sender;           // Q-Guard address ("qg" + 40 hex characters)
        string receiver;         // Q-Guard address
        uint256 amount;          // demo token amount (whole units)
        bytes32 publicKeyHash;   // SHA-256 of the sender's ML-DSA public key
        bytes32 signatureHash;   // SHA-256 of the ML-DSA signature
        uint8 algorithm;         // signature algorithm id, see ALGORITHM_ML_DSA_65
        uint64 recordedAt;       // block timestamp when recorded
    }

    uint8 public constant ALGORITHM_ML_DSA_65 = 1;

    address public immutable owner;
    address public recorder;

    Record[] private records;
    mapping(bytes32 => bool) public isRecorded;

    event TransactionRecorded(
        uint256 indexed recordId,
        bytes32 indexed digest,
        string sender,
        string receiver,
        uint256 amount
    );
    event RecorderChanged(address indexed previousRecorder, address indexed newRecorder);

    error NotOwner();
    error NotRecorder();
    error ZeroAddress();
    error DuplicateDigest(bytes32 digest);
    error InvalidRecord(string reason);
    error RecordNotFound(uint256 recordId);

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    modifier onlyRecorder() {
        if (msg.sender != recorder) revert NotRecorder();
        _;
    }

    constructor() {
        owner = msg.sender;
        recorder = msg.sender;
        emit RecorderChanged(address(0), msg.sender);
    }

    /// @notice Store a transaction that the backend has already verified with ML-DSA.
    /// @return recordId Position of the new record, starting at 0.
    function recordTransaction(
        bytes32 digest,
        string calldata sender,
        string calldata receiver,
        uint256 amount,
        bytes32 publicKeyHash,
        bytes32 signatureHash,
        uint8 algorithm
    ) external onlyRecorder returns (uint256 recordId) {
        if (digest == bytes32(0)) revert InvalidRecord("empty digest");
        if (isRecorded[digest]) revert DuplicateDigest(digest);
        if (bytes(sender).length == 0) revert InvalidRecord("empty sender");
        if (bytes(receiver).length == 0) revert InvalidRecord("empty receiver");
        if (keccak256(bytes(sender)) == keccak256(bytes(receiver))) {
            revert InvalidRecord("sender equals receiver");
        }
        if (amount == 0) revert InvalidRecord("zero amount");
        if (publicKeyHash == bytes32(0)) revert InvalidRecord("empty public key hash");
        if (signatureHash == bytes32(0)) revert InvalidRecord("empty signature hash");
        if (algorithm != ALGORITHM_ML_DSA_65) revert InvalidRecord("unsupported algorithm");

        recordId = records.length;
        isRecorded[digest] = true;
        records.push(
            Record({
                digest: digest,
                sender: sender,
                receiver: receiver,
                amount: amount,
                publicKeyHash: publicKeyHash,
                signatureHash: signatureHash,
                algorithm: algorithm,
                recordedAt: uint64(block.timestamp)
            })
        );

        emit TransactionRecorded(recordId, digest, sender, receiver, amount);
    }

    /// @notice Hand the recording right to another account, e.g. after a key rotation.
    function setRecorder(address newRecorder) external onlyOwner {
        if (newRecorder == address(0)) revert ZeroAddress();
        emit RecorderChanged(recorder, newRecorder);
        recorder = newRecorder;
    }

    function getRecord(uint256 recordId) external view returns (Record memory) {
        if (recordId >= records.length) revert RecordNotFound(recordId);
        return records[recordId];
    }

    function recordCount() external view returns (uint256) {
        return records.length;
    }
}
