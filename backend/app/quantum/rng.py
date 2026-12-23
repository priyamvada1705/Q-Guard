"""Quantum Lab experiments built with Qiskit and run on a local simulator.

Honesty note: StatevectorSampler computes the exact quantum state on a classical
computer and samples measurement outcomes with a classical pseudo-random number
generator. The results demonstrate how quantum measurement produces random bits;
they are not hardware quantum randomness, and they do not secure Q-Guard transactions.
"""

import qiskit
from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler

BACKEND_NAME = "Qiskit StatevectorSampler (local simulator)"
SOURCE_NOTE = (
    "Simulated on a classical computer. These bits come from sampling a simulated quantum "
    "state with a pseudo-random generator; they are not hardware quantum randomness and "
    "are not used to secure transactions."
)
RANDOM_BITS_LENGTH = 64

EXPLANATIONS = {
    "superposition": [
        "Each qubit starts in state |0>.",
        "A Hadamard (H) gate puts each qubit into an equal superposition of |0> and |1>.",
        "Measuring a qubit in superposition gives 0 or 1, each with probability 1/2.",
        "With n qubits, each of the 2^n bit patterns should appear about equally often.",
        "Qiskit writes qubit 0 as the rightmost bit of each result.",
    ],
    "bell": [
        "Both qubits start in state |00>.",
        "H puts qubit 0 into superposition; a CNOT gate then entangles qubit 1 with it.",
        "The result is the Bell state (|00> + |11>) / sqrt(2).",
        "Each measurement gives 00 or 11 at random, but the two qubits always agree.",
        "01 and 10 never appear: that perfect correlation is entanglement.",
    ],
}


def build_circuit(experiment: str, num_qubits: int) -> QuantumCircuit:
    if experiment == "bell":
        circuit = QuantumCircuit(2, name="bell")
        circuit.h(0)
        circuit.cx(0, 1)
    else:
        circuit = QuantumCircuit(num_qubits, name="superposition")
        circuit.h(range(num_qubits))
    circuit.measure_all()
    return circuit


def run_experiment(experiment: str = "superposition", num_qubits: int = 4, shots: int = 1024) -> dict:
    circuit = build_circuit(experiment, num_qubits)
    n = circuit.num_qubits
    measured = StatevectorSampler().run([circuit], shots=shots).result()[0].data.meas

    observed = measured.get_counts()
    all_outcomes = [format(i, f"0{n}b") for i in range(2**n)]
    counts = {outcome: observed.get(outcome, 0) for outcome in all_outcomes}

    shot_bits = measured.get_bitstrings()  # one bitstring per shot, in order
    ones = sum(bits.count("1") for bits in shot_bits)

    result = {
        "experiment": experiment,
        "circuit": {
            "numQubits": n,
            "gates": [inst.operation.name for inst in circuit.data if inst.operation.name != "barrier"],
            "depth": circuit.depth(),
            "diagram": str(circuit.draw(output="text")),
        },
        "shots": shots,
        "counts": counts,
        "expectedProbabilities": _expected(experiment, all_outcomes),
        "onesFraction": round(ones / (shots * n), 4),
        "randomBits": None,
        "source": "simulator",
        "backend": BACKEND_NAME,
        "qiskitVersion": qiskit.__version__,
        "note": SOURCE_NOTE,
        "explanation": EXPLANATIONS[experiment],
    }
    if experiment == "superposition":
        result["randomBits"] = "".join(shot_bits)[:RANDOM_BITS_LENGTH]
    return result


def _expected(experiment: str, outcomes: list[str]) -> dict:
    if experiment == "bell":
        return {o: (0.5 if o in ("00", "11") else 0.0) for o in outcomes}
    return {o: 1 / len(outcomes) for o in outcomes}
