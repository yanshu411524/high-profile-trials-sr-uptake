# Data and code: trial uptake into systematic reviews, 2019 vs 2024

**Study.** Incorporation of high-profile randomised trials into systematic reviews within 12 months: a meta-epidemiological comparison of 2019 and 2024.

**Registration.** https://osf.io/34xd6 (Open Science Framework, registered 3 November 2026).

**Corresponding author.** Liping Chen, chenliping@scu.edu.cn, Division of Biliary Surgery, Department of General Surgery, West China Hospital, Sichuan University.

This repository contains the de-identified trial-level and review-level data, the pair-level judgments, the two independent full-text judgment workbooks, the 56-pair re-verification workbooks, the analysis code, and the printed outputs. It does not contain the OpenAlex API key or the raw bibliographic records.

## Design and analysis timeline

The protocol was registered on 3 November 2026. Citation records were retrieved on 4 November 2026. Title/abstract screening and full-text judgement were completed in November 2026. The full-text judgment had two rounds: in the first, each reviewer judged a batch of trials; in the second, both independently re-judged all 2,486 pairs in identical workbooks; the second-round judgments were analysed. After the full two-reviewer adjudication, 56 pairs remained unresolved; a second-stage audit of this residual set was completed before submission. Fifty-five pairs were locked; one remained unresolved because the review's first online date was outside the 365-day window.

## Use of AI

AI tools were used only for coding, data formatting, and analysis. They were not used for title/abstract screening, full-text eligibility, or the decision that a review used a trial. All eligibility and use decisions were made by the two named reviewers.

## Main results (locked dataset)

- 2019: 166/342 (48.5%)
- 2024: 199/344 (57.8%)
- difference: 9.3 percentage points (95% CI 1.9 to 16.7)
- mean reviews: 1.68 vs 2.32; rate ratio 1.35 (1.06 to 1.73)
- restricted mean time: 284.3 vs 253.4 days; difference 30.8 (14.5 to 47.3)
- hazard ratio: 1.39 (1.13 to 1.70)

## Pre-lock robustness analysis

The pre-lock dataset is in `data/prelock/` and `outputs/prelock_*.txt`. The pre-lock difference was 11.4 percentage points (3.9 to 18.8). The direction and significance were unchanged.

## Scope limitation

The re-verification covered only the 56 pairs that remained unresolved after the full adjudication. The other 2,430 pairs were judged by two reviewers and adjudicated but not re-checked in that step, so residual misclassification cannot be excluded. The 56 were the unresolved pairs that could change the trial-level numerator or the first-day outcome; the remaining uncertain pairs were redundant at the trial level.

## Contents

### `data/`

| File | Rows | Description |
|---|---|---|
| `分析数据_试验级.csv` | 686 | Locked trial-level data: `index_pmid`, `cohort`, `journal`, `index_date`, `n_eligible`, `first_day`, `censored`. |
| `分析数据_综述级.csv` | 1,372 | Locked used trial–review pairs: `citing_pmid`, `journal`, `first_online_date`, `doi`, `nma`, `ipd`, `update`, `registry`, `title`, `record_id`, `index_pmid`, `loc`. |
| `协变量_试验级.csv` | 686 | Trial-level covariates: `oa`, `oa_status`, `n_randomized`, `industry_funding` (funding-statement marker, not a determination of industry funding), `icd11_chapter` (title-keyword grouping, not a formal ICD-11 code). |
| `纳入试验.csv` | 686 | The index trials. |
| `最终判断_裁决后.csv` | 2,486 | Pre-lock pair-level judgments: 1,393 used, 851 not used, 93 uncertain, 149 outside. |
| `最终判断_锁定后.csv` | 2,486 | Locked pair-level judgments: 1,372 used, 877 not used, 88 uncertain, 149 outside; 55 locked, 1 unresolved. |
| `分析数据_试验级_S0/S1/S2/S5.csv` | 686 | Locked sensitivity datasets. |

### `data/prelock/`

- `分析数据_试验级.csv` (686 rows; pre-lock).
- `分析数据_综述级.csv` (1,393 rows; pre-lock).

### `forms/`

- `人工重判_任务一.xlsx`, `人工重判_任务二.xlsx`: the two independent 2,486-pair full-text judgment workbooks.
- `分歧裁决.xlsx`: the joint adjudication of the 849 pairs with disagreement on use.
- `冯磊_复核表.xlsx`, `姚奎_复核表.xlsx`: the two independent 56-pair re-verification workbooks.
- `陈利平_裁决表.xlsx`: the five disagreements and the final adjudications.
- `锁定结果.csv`: all 56 pairs with both reviewers' decisions, the adjudication, the lock status, and the evidence.

### `code/`

- `28_裁决后判断.py`: builds the adjudicated judgments and analysis files.
- `17_提取结局变量.py`: extracts outcome variables.
- `22_敏感性分析.py`, `22_敏感性分析_锁定后.py`: builds the S0/S1/S2/S5 datasets.
- `30_锁定后数据.py`: applies the 55 locks and rebuilds the locked analysis files.
- `18_统计分析.R`, `18b_敏感性统计.R`, `18c_调整模型.R`, `18d_补充估计.R`: the original analysis.
- `18_统计分析_锁定后.R`, `18b_敏感性统计_锁定后.R`, `18c_调整模型_锁定后.R`, `18d_补充估计_锁定后.R`: the final locked analysis.
- `make_figures.py` (+ `arrows.py`): Figures 1 to 5.
- `make_supp_figure_journal.py`: Supplementary Figure S1, the publishing-journal distribution of the eligible reviews.
- `汇总锁定.py`: builds the lock result from the review workbooks.

### `outputs/`

- Locked: `统计结果.txt`, `补充估计.txt`, `18b_output.txt`, `18c_output.txt`.
- Pre-lock: `prelock_统计结果.txt`, `prelock_补充估计.txt`, `prelock_调整模型结果.txt`.

## Software

- Python 3.13.13 (standard library; matplotlib for figures).
- R 4.5.1 with `survival`, `MASS`, `lme4`, `sandwich`, `lmtest` and `igraph`.

The scripts use absolute paths from the original project. Change the `ROOT`, `O`, or `B` path at the top of each script to the local copy before running. `make_figures.py` imports `arrows.py` from the same folder.

## Registration sample

The sample of 100 reviews was drawn before the audit and was not redrawn. The corrected estimates 27.2% (2019) and 73.0% (2024) are pre-audit and are reported as such in the manuscript and Additional file 1.

## Licence

CC0 1.0 Universal. See `LICENSE`.

## Contact

Liping Chen, chenliping@scu.edu.cn.
