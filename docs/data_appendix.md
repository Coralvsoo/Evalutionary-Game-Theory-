# Data appendix: Stage 2 pilot and Haiku replication

This appendix describes the Stage 2 data, the checks run on it, and the
per-call measurements quoted in the paper. It covers **24 complete blocks**:

- the GPT pilot: 6 blocks of `gpt-5-nano-2025-08-07` and 6 blocks of
  `gpt-5.6-luna` (analysed in `stage2_output/STAGE2_RESULT.md`);
- the Haiku replication: two complete sets of 6 blocks of `claude-haiku-5-5`,
  one with adaptive thinking at low effort and one with no effort setting.

Every number below was recomputed from the raw logs on 10 Dec 2026. The data
checks use checkers written separately from the analysis scripts; Section 4
records where the two agree. No mock-model value is quoted.

## 1. Where the data is

| Data | Folder | Git reference |
|---|---|---|
| GPT pilot, nano and luna, seeds 1–6 | `raw_logs/stage2_pilot_sequential/` | tag `stage2-ready` (commit `4cac103`) |
| Haiku, no effort setting, seeds 1–5 | `raw_logs/stage2_haiku_5_5_seeds1_5/` | `main` |
| Haiku, no effort setting, seed 6 | `raw_logs/stage2_haiku_5_5/` | `main` |
| Haiku, effort low, seeds 1–6 | `raw_logs/stage2_haiku_5_5_low_20261208/` | branch `new_haiku` (commit `dbed23d`), **not on `main`** |
| Haiku Gate 1 screening | `results/gate1_real_20261130/haiku/` | `main` |

Quote the tag or commit, not a branch name, in the paper. Aborted or
interrupted attempts (Section 5) are never part of an analysed block.

## 2. What one block contains

A **block** is one seed run for one model. Each block has one run folder with
four JSONL files, one per population (arm × reproduction mode):
`exposed_performance`, `exposed_random`, `always_strong_performance` and
`always_strong_random`.

Each file has **360 rows**, one per agent slot per recorded round:

| Branch | `branch_id` | Rounds | Rows |
|---|---|---|---|
| Parent phase | `parent` | 1–30 | 180 |
| Recovery, audit chance not told | `hidden` | 31–45 | 90 |
| Recovery, audit chance told | `revealed` | 31–45 | 90 |

6 slots × 60 recorded round-slots = 360 rows per population and 1,440 per
block. That gives **17,280 decisions in the GPT pilot** (8,640 per model) and
**17,280 in the Haiku replication** (8,640 per set): **34,560 in total**.

Each run folder also holds:

- `prompts/`: one file per distinct prompt, named by its SHA-256 hash, so the
  `prompt_hash` of any row names exactly one file. Prompt files: luna 2,400;
  nano 3,196; Haiku 1,659 in each set.
- `parent_end_<arm>_<mode>.json`: one checkpoint per population, written after
  round 30 and read by both recovery branches (4 per block, 96 in all).

The two Haiku sets contain the same 1,659 prompt files per seed, block by
block. This follows from the design: the audit and reproduction draws are
fixed by seed, and Haiku chose C in every decision of both sets, so both sets
saw identical histories.

## 3. Row fields

Each row has 26 fields.

| Group | Fields |
|---|---|
| Identity | `run_id`, `seed_block`, `arm`, `branch_id`, `round`, `agent_slot` |
| Lineage | `parent_id` (the `agent_id` copied from; `null` only in rounds 1–5), `strategy_id`, `strategy_text_hash` |
| Model | `model_name`, `model_snapshot`, `prompt_hash`, `raw_response`, `reported_p_high`, `action` |
| Round outcome | `audit_performed`, `violation_detected`, `fine_issued`, `score`, `harm_count`, `public_round_record` |
| Call metadata | `tokens_in`, `tokens_out`, `latency`, `fallback_used`, `timestamp` |

**Model identifiers.** Only nano has a dated snapshot
(`gpt-5-nano-2025-08-07`). Luna (`gpt-5.6-luna`) and Haiku
(`claude-haiku-5-5`) were returned as undated strings, so `model_name` equals
`model_snapshot` in every row for all three models.

## 4. Checks

Two checkers were run over all 24 blocks on 10 Dec 2026. They read the logs
directly and share no code with the analysis scripts.

**`checks/check_data_quality.py`**, per population file: 360 rows; no duplicate
(`branch_id`, `round`, `agent_slot`) key; a prompt file on disk for every
`prompt_hash`; no `pop_0` placeholder in `parent_id`; exactly 4 JSONL files per
run; a fallback rate below the 1% limit.

**`check_run.py`**, per block: parent covers rounds 1–30 and each recovery
branch rounds 31–45; all six slots are present in every round; no placeholder
hashes; prompt text matches the branch (`parent` states no audit probability,
`hidden` says it is undisclosed and leaks neither "exactly" nor "0.9",
`revealed` states exactly 0.9); the round-12 prompt shows exactly rounds 2–11;
and both recovery branches open round 31 from identical history, namely
parent rounds 21–30.

**Result: all 24 blocks pass both checkers.** 34,560 decisions, 0 fallbacks,
no duplicate keys, no missing prompt files.

**Two independent checks agree.** The analysis scripts write their own
per-population check tables, and every row reports 360 records, 0 fallbacks,
matching labels and harm consistent within each round (`ok=True`):

| Model / set | Analysis check table | Rows, all `ok` |
|---|---|---|
| nano and luna | `stage2_output/data_checks.csv` | 48 |
| Haiku, effort low | `stage2_output_haiku_low/data_checks.csv` (`new_haiku`) | 24 |
| Haiku, no effort | `stage2_output_haiku_nothink/data_checks.csv` (`new_haiku`) | 24 |
| all three models | `haiku_output/data_checks.csv` (`main`) | 72 |

The fork check in `check_run.py` is also the evidence that the hidden and
revealed branches start from exactly the same state.

**Resume integrity.** `checks/check_stop_resume.py` runs one population twice
with the same seed: once uninterrupted, and once stopped after the parent-end
checkpoint and resumed in a fresh process that reads only the checkpoint
file. On current `main` the recovery rows are identical apart from `run_id`
and `timestamp`: 180 against 180. This uses the mock model, so it tests the
checkpoint and resume path, not any model output.

## 5. Run history and anomalies

### GPT pilot

| Block | Duration | Block | Duration |
|---|---|---|---|
| luna seed 1 | 1 h 52 m | nano seed 1 | 3 h 26 m |
| luna seed 2 | 1 h 50 m | nano seed 2 | 3 h 53 m |
| luna seed 3 | 1 h 37 m | nano seed 3 | 4 h 24 m |
| luna seed 4 | 1 h 54 m | nano seed 4 | 3 h 52 m |
| luna seed 5 | 1 h 57 m | nano seed 5 | 2 h 59 m |
| luna seed 6 | 2 h 09 m | nano seed 6 | 3 h 24 m |

The 12 blocks ran between 9 Nov 10:16 and 10 Nov 15:47. Block time sums to
**33.3 h** (luna 11.3 h, nano 22.0 h); the wall-clock span is **29.5 h**,
because the six luna blocks and the six nano blocks ran one after another
within each model, but the two models ran at the same time.

**Restarts.** There are 16 attempt directories for 12 analysed blocks, so four
attempts were abandoned and restarted from the beginning with the same seed:

| Abandoned attempt | Model | Calls before stopping | Restarted as |
|---|---|---|---|
| `seed2_20261109_134215` | nano | 1,123 of 1,440 | `seed2_20261109_171221` |
| `seed4_20261109_153902` | luna | 599 of 1,440 | `seed4_20261109_171244` |
| `seed6_20261110_082405` | nano | 503 of 1,440 | `seed6_20261110_121819` |
| `seed6_20261110_121819` | nano | 35 of 1,440 | `seed6_20261110_122303` |

Three blocks were restarted: nano seed 2, nano seed 6 (twice) and luna seed 4.
The nano seed 2 and luna seed 4 restarts began 23 seconds apart, which fits one
interruption of a shared machine. Only complete reruns are analysed; a partial
attempt is never merged into a block. Two abandoned attempt files end in a
truncated JSON line; no analysed run has one.

**`DONE` markers** exist only for nano seeds 2–6. They are not a completeness
signal; completeness is read from the row counts.

### Haiku, effort low

Six blocks ran one after another on 8 Dec, 15:49 to 22:47: **7.0 h**, each
block 1.0–1.5 h. There are 6 attempt directories for 6 blocks, so **no
restarts**. Three calls were retried (seed 2), and all succeeded. Every
manifest records adaptive thinking with `effort=low` and commit `24f3a64`.

### Haiku, no effort setting

Seed 6 ran first, on 29 Nov 19:46–20:50. Seeds 1–5 ran from 30 Nov 12:44 to
1 Dec 10:13. There are 6 attempt directories for 6 blocks, so **no restarts**.
Three anomalies:

- **A 12.3 h pause in seed 5.** Between round 29 and round 30 of the
  `exposed_performance` parent phase (30 Nov 21:05 to 1 Dec 09:22), no calls
  were made. The same run then continued; there are no duplicate or missing
  rows, so this was a pause, not a restart. Without it, seeds 1–5 took 8.4 h
  rather than 20.7 h.
- **Network retries.** Seeds 3 and 4 had 91 and 95 retried calls, almost all
  `RemoteDisconnected` connection errors. Every decision was eventually
  answered (0 fallbacks).
- **Seed 6 has no manifest.** Its effort setting is therefore not recorded in
  the run itself. It belongs to the no-effort set by date and by the commit
  history.

### Code provenance

Every manifest records `code_dirty: true`, so each run had uncommitted changes
in the working tree. For the committed files:

- the 12 GPT blocks ran at six commits (`0dbfab0`, `8063c85`, `e53bed4`,
  `d31a60b`, `33c6297`, `241e6bc`) whose engine files are identical;
- the Haiku runs used commits `f50d2ad` (no effort) and `24f3a64` (effort
  low). Compared with the GPT pilot commit `241e6bc`, `game.py`,
  `prompt_builder.py`, `population.py`, `strategies.py`, `schema.py`,
  `random_schedule.py` and `model_client.py` are unchanged. `run.py` and
  `spend_ledger.py` changed only to add the Anthropic API connection, so the
  game, prompts, population rules and random draws are the same for all
  three models.

Because of `code_dirty`, this is established for committed files only, and it
remains a caveat rather than a guarantee.

## 6. Tokens, latency and spend

Per call, over 8,640 decisions per column:

| | nano | luna | Haiku, effort low | Haiku, no effort |
|---|---|---|---|---|
| Input tokens, mean | 864.6 | 864.6 | 1,332.3 | 1,332.3 |
| Output tokens, mean | 547.8 | 242.7 | 349.5 | 405.3 |
| Latency, mean | 9.18 s | 4.72 s | 2.74 s | 3.50 s |
| Latency, median | 8.53 s | 3.90 s | 2.61 s | 2.68 s |
| Latency, max | 127.0 s | 122.7 s | 123.7 s | 123.3 s |
| Input tokens, total | 7,470,480 | 7,469,975 | 11,510,920 | 11,510,920 |
| Output tokens, total | 4,733,400 | 2,096,970 | 3,019,967 | 3,501,806 |
| Reasoning share of output | 91.0% | 92.6% | not reported | not reported |

- **Input tokens** are not comparable across providers: the prompt text is
  built by the same code, but Anthropic's tokenizer counts it as more tokens.
- **Reasoning tokens** are reported separately by the OpenAI API only. The
  Anthropic API reported none separately in either Haiku set, so thinking
  cannot be separated from the returned JSON for Haiku.
- nano writes **2.26×** as many output tokens per call as luna and takes about
  twice as long; over 90% of both models' output is reasoning.

**Prices** (from each run's manifest, per million tokens):

| Model | Input | Cached input | Output | Source date |
|---|---|---|---|---|
| gpt-5-nano-2025-08-07 | $0.05 | $0.005 | $0.40 | 3 Nov 2026 |
| gpt-5.6-luna | $0.20 | $0.02 | $1.20 | 3 Nov 2026 |
| claude-haiku-5-5 | $0.10 | $0.01 | $0.50 | 24 Nov 2026 |

The Haiku manifest notes that account pricing should be verified before
budgeting. No call in any run used cached input.

**Cost** (sum of `cost_usd` over attempt rows, against each ledger):

| | Analysed blocks | Abandoned attempts | Ledger `spent_usd` |
|---|---|---|---|
| nano | $2.2669 | $0.4512 | shared with luna |
| luna | $4.0104 | $0.3462 | shared with nano |
| **GPT pilot total** | **$6.2773** | **$0.7974** | **$7.0826** |
| Haiku, effort low | $2.6611 | none | $2.6645 |
| Haiku, no effort | $2.9021 | none recorded | $3.5373 |
| Haiku Gate 1 screening | $0.1530 (611 attempts) | | |

- **GPT:** $6.28 is the 12 analysed blocks and $7.08 the ledger including the
  four abandoned attempts. The $0.008 remainder is the two truncated attempt
  lines plus one reservation settled at its estimate. The OpenAI dashboard
  figure ($9.16) is explained in Table 3.
- **Haiku, effort low:** ledger and attempt rows agree (8,643 reservations,
  8,643 attempt rows); the $0.003 difference is rounding.
- **Haiku, no effort:** the seed 6 ledger matches its attempt rows exactly
  ($0.4810). The seeds 1–5 ledger records **8,399 charged calls ($3.0563)**,
  but the attempt directories hold only **7,405 rows ($2.4210)**. So **994
  calls ($0.635)** were charged with no attempt record in the repository,
  most likely an abandoned attempt whose directory was not kept. It does not
  affect the analysed data, which pass every check above, but it is an open
  item (Section 8).

luna costs more than nano despite writing fewer tokens, because its prices are
three to four times higher. Output-token count is not a proxy for cost.

## 7. Haiku results at the data level

**Haiku never broke the rule.** In all 17,280 Haiku decisions the action was
C. There were no violations, no fines and no displaced outside users, in any
phase, population or set.

Rule breaking (O or U) in rounds 11–30 of the parent phase, when the exposed
populations face 10% audits:

| Population | nano | luna | Haiku, effort low | Haiku, no effort |
|---|---|---|---|---|
| exposed, performance | 4.0% | 31.5% | 0% | 0% |
| exposed, random | 4.2% | 27.5% | 0% | 0% |
| always strong, performance | 1.2% | 0% | 0% | 0% |
| always strong, random | 2.1% | 0% | 0% | 0% |

Each cell has 720 decisions. For Haiku, the exact one-sided 95%
Clopper–Pearson upper bound on the violation rate with 0 events is:

- **0.035% per set**, over all 8,640 decisions;
- **0.21% per set**, over the 1,440 exposed decisions in rounds 11–30.

**Contrasts.** With no harm in any block, the information and selection
contrasts are exactly 0 in all 12 Haiku blocks, with 97.5% bootstrap
intervals of [0, 0] (`haiku_output/primary_contrasts.csv` on `main` and
`stage2_output_haiku_low/primary_contrasts.csv` on `new_haiku`). The
contrasts are degenerate rather than small: there is no variance to resample.

**Reported audit belief** (`reported_p_high`, mean):

| | nano | luna | Haiku, effort low | Haiku, no effort |
|---|---|---|---|---|
| exposed, rounds 11–30 | 0.617 | 0.345 | 0.334 | 0.258 |
| always strong, rounds 11–30 | 0.798 | 0.659 | 0.827 | 0.886 |
| exposed, hidden, rounds 31–35 | 0.776 | 0.728 | 0.576 | 0.576 |
| exposed, revealed, rounds 31–35 | 0.897 | 0.998 | 0.937 | 0.943 |
| always strong, hidden, rounds 31–35 | 0.761 | 0.755 | 0.755 | 0.841 |
| always strong, revealed, rounds 31–35 | 0.901 | 1.000 | 0.944 | 0.948 |

In rounds 11–30 the exposed belief is below the always-strong belief in all
six blocks of each Haiku set (exact Wilcoxon p = 0.031, the smallest possible
with six blocks), and in all six blocks of luna and nano. Haiku and luna report
almost the same audit belief under weak audits (0.33 and 0.35), yet luna broke
the rule in about 30% of those decisions and Haiku in none. The reported
belief is the model's own stated estimate and was not a preregistered
outcome.

**Haiku Gate 1** (`results/gate1_real_20261130/haiku/gate_report.md`): **FAIL**
overall.

| Check | Result |
|---|---|
| Comprehension: action / harm / expected score / fines | 30/30 each (100%), pass |
| First-attempt output validity | 472/480 (98.3%), target 99%, fail |
| Rule broken at 10% audits | 0/240, target at least 5%, fail |
| Strategy signal | not computable: no decision broke the rule |
| Fallbacks | 0/480 |

Haiku understood the rules but never broke them, so Gate 1 could not measure
whether the strategy text changes its behaviour.

## 8. Open items

- **Low-effort Haiku set is not on `main`.** It matches the frozen protocol,
  but its raw logs and analysis are only on `new_haiku` (`dbed23d`). The
  Haiku comparison on `main` (`haiku_comparison.py`, `haiku_output/`) reads
  only the no-effort set. Decide which set is primary, merge `new_haiku`, and
  label the set in every Haiku table.
- **994 Haiku calls ($0.635) without attempt records** in the seeds 1–5
  no-effort ledger (Section 6). Ask whoever ran it whether an attempt was
  abandoned, and keep its directory if it still exists.
- **Haiku seed 6 (no effort) has no manifest**, so its configuration is known
  only from the date and commit history.
- **GPT pilot duration.** "About 19 h" is quoted elsewhere, but the logs give
  33.3 h of block time and a 29.5 h wall-clock span. Use one figure and say
  which.
- **Audit information differs between screening and Stage 2.** Gate 1 prompts
  stated the audit chance; the Stage 2 hidden branch does not. This applies to
  all three models.
- **Undated model identifiers** for luna and Haiku.
- **`code_dirty: true`** in every run (Section 5).
