"""Recompute a small diagnostic from the published project data. Python 3.9+."""
import csv
import json
from pathlib import Path

path = Path(__file__).with_name("trials.csv")
with path.open(encoding="utf-8", newline="") as f:
    data = list(csv.DictReader(f))

assert len(data) == 1152
print('SNR (dB)   XCorr    PHAT')
for db in [-15,-10,-5,0,5,10]:
    pair = {}
    for method in ['xcorr','phat']:
        rows = [r for r in data if int(r['snr_db']) == db and r['method'] == method]
        pair[method] = {(r['actual_deg'], r['repetition']) for r in rows}
        assert len(rows) == len(pair[method]) == 96
        for r in rows:
            delta = float(r['actual_deg']) - float(r['predicted_deg'])
            assert abs(abs((delta + 180) % 360 - 180) - float(r['error_deg'])) < 1e-6
        pair[method+' hits'] = sum(float(r['error_deg']) <= 5 for r in rows)
    assert pair['xcorr'] == pair['phat']
    print(f"{db:5}       {pair['xcorr hits']:2}/96    {pair['phat hits']:2}/96")
