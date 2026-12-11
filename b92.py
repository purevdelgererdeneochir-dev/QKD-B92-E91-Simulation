
import random
import time
from cqc.pythonLib import CQCConnection, qubit


def b92(n):
    alice_key = []
    bob_key = []

    start = time.perf_counter()

    with CQCConnection("Alice") as alice:
        with CQCConnection("Bob") as bob:

            for _ in range(n):

                bit = random.randint(0, 1)
                basis = random.randint(0, 1)

                # Alice prepares a quantum state
                q = qubit(alice)

                if bit == 1:
                    q.H()

                alice.sendQubit(q, "Bob")

                # Bob receives and measures
                received = bob.recvQubit()

                if basis == 1:
                    received.H()

                result = received.measure()

                # Key sifting
                if result == 1:
                    bob_bit = 1 if basis == 0 else 0

                    alice_key.append(bit)
                    bob_key.append(bob_bit)

    elapsed = time.perf_counter() - start

    key_length = len(alice_key)

    errors = sum(
        a != b for a, b in zip(alice_key, bob_key)
    )

    qber = errors / key_length if key_length else None
    efficiency = key_length / n

    print("Protocol: B92")
    print("Transmissions:", n)
    print("Alice key:", alice_key)
    print("Bob key:", bob_key)
    print("Key length:", key_length)
    print("Errors:", errors)
    print("QBER (%):", qber * 100 if qber is not None else "N/A")
    print("Sifting efficiency (%):", efficiency * 100)
    print("Execution time (s):", elapsed)

    if elapsed > 0:
        print("Key rate (bits/s):", key_length / elapsed)


if __name__ == "__main__":
    b92(100)
