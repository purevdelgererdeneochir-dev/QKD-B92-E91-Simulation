# Intercept-and-Resend attack simulation
# for B92 and E91 QKD protocols using SimulaQron.

import random
import time
import csv
import math
import os
import argparse

from datetime import datetime
from collections import defaultdict
from cqc.pythonLib import CQCConnection, qubit


def measure_qubit(q, angle):
    # Measure a qubit along the selected direction.
    if angle != 0:
        steps = round(-angle * 256 / 360) % 256
        q.rot_Y(steps)

    return q.measure()


def intercept_resend(eve, angle):
    # Eve intercepts and measures the incoming qubit.
    intercepted = eve.recvQubit()
    bit = measure_qubit(intercepted, angle)

    # Prepare a new qubit based on the measurement.
    resent = qubit(eve)

    if bit == 1:
        resent.X()

    if angle != 0:
        steps = round(angle * 256 / 360) % 256
        resent.rot_Y(steps)

    eve.sendQubit(resent, "Bob")


def calculate_metrics(alice_key, bob_key, n, elapsed):
    # Calculate sifted-key performance metrics.
    length = len(alice_key)

    errors = sum(
        a != b for a, b in zip(alice_key, bob_key)
    )

    result = {
        "key_length": length,
        "errors": errors,
        "qber": 100 * errors / length if length else None,
        "sifting_efficiency": 100 * length / n,
        "execution_time": elapsed,
        "key_rate": length / elapsed
    }

    # Probability of detecting at least one bit error
    # when sampling 20 sifted bits without replacement.
    m = 20

    if length < m:
        probability = None
    elif length - errors < m:
        probability = 100.0
    else:
        probability = 100 * (
            1 - math.comb(length - errors, m)
            / math.comb(length, m)
        )

    result["detection_m20"] = probability

    return result


def b92(n, eve_probability):
    alice_key = []
    bob_key = []
    intercepted_count = 0

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:
            with CQCConnection("Eve") as eve:

                for _ in range(n):
                    bit = random.randint(0, 1)
                    basis = random.randint(0, 1)

                    # Alice prepares |0> or |+>.
                    q = qubit(alice)

                    if bit == 1:
                        q.H()

                    # Intercept-and-Resend attack.
                    if random.random() < eve_probability:
                        intercepted_count += 1

                        alice.sendQubit(q, "Eve")

                        eve_angle = random.choice([0, 90])

                        intercept_resend(eve, eve_angle)

                    else:
                        alice.sendQubit(q, "Bob")

                    received = bob.recvQubit()

                    # Bob selects the Z or X basis.
                    if basis == 1:
                        received.H()

                    result = received.measure()

                    # Retain conclusive outcomes.
                    if result == 1:
                        bob_bit = 1 if basis == 0 else 0

                        alice_key.append(bit)
                        bob_key.append(bob_bit)

    elapsed = time.perf_counter() - start

    metrics = calculate_metrics(
        alice_key, bob_key, n, elapsed
    )

    metrics["intercepted"] = intercepted_count
    metrics["chsh"] = None

    return metrics


def e91(n, eve_probability):
    alice_key = []
    bob_key = []
    intercepted_count = 0

    correlations = defaultdict(list)

    alice_angles = [0, 45, 90]
    bob_angles = [45, 90, 135]

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:
            with CQCConnection("Eve") as eve:

                for _ in range(n):

                    if random.random() < eve_probability:
                        intercepted_count += 1

                        # Eve receives one qubit of the EPR pair.
                        qa = alice.createEPR("Eve")
                        eve_qubit = eve.recvEPR()

                        eve_angle = random.choice([0, 90])

                        eve_bit = measure_qubit(
                            eve_qubit, eve_angle
                        )

                        # Eve prepares a replacement qubit.
                        resent = qubit(eve)

                        if eve_bit == 1:
                            resent.X()

                        if eve_angle != 0:
                            steps = round(
                                eve_angle * 256 / 360
                            ) % 256

                            resent.rot_Y(steps)

                        eve.sendQubit(resent, "Bob")
                        qb = bob.recvQubit()

                    else:
                        # Direct entanglement distribution.
                        qa = alice.createEPR("Bob")
                        qb = bob.recvEPR()

                    # Random measurement directions.
                    a = random.choice(alice_angles)
                    b = random.choice(bob_angles)

                    alice_bit = measure_qubit(qa, a)
                    bob_bit = measure_qubit(qb, b)

                    # Key generation from matching directions.
                    if a == b:
                        alice_key.append(alice_bit)
                        bob_key.append(bob_bit)

                    # Record measurement correlations.
                    correlation = (
                        1 if alice_bit == bob_bit else -1
                    )

                    correlations[(a, b)].append(correlation)

    elapsed = time.perf_counter() - start

    metrics = calculate_metrics(
        alice_key, bob_key, n, elapsed
    )

    # Calculate the mean correlation for each direction pair.
    def E(a, b):
        values = correlations[(a, b)]

        if not values:
            return None

        return sum(values) / len(values)

    # CHSH correlation terms.
    terms = [
        E(0, 45),
        E(0, 135),
        E(90, 45),
        E(90, 135)
    ]

    if all(x is not None for x in terms):
        chsh = abs(
            terms[0] - terms[1]
            + terms[2] + terms[3]
        )
    else:
        chsh = None

    metrics["intercepted"] = intercepted_count
    metrics["chsh"] = chsh

    return metrics


def main():
    parser = argparse.ArgumentParser(
        description="B92 and E91 Intercept-and-Resend experiment"
    )

    parser.add_argument(
        "--n",
        type=int,
        default=1000,
        help="Number of transmission rounds"
    )

    parser.add_argument(
        "--repeats",
        type=int,
        default=30,
        help="Number of repetitions per configuration"
    )

    parser.add_argument(
        "--probs",
        type=float,
        nargs="+",
        default=[0, 0.1, 0.25, 0.5, 0.75, 1],
        help="Eve interception probabilities"
    )

    args = parser.parse_args()

    if args.n <= 0 or args.repeats <= 0:
        parser.error("n and repeats must be positive")

    if any(not 0 <= p <= 1 for p in args.probs):
        parser.error("Probabilities must be between 0 and 1")

    os.makedirs("results", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename = f"results/eve_results_{timestamp}.csv"

    fields = [
        "protocol",
        "transmissions",
        "eve_probability",
        "run",
        "intercepted",
        "key_length",
        "errors",
        "qber",
        "sifting_efficiency",
        "execution_time",
        "key_rate",
        "detection_m20",
        "chsh"
    ]

    total = len(args.probs) * args.repeats * 2
    count = 0

    start = time.perf_counter()

    with open(filename, "x", newline="") as f:

        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for p in args.probs:

            for run in range(1, args.repeats + 1):

                for protocol, function in [
                    ("B92", b92),
                    ("E91", e91)
                ]:

                    metrics = function(args.n, p)

                    row = {
                        "protocol": protocol,
                        "transmissions": args.n,
                        "eve_probability": p,
                        "run": run,
                        **metrics
                    }

                    writer.writerow(row)
                    f.flush()

                    count += 1

                    print(
                        f"[{count}/{total}] "
                        f"{protocol} | "
                        f"Eve={p * 100:.0f}% | "
                        f"Run={run} | "
                        f"Key={metrics['key_length']} | "
                        f"QBER={metrics['qber']} | "
                        f"Detection={metrics['detection_m20']} | "
                        f"CHSH={metrics['chsh']} | "
                        f"Time={metrics['execution_time']:.3f}s",
                        flush=True
                    )

    print("\nExperiment completed")
    print("Results:", filename)

    print(
        f"Total time: "
        f"{time.perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    main()
