# ArrayBearing

Estimate which direction a sound came from using three synchronized microphone channels. This Python experiment extends the acoustic localization question from an ESP32 vehicle communication project. It uses a new simulation and includes a reader for recorded WAV data.

**Try a 35° source.** The example below returns approximately 34.92° with ordinary cross-correlation. Each method also reports pairwise arrival delays and a geometry fit residual.

~~~sh
# Tested with Python 3.12
python -m pip install -r requirements.txt
python bearing.py --angle 35 --snr 5 --seed 7
python -m unittest -v
python benchmark.py
~~~

![Comparison of two delay estimators across six noise levels](comparison.png)

## When the simpler estimator wins

Each method saw the same 576 scenes. There were 24 azimuths, four independent draws per azimuth and six noise levels. Success means circular error at most 5°. The threshold is a reporting choice. [Raw predictions](trials.csv) include every trial.

| SNR | Cross-correlation within 5° | GCC-PHAT within 5° | Cross-correlation median error | GCC-PHAT median error |
|---|---:|---:|---:|---:|
| −15 dB | 26.0% | 18.8% | 23.09° | 28.97° |
| −10 dB | 94.8% | 84.4% | 1.87° | 2.35° |
| −5 dB | 100% | 100% | 0.83° | 1.62° |
| 0 dB | 100% | 99.0% | 0.33° | 1.07° |
| 5 dB | 100% | 100% | 0.11° | 0.82° |
| 10 dB | 100% | 100% | 0.05° | 1.01° |

At −10 dB the ordinary estimator had ten more successes out of 96. One plausible explanation is that full-band PHAT normalizes even noise-dominated frequency bins outside the simulated 350–6400 Hz signal band. A follow-up experiment could apply the same frequency mask to both estimators. At −15 dB both methods missed most bearings.

## From samples to angle

1. Generate a far-field plane wave at 48 kHz, with fractional delays and independent white noise on each channel. Use seed 42 for the benchmark.
2. Remove DC, window 4,096 samples, then compute pairwise correlations in the frequency domain. PHAT normalizes cross-spectrum magnitude before inversion.
3. Limit the search to the array travel time rounded up to a sample. Interpolate each peak with its two neighbours when available.
4. Fit a 2D direction by least squares using the three microphone baselines. Report the angle counterclockwise from +x, wrapping at 360°. The residual measures timing mismatch in samples. A low residual alone cannot establish a correct bearing.

## Bring a recording

Run `python bearing.py --wav sample.wav`. Use interleaved 16-bit PCM with three channels at 16, 44.1, 48 or 96 kHz. The first 256–4096 frames are used. Channel coordinates in metres are (0,0), (0.09,0), (0.045,0.07794). Pair order is 0→1, 0→2, 1→2. Positive delay means the second microphone heard the source later.

Assumptions include a constant 343 m/s propagation speed and one in-plane source. The simulation omits echoes, clock drift, microphone mismatches and competing sources. Unresolved directions count as 180° error in the benchmark. No physical array or road testing has been performed on this implementation.
