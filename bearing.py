"""Estimate the azimuth of one far-field source from synchronized waveforms."""
import argparse
import json
import wave
from pathlib import Path

import numpy as np

# Coordinates in metres, channels ordered counterclockwise from the origin.
MICS = np.array([[0, 0], [0.09, 0], [0.045, 0.045 * np.sqrt(3)]])
PAIRS = [(0, 1), (0, 2), (1, 2)]
SPEED = 343.0  # m/s, assumed constant


def simulate(angle, snr_db, rng, rate=48000, frames=4096):
    """Delay a shared band-limited signal in the frequency domain."""
    if not np.isfinite([angle, snr_db]).all() or not -60 <= snr_db <= 100:
        raise ValueError("Use a finite angle and SNR between -60 and 100 dB")
    radians = np.deg2rad(angle)
    arrival = -MICS @ [np.cos(radians), np.sin(radians)] / SPEED
    # Generate a longer record, then trim the edges to avoid circular wrap.
    freq = np.fft.rfftfreq(2 * frames, 1 / rate)
    source = np.fft.rfft(rng.normal(size=2 * frames))
    source[(freq < 350) | (freq > 6400)] = 0
    shifted = source * np.exp(-2j * np.pi * arrival[:, None] * freq)
    clean = np.fft.irfft(shifted)[:, frames // 2:frames // 2 + frames]
    noise = rng.normal(size=clean.shape) * clean.std() * 10 ** (-snr_db / 20)
    return clean + noise


def pair_delay(a, b, rate, distance, method):
    """Return arrival time of b minus a, with a geometric search bound."""
    n = 2 * len(a)
    cross = np.fft.rfft(b, n) * np.conj(np.fft.rfft(a, n))
    if method == "phat":
        cross /= np.maximum(abs(cross), 1e-12)
    bound = int(np.ceil(rate * distance / SPEED))
    lags = np.arange(-bound, bound + 1)
    corr = np.fft.irfft(cross, n)[lags]
    k = int(np.argmax(corr))
    offset = 0.0
    if 0 < k < len(lags) - 1:
        left, center, right = corr[k - 1:k + 2]
        curvature = left - 2 * center + right
        if curvature < 0:
            offset = 0.5 * (left - right) / curvature
    return float(lags[k] + offset) / rate


def estimate(samples, rate=48000, method="xcorr"):
    x = np.asarray(samples, dtype=float)
    if x.ndim != 2 or x.shape[0] != 3 or x.shape[1] < 256:
        raise ValueError("Expected three channels, each with at least 256 samples")
    if rate not in (16000, 44100, 48000, 96000) or method not in ("xcorr", "phat"):
        raise ValueError("Unsupported sample rate or estimator")
    if not np.isfinite(x).all() or np.min(x.std(axis=1)) < 1e-10:
        raise ValueError("Silent channel or invalid sample")
    x = (x - x.mean(axis=1, keepdims=True)) * np.hanning(x.shape[1])
    baselines = np.array([MICS[j] - MICS[i] for i, j in PAIRS])
    times = np.array([pair_delay(x[i], x[j], rate, np.linalg.norm(d), method)
                      for (i, j), d in zip(PAIRS, baselines)])
    direction = np.linalg.lstsq(baselines, -SPEED * times, rcond=None)[0]
    length = np.linalg.norm(direction)
    if length < 1e-6:
        raise ValueError("No resolvable horizontal direction")
    unit = direction / length
    mismatch = (times + baselines @ unit / SPEED) * rate
    return dict(angle_deg=float(np.degrees(np.arctan2(*unit[::-1])) % 360),
                delays_us=(times * 1e6).tolist(),
                fit_rms_samples=float(np.sqrt(np.mean(mismatch ** 2))))


def read_wav(path):
    with wave.open(str(path), "rb") as f:
        if f.getnchannels() != 3 or f.getsampwidth() != 2:
            raise ValueError("Expected three-channel 16-bit PCM WAV")
        return (np.frombuffer(f.readframes(4096), dtype="<i2").reshape(-1, 3).T,
                f.getframerate())


def angle_error(predicted, actual):
    return abs((predicted - actual + 180) % 360 - 180)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav", type=Path)
    parser.add_argument("--angle", type=float, default=35)
    parser.add_argument("--snr", type=float, default=5)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    if args.wav:
        data, fs = read_wav(args.wav)
    else:
        data, fs = simulate(args.angle, args.snr, np.random.default_rng(args.seed)), 48000
    print(json.dumps({m: estimate(data, fs, m) for m in ["xcorr", "phat"]}, indent=2))
