
import random
import time
from cqc.pythonLib import CQCConnection


def measure_qubit(q, angle):
    if angle != 0:
        steps = round(-angle * 256 / 360) % 256
        q.rot_Y(steps)

    return q.measure()


def e91(n):
    alice_key = []
    bob_key = []

    alice_angles = [0, 45, 90]
    bob_angles = [45, 90, 135]

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:

            for _ in range(n):

                # Create an entangled qubit pair
                qa = alice.createEPR("Bob")
                qb = bob.recvEPR()

                # Random measurement settings
                a = random.choice(alice_angles)
                b = random.choice(bob_angles)

                # Quantum measurements
                alice_bit = measure_qubit(qa, a)
                bob_bit = measure_qubit(qb, b)

                # Key sifting
                if a == b:
                    alice_key.append(alice_bit)
                    bob_key.append(bob_bit)

    elapsed = time.perf_counter() - start

    key_length = len(alice_key)

    errors = sum(
        a != b for a, b in zip(alice_key, bob_key)
    )

    qber = errors / key_length if key_length else None
    efficiency = key_length / n

    print("Protocol: E91")
    print("Transmissions:", n)
    print("Alice key:", alice_key)
    print("Bob key:", bob_key)
    print("Key length:", key_length)
    print("Errors:", errors)
    print("QBER (%):", qber * 100 if qber is not None else "N/A")
    print("Sifting efficiency (%):", efficiency * 100)
    print("Execution time (s):", elapsed)
    print("Key rate (bits/s):", key_length / elapsed)


if __name__ == "__main__":
    e91(100)
