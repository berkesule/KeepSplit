<div align="center">

# KeepSplit: Feedback-Guided Semipersistent Scheduling for Congested C-V2X Mode 4

[**Berke Bünyamin Süle**](https://github.com/berkesule)

[![Project Page](https://img.shields.io/badge/Project_Page-GitHub_Pages-0072B2?style=flat-square)](https://berkesule.github.io/KeepSplit/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25722736.svg)](https://doi.org/10.5281/zenodo.25722736)
[![Simulator](https://img.shields.io/badge/Simulator-OpenCV2X_%7C_OMNeT++_%7C_SUMO-009E73?style=flat-square)](#full-simulator-reproduction)
[![License: MIT](https://img.shields.io/badge/License-MIT-1B365D?style=flat-square)](./LICENSE)

<br>

<img src="assets/hero-keepsplit.png" width="96%" alt="KeepSplit C-V2X Mode 4 Overview"/>

*Overview of KeepSplit in C-V2X Mode 4: neighbor reception bitmaps guide resource retention (**Keep**), an analytical model characterizes mutually deaf **half-duplex locks**, and **Split** with occupancy-based power control (**+P**) addresses awareness loss and congestion control.*

</div>

---

## Overview

In C-V2X Mode 4 sensing-based semipersistent scheduling (SB-SPS), a vehicle whose reselection counter expires may abandon a clean resource that serves its neighbors well or retain a colliding resource and sustain a reception outage. This repository provides the OpenCV2X C++ patches, pre-registered experiment protocols, analytical lock model, and verification scripts for **KeepSplit**:

- **Keep (Feedback-Guided Retention):** Retains the current resource at ordinary counter expiry when at least 95% of valid neighbor reports from within 300 m are positive (subject to a final advance-notice conflict check). In dense highway traffic (193 veh/km), Keep increases 0–300 m PRR by **+4.67 pp** over a combined resource-feedback and lookahead baseline (`WSLA99`) and by **+5.30 pp** over a matched-rate blind retention control (`Fixed`, $p=0.913$).
- **Analytical Half-Duplex Lock Model:** Shows that retention reduces both lock entry and exit rates proportionally, leaving the locked vehicle share nearly unchanged ($f \approx N\pi r_g / r_\ell$, ~55–59%) while extending mean lock duration ($\mathbb{E}[L] \approx 1/(2r_\ell)$) by 6–7 times.
- **Split (Half-Duplex Lock Breaking):** Identifies same-slot mutually deaf pairs directly from existing neighbor bitmaps and triggers reselection. Across ten new traffic patterns, Split raises sparse complete awareness from **56.3% to 99.9%** (reducing locked share from 43.8% to 0.4%), while incurring a −0.99 pp PRR trade-off in dense traffic.
- **Occupancy-Based Power Control (`+P`) under ETSI DCC:** Under active congestion control at 193 veh/km, constant-power Keep exceeds the 80% CBR threshold and loses 17.94 pp relative to SB-SPS. Pairing Keep with occupancy-based power reduction (23 to 14 dBm) yields **+15.77 pp** PRR within 300 m at the cost of reduced 300–500 m range (45.69% to 18.70%).
- **Serialized 32 B Feedback, EB-PRS Comparison, and Partial Deployment (`MIX50`):** All neighbor feedback fits into a 32 B serialized CAM field decoded strictly with the transport block. In 45 full-simulator runs, Keep exceeds EB-PRS by **+5.25 pp** in dense PRR and Split exceeds EB-PRS by **+24.84 pp** in sparse complete awareness (under DCC+P, no statistically significant difference is observed: +0.77 pp). Under 50% penetration (`MIX50`, 30 runs), equipped senders gain **+7.42 pp** (dense) and **+6.50 pp** (sparse), while dense unequipped senders gain **+1.90 pp**.

<div align="center">
  <img src="assets/workflow-keepsplit.png" width="94%" alt="KeepSplit Scheduler Pipeline"/>
</div>

---

## Summary of Full-Simulator Results

| Campaign / Comparison | Metric (0–300 m unless noted) | Mean Diff (pp) | Confidence Interval | Pre-Registered Outcome |
|---|---|---:|---:|---|
| **Campaign 2** (`Keep − WSLA99`, dense 193/km) | PRR | **+4.67** | `[+4.36, +4.99]` *(97.5%)* | Target met |
| **Matched-Rate Control** (`Keep − Fixed`, $p=0.913$) | PRR | **+5.30** | `[+4.10, +6.50]` *(95%)* | Target met |
| **Traffic Diversity** (`Keep − WSLA99`, 10 traces) | Dense / Sparse PRR | **+4.62 / +0.94** | `[+4.17, +5.07]` / `[+0.50, +1.37]` | Both met |
| **Split** (`Split − WSLA99`, sparse) | Complete Awareness | **+21.22** *(56.3 to 99.9%)* | `[+13.74, +28.70]` *(98.75%)* | Target met |
| **Split** (`Split − Keep`, dense guard) | PRR Guard ($\ge -0.5$) | **−0.99** *(Aw. +41.97)* | `[−1.53, −0.46]` *(98.75%)* | Guard not met |
| **ETSI DCC + Power** (`Keep+P − S`, 193/km) | PRR *(300–500 m: −27.0)* | **+15.77** | `[+14.96, +16.58]` *(97.5%)* | Target met |
| **Serialized vs. EB-PRS** (32 B CAM, 45 runs) | Dense PRR / Sparse Aw. | **+5.25 / +24.84** | `[+4.13, +6.38]` / `[+13.51, +36.17]` | Both met *(DCC+P: +0.77 n.s.)* |
| **Partial Deployment** (`MIX50 − ALL-S`, 30 runs) | Dense Eq. / Unequipped | **+7.42 / +1.90** | `[+6.13, +8.71]` / `[+0.74, +3.06]` | P1, P3, P4 met *(P2 sparse uneq. +2.96 [−0.79, +6.70])* |

### Selected Experimental Figures

| Campaign 2 Confidence Intervals | Distance-Band Reception and Gains |
| :---: | :---: |
| <img src="assets/fig-primary-ci.png" width="100%"/> | <img src="assets/fig-distance-prr.png" width="100%"/> |
| **Overlap Loss Replay (0–300 m)** | **Channel Load (CBR) and Consecutive Loss Runs** |
| <img src="assets/fig-losses-replay.png" width="100%"/> | <img src="assets/fig-cost-cbr-runs.png" width="100%"/> |

---

## Reproducibility

### 1. Standalone Results Verification (No OMNeT++ Required)

```bash
pip install -r requirements.txt
python verify_results.py
```

`verify_results.py` reads the per-seed summaries in `data/`, recomputes paired $t$-confidence intervals, checks the analytical half-duplex lock model against observed simulation rates, and verifies all seven campaigns.

### 2. Full-Simulator Reproduction (OpenCV2X / OMNeT++ / SUMO)

All C++ patches, pre-registered protocols, and runner scripts are organized under [`simulation/`](./simulation/README.md):

```bash
# Example: build and run the serialized EB-PRS comparison or Partial Deployment (MIX50)
bash simulation/ebprs-serialized/calistir.sh seri
bash simulation/partial-deployment/calistir.sh seri
```

Refer to [`simulation/README.md`](./simulation/README.md) and [`protocols/OPENCV2X-HATALARI.md`](./protocols/OPENCV2X-HATALARI.md) for the pinned OMNeT++ 5.5.1 / Veins 5.2 / OpenCV2X v1.4.1 / SUMO 1.9.2 environment and documented simulator fixes (joint SCI+TB decoding, Nakagami fading offset fix reported in OpenCV2X Issue #35, and own-subframe exclusion fix).

---

## Repository Structure

```text
KeepSplit/
├── assets/               # Overview diagrams and data figures
├── docs/                 # Static project page source (GitHub Pages: main /docs)
├── simulation/           # OpenCV2X C++ patch chains and runners for all 7 campaigns
├── analysis/             # Python analysis scripts and fast C++ DCC twin source
├── protocols/            # Pre-registered experiment protocols and simulator bug audit
├── data/                 # Per-seed CSVs, JSON summaries, and audit manifests
├── verify_results.py     # Standalone verification script
├── requirements.txt
├── CITATION.cff
├── CITATION.bib
└── LICENSE
```

*Note: Manuscript PDFs and LaTeX source files are intentionally excluded prior to journal publication.*

---

## License

This project is released under the **MIT License**. See [LICENSE](./LICENSE) for full details.

---

## Citation

```bibtex
@article{sule2026keepsplit,
  author  = {S{\"u}le, Berke B{\"u}nyamin},
  title   = {Feedback-Guided Resource Retention and Reselection in {C-V2X} Mode 4},
  journal = {Manuscript under review},
  year    = {2026},
  doi     = {10.5281/zenodo.25722736}
}
```
