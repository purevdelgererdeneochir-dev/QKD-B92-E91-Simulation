# B92 and E91 QKD Simulation

## Overview

This project was developed as part of a bachelor's
research study in Electronics and Communications
Engineering.

The project implements and compares the B92 and E91
quantum key distribution (QKD) protocols using
the SimulaQron quantum network simulator.

## Simulation Environment

- Operating system: Ubuntu
- Python: 3.8.20
- SimulaQron: 3.0.16
- CQC: 3.2.3
- Simulation backend: QuTiP
- Network nodes: Alice, Bob, and Eve

## Project Structure

| File | Description |
| --- | --- |
| b92.py | B92 key distribution demonstration |
| e91.py | E91 key distribution demonstration |
| experiment.py | Normal condition experiments |
| eve_experiment.py | Intercept-and-Resend experiments |
| plot_all_results.py | Statistical analysis and visualization |
| requirements.txt | Python dependencies |
| results/ | Original experimental data |
| graphs/ | Figures and statistical summaries |

## Installation

Create and activate a Python 3.8 virtual environment.

```bash
python3.8 -m venv qkd_env
source qkd_env/bin/activate
pip install -r requirements.txt
```

## Simulation Setup

Configure SimulaQron to use the QuTiP backend
with Alice, Bob, and Eve nodes.

Disable simulated channel noise before running
the experiments.

Start the simulation network:

```bash
simulaqron start --nodes Alice,Bob,Eve
```

## Running the Demonstrations

```bash
python b92.py
python e91.py
```

Each demonstration uses 100 transmission rounds.

## Experiment 1: Normal Conditions

```bash
python experiment.py --sizes 100 500 1000 5000 --repeats 30
```

- Protocols: B92 and E91
- Transmission rounds: 100, 500, 1000, 5000
- Repetitions per configuration: 30
- Total runs: 240

## Experiment 2: Intercept-and-Resend Attack

```bash
python eve_experiment.py --n 1000 --repeats 30 --probs 0 0.1 0.25 0.5 0.75 1
```

- Protocols: B92 and E91
- Transmission rounds: 1000
- Interception probabilities: 0%, 10%, 25%, 50%, 75%, 100%
- Repetitions per configuration: 30
- Detection sample size: 20 sifted bits
- Total runs: 360

The complete experimental dataset contains 600 runs.

## Performance Metrics

- Sifted key length
- Sifted key rate (bits/s)
- Quantum bit error rate (QBER)
- Sifting efficiency
- Execution time
- Calculated detection probability
- CHSH parameter (E91 only)

## Results

Both protocols achieved zero QBER under ideal
channel conditions.

| Metric | B92 | E91 |
| --- | ---: | ---: |
| Key rate at N=5000 (bits/s) | 3.8245 | 2.2217 |
| QBER at 100% interception | 33.06% | 26.83% |
| Detection probability at 100% interception | 99.96% | 99.83% |

The mean E91 CHSH parameter decreased from
2.8490 to 1.3808 as the interception probability
increased from 0% to 100%.

## Visualization

### Normal Condition Key Rate

![Key Rate](graphs/03_key_rate.png)

### QBER Under Intercept-and-Resend Attack

![QBER](graphs/06_eve_qber.png)

### Detection Probability

![Detection Probability](graphs/08_detection_probability_m20.png)

### E91 CHSH Parameter

![CHSH](graphs/09_chsh.png)

## Reproducing the Figures

```bash
python plot_all_results.py
```

This script processes the original CSV files
included in the results directory.

It generates six figures in PDF and PNG formats
and exports statistical summaries.

The figures show mean values and sample standard
deviations across 30 repetitions.

## Limitations

- The simulation assumes ideal channel conditions
  except for the modeled Intercept-and-Resend attack.
- Channel noise and transmission loss are not evaluated.
- Error correction, privacy amplification, and
  classical channel authentication are not implemented.
- Reported key rates represent sifted-key throughput
  within the simulation environment.
- Detection probability is calculated from observed
  bit errors using sampling without replacement.
- Random measurement settings and outcomes may
  produce different results in subsequent runs.

This project is intended for academic research
and educational purposes.

