# Dining Philosophers and Smart Resource Arbiter

Two educational Python prototypes for an operating systems mini project.

- `dining_sim.py` simulates naive, ordered, asymmetric and waiter strategies, reports deadlocks and waiting times, and shows a timeline.
- `arbiter.py` selects a deadlock-free strategy using workload rules, compares simulations and checks the selected strategy with real threads.

## Run

Use Python 3.10 or newer. No external packages are required.

```bash
python dining_sim.py
python arbiter.py
```

For a custom workload, run either program with `--input` and enter the number of philosophers followed by space-separated think and eat times.

## Notes

The simulator uses deterministic ticks and index-order scheduling. The selector uses hand-chosen thresholds and does not train a machine learning model. The thread demonstration uses five threads regardless of the input workload. Fairness is measured empirically, and starvation freedom is not proved.

Source reconstructed from the supplied project report.
