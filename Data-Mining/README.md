# Parking enforcement in Uijeongbu

CSE304 Introduction to Data Mining · UNIST · Student ID 20242009

This Track 1 project examines how enforcement methods differ by hour and weekday and tests whether daily recording profiles from 2024–2025 recur in 2026.

## Data and provenance

The project uses the June 12, 2026 CP949 CSV published by Uijeongbu City. The included file matches the proposal snapshot and contains 251,375 rows and five fields (timestamp, location, method, latitude and longitude). The portal’s English metadata displays a separate row count of 178,883. All project counts refer to the bundled, checksum-identified CSV. [Korean Public Data Portal dataset 15017431](https://www.data.go.kr/en/data/15017431/fileData.do)

- File: `data/uijeongbu_parking_20260612.csv`
- Original filename: `경기도 의정부시_주정차위반 발생 현황_20260612.csv`
- SHA-256: `4ee65a2f79f8f8a24abff048b400de157d323b79fb4a6926afaa1216f0fa9ca9`

The audit found 5,217 exact repeat rows after their first occurrence, four missing locations, and 180,417 rows missing both coordinates. Of 70,958 geocoded rows, 70,957 were vehicle CCTV. The primary temporal analysis used all rows with a valid timestamp and recognized method. It kept repeated rows because the timestamp is only precise to the minute and the file has no stable event identifier.

## Method and results

Each row in the clustering matrix is an observed date–method pair with at least 20 records. Its 24 features are the fractions of that profile’s records in each hour. Hours with no records receive a zero. Zero-record date–method pairs cannot be normalized. Manual enforcement stays in the exploratory totals, with all manual profiles below the minimum. The weekday averages count every calendar occurrence of the given weekday in the observed range.

Euclidean K-means candidates from 2 through 8 were compared on 1,801 eligible 2024–2025 profiles. The highest development silhouette selected k = 2. A silhouette of 0.405 indicates moderate separation in this dataset. Stability uses twelve repeated date-based splits. Each round holds out 15% of dates. Two models fit separately sampled subsets containing 80% of the remaining dates and predict the same held-out dates. The adjusted Rand index (ARI) compares assignments while accounting for chance agreement and arbitrary cluster numbering.

| Development / holdout metric | 2024–2025 | Jan 1–Jun 12, 2026 |
| --- | ---: | ---: |
| Eligible profiles | 1,801 | 427 |
| Silhouette | 0.405 | 0.424 |
| Mean squared distance to one historical overall mean | 0.08475 | 0.08113 |
| Mean squared distance to the historical mean for the known method | 0.04987 | 0.04562 |
| Mean squared distance to the nearest historical K-means centroid | 0.04741 | 0.04911 |

The daytime centroid concentrates at 10:00 and 14:00–16:00. The evening-weighted centroid peaks at 20:00. Every eligible vehicle-CCTV profile was daytime in both periods. Almost every eligible citizen-report profile was evening-weighted. Fixed-camera schedules cannot be inferred directly from the records, but the assigned profiles differ by day type. Every eligible fixed-camera weekend was daytime in both periods, while 108 of 114 eligible fixed-camera weekdays in 2026 were evening-weighted.

ARI was exactly 1 in all twelve stability rounds for k = 2. Each sensitivity run refitted two centroids on its own development profiles and compared assignments on aligned date–method pairs separately for development and 2026. The four runs dropped exact repeats, set the minimum to 10, set it to 40, or matched Jan 1–Jun 11 across years and omitted February 29. ARI was exactly 1 in every comparison of shared profiles. The centroid shares shifted with changes to the fitted data.

In 2026, three historical method averages reconstructed hourly distributions more closely than the two K-means centroids. The baseline selects a prototype using the known enforcement method. K-means uses hourly shares to summarize recurring recording patterns across methods. Estimating the prevalence of illegal parking would require data on enforcement or reporting exposure and independent parking observations.

## Reproduce

Python 3.14 was used for the packaged results. Run the commands from the project directory. An existing environment with the pinned packages can run the scripts directly.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py
python figures.py
python slides.py
```

`analyze.py --csv <path> --output <directory>` accepts the original CP949 CSV at another path. The figure and slide builders accept `--results <directory>` to read tables from there.

Running `python slides.py` regenerates the PDF decks under `presentation/`. The submission archive, extracted copies and video recordings (including the 10-minute, 38-second `Final.mp4`) are kept locally and excluded from this repository.

## Files

| File or directory | Contents |
| --- | --- |
| `presentation/Final Slides.pdf` | Full English presentation, including the LLM Usage appendix |
| `presentation/Full Presentation Script.txt` | English narration organized by slide, with timing and pronunciation cues |
| `presentation/In-Class Slides.pdf` and `presentation/In-Class Notes.txt` | Seven-slide deck and speaking notes for 4–5 minutes |
| `results/audit.json` and exploratory CSVs | Source fingerprint, quality checks, hourly and weekly patterns, and coverage-matched trends |
| `results/model_selection.csv`, `stability_trials.csv`, `evaluation.csv`, and `sensitivity.csv` | Model selection, validation metrics and sensitivity results |
| `results/cluster_*.csv` and `profile_assignments.csv` | Centroids, compositions, and profile-level assignments |
| `results/figures/` | Standalone PDF and PNG charts |

## LLM usage and student verification

The proposal specifies the research question, the date–method profiles, and the planned K-means analysis. OpenAI Codex helped implement and run the pipeline, prepare the English materials, and perform technical checks. The appendix records the student’s confirmation that they reran the pipeline, inspected intermediate data and hourly profiles, verified the clustering metrics, and reviewed the interpretation.
