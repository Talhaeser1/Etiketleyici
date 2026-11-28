# Drone Video Annotation Platform with Active Learning

A web application for extracting frames from drone videos, labelling persons and vehicles, training YOLO models and running active-learning and XAI-based frame-selection experiments. This repository contains the research code and the experiment log of the XAI active-learning study. The experiment outputs are in [xai-active-learning-experiments](https://github.com/Talhaeser1/xai-active-learning-experiments).

**Status:**
- **Software:** functional.
- **Research:** frame-selection methods did not outperform random selection (negative result).
- **Active-learning tournament:** the 50-method framework is implemented and tested, but it has not been run.
- **Experimental branch:** `deney-2026-11-07` holds experimental methods that have not been merged.

## Features
- Video frame extraction and an annotation interface (`frontend/`, `backend/`).
- A YOLO training and evaluation dashboard built on Ultralytics.
- SAHI tiled inference.
- An active-learning laboratory (`frontend/sayfalar/al-lab*`) with a 100→100 experiment worker and paired comparison of selection methods.
- Selection methods:
  - uncertainty
  - XAI explanation deficiency (based on occlusion and D-RISE)
  - TypiClust, ProbCover, PPAL
  - on branch `deney-2026-11-07` only: DKS/ÖTS/OSS, DINOv2 features, TracIn influence estimates
- An active-learning tournament framework (`al_turnuva/`) with 50 methods and 103 tests.

## Technology
Python, Flask, Ultralytics YOLO (v8/11/26), PyTorch, OpenCV, HTML/CSS/JavaScript and pytest.

## Research summary
Source: the experiment log `hafiza/05-denenen-yontemler.md`. The most recent version of this file is on branch `arsiv/kaynak-calisma-agaci-20261128`.

| ID | Experiment | Outcome |
|---|---|---|
| D-01 | SAHI trial | Inconclusive; only box counts were recorded |
| D-02 | XAI pilot A/B/C/D, single seed | Uncertainty .592 vs random .542 mAP50-95. A pilot, not evidence |
| D-03, D-04 | testt3 selection splits | Incomplete |
| D-05 | Training on 200 random frames | No comparison arm |
| D-06 | YOLOv8n reference model | mAP50-95 .653; the evaluation split was not verified |
| D-07, D-08 | 100→100 smoke and short runs (3 repeats × 5 arms) | Methods indistinguishable |
| D-09, D-10 | SAHI accuracy | Failed because of a scale mismatch |
| D-11 | 9 methods × 3 repeats | Stopped before completion |
| D-12, D-13 | Workstation runs on the merged dataset | Indistinguishable (single repeat) |
| D-14 | NMS re-test | Not run |
| D-15 | Active-learning tournament | Implemented, not run |

The later five-seed study ([xai-active-learning-experiments](https://github.com/Talhaeser1/xai-active-learning-experiments), folder 05) also found no significant XAI effect after Holm correction.

## Branches and tags
| Ref | Content |
|---|---|
| `master` | Main development line |
| `deney-2026-11-07` | Four commits not merged into `master`: DKS/ÖTS/OSS, DINOv2, TracIn, paired statistics |
| `gece-2026-11-06`, `gece-c-arka`, `worktree-agent-*` | Development branches that have been merged |
| `arsiv/kaynak-calisma-agaci-20261128` | Snapshot of the uncommitted work in the original working copy on 2026-11-28: the active-learning tournament, AL-lab lessons and the experiment log |
| Tags `geri-donus-20261125-*` | Restore points |

## Known issues
- **Class order differs between datasets:** testt3 uses 0 = person, while teknofest_birlesik uses 0 = vehicle.
- **Label errors:** the validation labels of teknofest_birlesik contain systematic errors (see [uav-dataset-label-error-audit](https://github.com/Talhaeser1/uav-dataset-label-error-audit)).
- **Further items:** see `AKTIF_SORUNLAR.txt`, `docs/KNOWN_ISSUES.md` and `hafiza/04-sorunlar-ve-nedenleri.md`.

## Repository structure
```
backend/        Flask server: annotation, training, video, active-learning workers
frontend/       Web UI, AL laboratory pages
al_turnuva/     Active-learning tournament (on the snapshot branch)
scripts/        Utilities
testler/        pytest suite
docs/           Reports, literature, project website, night-run reports (Turkish)
hafiza/         Research log and decisions (on the snapshot branch)
mdler/          Plans and literature notes
supplementary/  Night-run progress log and audit reports (2026-11-25), folder notes
```

## Installation
```
pip install -r requirements.txt
python run.py
```
Install PyTorch separately for your CUDA version (see `OKUBENI.md`). Run the tests with `pytest`.

The repository does not include the Ultralytics pretrained weights (`yolo*.pt`; download them from Ultralytics), the local run folders or the local editor configuration.

## AI assistance disclosure
Most of this codebase was developed with AI coding assistants. The commit messages carry the corresponding co-author trailers. The `docs/` and `supplementary/` folders contain AI-assisted audit reports.

Author: Talha Eser. The documentation is in Turkish.
