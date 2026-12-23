import re

import pytest

from app.quantum.rng import run_experiment


@pytest.mark.parametrize("num_qubits", [1, 4, 8])
def test_counts_cover_every_outcome_and_sum_to_shots(num_qubits):
    result = run_experiment("superposition", num_qubits, 512)
    assert len(result["counts"]) == 2**num_qubits
    assert all(len(outcome) == num_qubits for outcome in result["counts"])
    assert sum(result["counts"].values()) == 512
    assert result["circuit"]["numQubits"] == num_qubits
    assert result["circuit"]["gates"] == ["h"] * num_qubits + ["measure"] * num_qubits


def test_superposition_bits_are_balanced():
    result = run_experiment("superposition", 4, 4096)
    # Expected 0.5; standard deviation is about 0.004 for 16,384 measured bits.
    assert 0.47 < result["onesFraction"] < 0.53
    assert all(count > 0 for count in result["counts"].values())


def test_random_bits_are_returned_as_a_bit_string():
    result = run_experiment("superposition", 4, 64)
    assert re.fullmatch(r"[01]{64}", result["randomBits"])


def test_bell_state_only_gives_correlated_outcomes():
    result = run_experiment("bell", shots=1000)
    counts = result["counts"]
    assert counts["01"] == 0 and counts["10"] == 0
    assert counts["00"] + counts["11"] == 1000
    assert 400 < counts["00"] < 600
    assert result["circuit"]["gates"] == ["h", "cx", "measure", "measure"]
    assert result["randomBits"] is None


def test_results_are_labelled_as_simulated():
    result = run_experiment()
    assert result["source"] == "simulator"
    assert "not hardware quantum randomness" in result["note"]
    assert "H" in result["circuit"]["diagram"]


def test_api_runs_experiment(client):
    response = client.post("/api/quantum/random", json={"numQubits": 3, "shots": 100})
    assert response.status_code == 200
    body = response.json()
    assert sum(body["counts"].values()) == 100 and body["source"] == "simulator"


def test_api_uses_defaults_without_body(client):
    response = client.post("/api/quantum/random")
    assert response.status_code == 200
    assert response.json()["shots"] == 1024 and response.json()["circuit"]["numQubits"] == 4


@pytest.mark.parametrize(
    "payload",
    [{"numQubits": 0}, {"numQubits": 9}, {"shots": 0}, {"shots": 5000}, {"experiment": "teleport"}, {"shots": 1.5}],
)
def test_api_rejects_invalid_parameters(client, payload):
    response = client.post("/api/quantum/random", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_health_reports_quantum_module(client):
    assert client.get("/api/health").json()["quantum"]["source"] == "simulator"
