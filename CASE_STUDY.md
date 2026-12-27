# When does a direction estimate break down?

At −10 dB, direct cross-correlation landed within five degrees in 91 of 96 scenes. GCC-PHAT did so in 81. Five decibels lower, both methods struggled.

## Inspect the result

Run from the repository root with Python 3.9 or later. The check reads [trials.csv](trials.csv) using the standard library. Run without the -O flag to keep assertions enabled.

```sh
python check_results.py
```

```text
SNR (dB)   XCorr    PHAT
  -15       25/96    18/96
  -10       91/96    81/96
   -5       96/96    96/96
    0       96/96    95/96
    5       96/96    96/96
   10       96/96    96/96
```

## Try a change

Change the five-degree cutoff to two degrees and compare the rankings at each noise level. Keep the same scene pairs.

## Scope

The paired scenes are simulated. Reflections, clock mismatch and microphone calibration need a separate recording experiment.

[Portfolio](https://aryan75401-coder.github.io/#ArrayBearing) · [Project setup](README.md)
