# OpenCV2X Mode 4 Simulation Patches & Reproduction Guide

This directory contains the complete C++ patch chain, SUMO highway generators, and experiment orchestration scripts used across all 7 full-simulator campaigns.

## 1. Environment Requirements

All full-simulator runs were executed in Linux / WSL2 with the following pinned stack:
- **OMNeT++** 5.5.1
- **INET** 3.6.6
- **Veins** 5.2
- **OpenCV2X** Mode 4 v1.4.1 (`https://github.com/brianmc95/OpenCV2X`)
- **SUMO** 1.9.2
- **Python** 3.10+ (`numpy`, `scipy`)

## 2. Critical Simulator Bugfixes Included in Patches

Before any comparative evaluation, we audited OpenCV2X v1.4.1 and patched three defects (detailed in `../protocols/OPENCV2X-HATALARI.md`):
1. **Strict Joint SCI + TB Decoding (OpenCV2X GitHub Issue #25):** Released OpenCV2X can deliver a PSSCH transport block to the application layer even when its SCI failed to decode (~16% of opportunities in sparse highway tests). Our patches enforce strict joint SCI+TB decoding across all arms.
2. **Defective Nakagami Fading Offset (OpenCV2X GitHub Issue #35):** The released Nakagami fading option subtracts a gamma sample from attenuation in dB, inflating received power at 1 km from ~−100 dBm to +8 dBm. Fast fading is disabled across all campaigns; WINNER+ B1 LOS + 3 dB / 25 m spatially correlated log-normal shadowing is used.
3. **Own-Subframe Exclusion Fix (`CV2X_OZ_DILIM_DUZELT=1`):** Released OpenCV2X excludes the slot *preceding* an own transmission rather than the actual transmitted slot. This is fixed in `ebprs-serialized/` and `partial-deployment/` (verified line-by-line against clean baselines).

## 3. Campaign Directory Map

| Folder | Campaign / Experiment | Seeds & Runs |
|---|---|---|
| `base-hybrid/` | Campaign 1 (`S`, `LA`, `WS`, `WSLA`) | 5 seeds (`801–805`), 20 runs |
| `keep/` | Campaign 2 (`LA99`, `WSLA99`, `A4`, `Keep`, `Keep+A4`) | 5 seeds (`841–845`), 25 runs |
| `fixed-control/` | Matched-rate blind retention control (`Fixed`, $p=0.913$) | 5 seeds (`841–845`), 5 runs |
| `traffic-diversity/` | Ten heterogeneous-speed traffic patterns (dense + sparse) | 10 seeds, 20 runs |
| `dcc-power/` | ETSI DCC on + occupancy-based power rule (`S`, `S+P`, `Keep`, `Keep+P`) | 5 seeds (`801–805`), 20 runs |
| `split/` | Half-duplex lock breaking (`Split`, `Split+P`) | 15 runs |
| `ebprs-serialized/` | Serialized 32 B CAM feedback vs. EB-PRS (Hyeon 2024) | 15 patterns, 45 runs |
| `partial-deployment/` | Partial deployment (`ALL-S`, `MIX50`, `ALL-SPLIT`, dense + sparse) | 10 patterns (`991–995`, `1001–1005`), 30 runs |

Each subfolder includes a `calistir.sh` entry point, a `model.py` patch builder (compiling into an isolated build cache without mutating base OpenCV2X), a `denetle.py` post-run audit script, and a `completed.json` SHA-256 manifest writer.
