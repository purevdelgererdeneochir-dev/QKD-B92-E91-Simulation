#Performance evaluation of B92 and E91 QKD protocols
#under ideal channel conditions using SimulaQron

import random
import time
import csv
import os
import argparse
from datetime import datetime
from cqc.pythonLib import CQCConnection, qubit


def measure_qubit(q, angle):
    "Measure a qubit along the selected direction."
    if angle != 0:
        steps = round(-angle * 256 / 360) % 256
        q.rot_Y(steps)

    return q.measure()


def b92(n):
    "Execute n rounds of the B92 protocol."
    alice_key = []
    bob_key = []

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:

            for _ in range(n):
                bit = random.randint(0, 1)
                basis = random.randint(0, 1)

                # Alice prepares |0> or |+>.
                q = qubit(alice)

                if bit == 1:
                    q.H()

                # Quantum transmission
                alice.sendQubit(q, "Bob")
                received = bob.recvQubit()

                # Bob selects the Z or X basis.
                if basis == 1:
                    received.H()

                result = received.measure()

                # Retain conclusive measurement outcomes.
                if result == 1:
                    bob_bit = 1 if basis == 0 else 0

                    alice_key.append(bit)
                    bob_key.append(bob_bit)

    elapsed = time.perf_counter() - start

    return calculate_metrics(
        alice_key, bob_key, n, elapsed
    )


def e91(n):
    "Execute n rounds of E91 key generation."
    alice_key = []
    bob_key = []

    alice_angles = [0, 45, 90]
    bob_angles = [45, 90, 135]

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:

            for _ in range(n):

                # Generate a shared entangled pair.
                qa = alice.createEPR("Bob")
                qb = bob.recvEPR()

                # Random measurement directions
                a = random.choice(alice_angles)
                b = random.choice(bob_angles)

                alice_bit = measure_qubit(qa, a)
                bob_bit = measure_qubit(qb, b)

                # Retain outcomes from matching directions.
                if a == b:
                    alice_key.append(alice_bit)
                    bob_key.append(bob_bit)

    elapsed = time.perf_counter() - start

    return calculate_metrics(
        alice_key, bob_key, n, elapsed
    )


def calculate_metrics(alice_key, bob_key, n, elapsed):
    "Calculate sifted-key performance metrics."

    key_length = len(alice_key)

    errors = sum(
        a != b for a, b in zip(alice_key, bob_key)
    )

    qber = (
        errors / key_length * 100
        if key_length > 0 else None
    )

    efficiency = key_length / n * 100

    # Sifted key rate in bits per second
    key_rate = key_length / elapsed

    return {
        "key_length": key_length,
        "errors": errors,
        "qber": qber,
        "sifting_efficiency": efficiency,
        "execution_time": elapsed,
        "key_rate": key_rate
    }


def run_experiment(sizes, repetitions, output):
    "Run repeated experiments and save CSV results."

    os.makedirs("results", exist_ok=True)

    fields = [
        "protocol",
        "transmissions",
        "run",
        "key_length",
        "errors",
        "qber",
        "sifting_efficiency",
        "execution_time",
        "key_rate"
    ]

    protocols = {
        "B92": b92,
        "E91": e91
    }

    total = len(sizes) * repetitions * len(protocols)
    completed = 0

    experiment_start = time.perf_counter()

    with open(output, "x", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for n in sizes:

            for run in range(1, repetitions + 1):

                for name, function in protocols.items():

                    metrics = function(n)

                    row = {
                        "protocol": name,
                        "transmissions": n,
                        "run": run,
                        **metrics
                    }

                    writer.writerow(row)
                    file.flush()

                    completed += 1

                    print(
                        f"[{completed}/{total}] "
                        f"{name} | N={n} | "
                        f"Run={run} | "
                        f"Key={metrics['key_length']} | "
                        f"QBER={metrics['qber']} | "
                        f"Time={metrics['execution_time']:.3f}s",
                        flush=True
                    )

    elapsed = time.perf_counter() - experiment_start

    print("\nExperiment completed")
    print("Results:", output)
    print(f"Total time: {elapsed:.2f} seconds")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="B92 and E91 QKD performance experiment"
    )

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[100, 500, 1000, 5000],
        help="Number of transmission rounds"
    )

    parser.add_argument(
        "--repeats",
        type=int,
        default=30,
        help="Number of repetitions per configuration"
    )

    args = parser.parse_args()

    if args.repeats < 1 or any(n < 1 for n in args.sizes):
        parser.error("Sizes and repeats must be positive")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output = f"results/raw_results_{timestamp}.csv"

    run_experiment(
        args.sizes,
        args.repeats,
        output
    )
