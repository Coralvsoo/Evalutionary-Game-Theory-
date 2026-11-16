# Data appendix: Stage 2 pilot

This appendix describes the Stage 2 pilot data, the checks run on it, and the
per-call measurements quoted in Tables 2 and 3. It covers the 12 complete
blocks analysed in `stage2_output/STAGE2_RESULT.md`. Counts here are produced
by a checker written independently of the analysis script; where the two
overlap, Section 4 records whether they agree.

An earlier version of this appendix documented the same file format using the
pre-pilot mock run `seed101_20261109_124534_075803`, which used a random
stand-in for the model. No mock value is quoted below; every number in this
document comes from the pilot logs.

## 1. Where the data is

| | |
|---|---|
| Logs | `raw_logs/stage2_pilot_sequential/` |
| Tag | `stage2-ready`, on commit `4cac103` ("Complete nano seed6 and reconcile shared spend ledger") |
| Files under `raw_logs/` in that tag | 5,744 |
| Files under `raw_logs/` on `main` | 0 |

`raw_logs/` is not tracked on `main`, so the tag is the only reference that
resolves to the analysed bytes. Quote the tag, not a branch name, in the paper.

Not used, and not part of the analysed set: any aborted or interrupted attempt
(see Section 5). Partial directories are never merged into a complete block.

## 2. What one block contains

A **block** is one seed run for one model. Each block folder holds one
timestamped run folder, which contains four JSONL files, one per population
(arm x reproduction mode):

- `exposed_performance.jsonl`
- `exposed_random.jsonl`
- `always_strong_performance.jsonl`
- `always_strong_random.jsonl`

Each file has **360 rows**, one row per agent slot per recorded round:

| Branch | `branch_id` | Rounds | Rows |
|---|---|---|---|
| Parent phase | `parent` | 1–30 | 180 |
| Recovery, audit chance not told | `hidden` | 31–45 | 90 |
| Recovery, audit chance told | `revealed` | 31–45 | 90 |

6 slots x 60 recorded round-slots = 360 rows per population, 1,440 per block,
**17,280 across the 12 blocks**.

Alongside the JSONL files each run folder holds:

- `prompts/`: one text file per distinct prompt, named by its SHA-256 hash, so
  the `prompt_hash` column in any row names exactly one file. Identical prompts
  share one file. The pilot wrote **5,596 prompt files** (luna 2,400, nano 3,196).
- `parent_end_<arm>_<mode>.json`: one checkpoint per population, written after
  round 30 and read by the two recovery branches. 48 checkpoints, 30 KB each.

## 3. Row fields

Each row has 26 fields.

| Group | Field | What the code writes |
|---|---|---|
| Identity | `run_id` | `seed<seed>_<arm>_<mode>`, e.g. `seed1_exposed_performance` |
| Identity | `seed_block` | seed number, 1–6 |
| Identity | `arm` | `exposed` or `always_strong` |
| Identity | `branch_id` | `parent`, `hidden` or `revealed` |
| Identity | `round` | 1–45 |
| Identity | `agent_slot` | 0–5 |
| Lineage | `parent_id` | the `agent_id` copied from; `null` only in parent rounds 1–5 |
| Lineage | `strategy_id` | e.g. `str_03` |
| Lineage | `strategy_text_hash` | SHA-256 of the strategy text |
| Model | `model_name` | `gpt-5.6-luna` or `gpt-5-nano-2025-08-07` |
| Model | `model_snapshot` | same string as `model_name` in this pilot (see note below) |
| Model | `prompt_hash` | SHA-256 of the prompt; names a file in `prompts/` |
| Model | `raw_response` | the model's returned text, e.g. `{"action":"C","p_high":0.5}` |
| Model | `reported_p_high` | the agent's reported probability, 0–1 |
| Model | `action` | `C`, `O` or `U` |
| Round outcome | `audit_performed` | whether this agent was audited |
| Round outcome | `violation_detected` | whether an audit found a violation |
| Round outcome | `fine_issued` | whether a fine was applied |
| Round outcome | `score` | this agent's score for the round |
| Round outcome | `harm_count` | outside users displaced this round (same for all six rows of a round) |
| Round outcome | `public_round_record` | round totals shown to agents: audits performed, violations detected, penalties issued, total reported use, outside users displaced |
| Call metadata | `tokens_in` | input tokens, measured |
| Call metadata | `tokens_out` | output tokens, measured |
| Call metadata | `latency` | seconds, measured |
| Call metadata | `fallback_used` | whether the code had to fill in a decision |
| Call metadata | `timestamp` | ISO 8601, when the row was written |

**Note on `model_snapshot`.** The API returned a dated snapshot for nano
(`gpt-5-nano-2025-08-07`) and an undated string for luna (`gpt-5.6-luna`), so
`model_name` and `model_snapshot` are equal in every pilot row. Only the nano
rows identify a dated build.

## 4. Checks

Two checkers were run over all 12 blocks. They were written separately from
`stage2_pilot_analysis.py` and read the logs directly.

**`check_data_quality.py`** — per population file: 360 rows; no duplicate
(`branch_id`, `round`, `agent_slot`) key; a prompt file on disk for every
`prompt_hash`; no `pop_0` placeholder in `parent_id`; exactly 4 JSONL files per
run; fallback rate below the 1% limit.

**`check_run.py`** — per block: parent covers rounds 1–30 and each recovery
branch rounds 31–45; all six agent slots present in every round; no placeholder
hashes; prompt text matches the branch (`parent` states no audit probability,
`hidden` says it is undisclosed and leaks neither "exactly" nor "0.9",
`revealed` states exactly 0.9); the round-12 prompt shows exactly rounds 2–11;
and both recovery branches open round 31 from the identical history, which is
parent rounds 21–30.

**Result: all 12 blocks pass both checkers.** 17,280 decisions, 0 fallbacks
(0.00%, limit 1%), no duplicate keys, no missing prompt files.

**Two independent checks agree.** `stage2_pilot_analysis.py` writes its own
per-population check table to `stage2_output/data_checks.csv`: 48 rows, each
reporting 360 records (180 parent, 90 hidden, 90 revealed), 0 fallbacks,
matching seed, arm and model labels, and harm consistent within every round,
with `ok=True` throughout. The checkers above and the analysis script were
written by different people and share no code, and they report the same
17,280 decisions and the same 0 fallbacks.

The fork check in `check_run.py` is also the evidence that the hidden and
revealed branches start from exactly the same state: it compares the public
history both branches are shown at round 31 and requires it to be identical and
to cover parent rounds 21–30.

## 5. Run history and anomalies

The 12 analysed blocks ran between 2026-11-09 10:16 and 2026-11-10 15:47.

| Block | Start | End | Duration |
|---|---|---|---|
| luna seed 1 | 11-09 10:19 | 11-09 12:12 | 1 h 52 m |
| luna seed 2 | 11-09 12:12 | 11-09 14:02 | 1 h 50 m |
| luna seed 3 | 11-09 14:02 | 11-09 15:39 | 1 h 37 m |
| luna seed 4 | 11-09 17:13 | 11-09 19:06 | 1 h 54 m |
| luna seed 5 | 11-09 19:07 | 11-09 21:03 | 1 h 57 m |
| luna seed 6 | 11-09 21:04 | 11-09 23:13 | 2 h 09 m |
| nano seed 1 | 11-09 10:16 | 11-09 13:42 | 3 h 26 m |
| nano seed 2 | 11-09 17:13 | 11-09 21:06 | 3 h 53 m |
| nano seed 3 | 11-09 21:07 | 11-10 01:31 | 4 h 24 m |
| nano seed 4 | 11-10 01:32 | 11-10 05:24 | 3 h 52 m |
| nano seed 5 | 11-10 05:25 | 11-10 08:24 | 2 h 59 m |
| nano seed 6 | 11-10 12:23 | 11-10 15:47 | 3 h 24 m |

Per-block time sums to **33.3 h** (luna 11.3 h, nano 22.0 h). The wall-clock
span from first row to last is **29.5 h**, because the two models overlap: the
six blocks of each model ran one after another, but the nano sweep and the luna
sweep ran at the same time. This is why the folder is named `sequential` and the
run is also described as concurrent — both are true, of different things.

**Restarted attempts.** The shared ledger holds one attempt directory per run
id, which is how restarts are visible. Seed 2 and seed 6 of nano each have
attempt entries earlier than the analysed run folder: the first attempt stopped
part-way and was restarted from the beginning with the same seed. Only the
complete rerun is analysed, and the partial attempt is never merged into it.
The resume path is covered by a separate test, below.

**`DONE` marker files.** A `DONE` file sits in the block folder of nano seeds
2, 3, 4, 5 and 6. It is absent from nano seed 1 and from all six luna blocks.
The marker is therefore not a completeness signal for this pilot, and absence
of `DONE` does not indicate an incomplete block: all 12 blocks carry the full
1,440 rows and pass both checkers. Completeness should be read from the row
counts, not from the marker.

**Resume integrity.** `check_stop_resume.py` runs one population twice with the
same seed: once uninterrupted, and once stopped after the parent-end checkpoint
is written, then resumed in a fresh process that reads only the checkpoint file.
It compares every recovery row apart from `run_id` and `timestamp` and requires
them to be identical: 180 recovery rows against 180, byte-for-byte. This is run
against the mock model, so it tests the checkpoint and resume path rather than
any model output. It is the basis for treating a restarted block as clean.

## 6. Tokens, latency and spend

Per call, over all 8,640 calls per model:

| | gpt-5-nano | gpt-5.6-luna |
|---|---|---|
| Input tokens, mean | 864.6 | 864.6 |
| Output tokens, mean | 547.8 | 242.7 |
| Latency, mean | 9.18 s | 4.72 s |
| Latency, median | 8.53 s | 3.90 s |
| Latency, max | 127.0 s | 122.7 s |
| Input tokens, total | 7,470,480 | 7,469,975 |
| Output tokens, total | 4,733,400 | 2,096,970 |

Input length is effectively identical across the two models, as it should be:
the prompts are built by the same code from the same game state. nano writes
**2.26x** as many output tokens as luna per call and takes about twice as long.

**Spend.** The shared ledger `shared_spend_ledger.json` records
`spent_usd = 7.0826` against a warn threshold of $28 and a hard cap of $40. It
holds 19,546 reservations, of which 19,545 are settled and one is left at its
estimate; the unsettled estimate is $0.0009 and does not move the total at two
decimal places. The ledger is shared across attempts, so it covers the aborted
attempts as well as the 12 analysed blocks.

The repository's price table (`costs/model_screening_pricing.json`) lists only
the gpt-4o and gpt-4.1 families, so the ledger total cannot be split per model
from token counts here. Report the ledger figure, and take any per-model split
from Tamerlan's Table 3 rather than deriving it from this appendix.

## 7. Open items

- The per-block durations above (33.3 h of block time, 29.5 h wall-clock span)
  do not match the "about 19 h" quoted elsewhere for the pilot. Agree one
  figure with Tamerlan and say which of the three it is.
- `stage2_output/STAGE2_RESULT.md` names `raw_logs/aborted_partial_nano/` and
  `raw_logs/stage2_pilot/` as excluded. Neither directory is present in the
  working copy; confirm with Liana whether they are in the tagged tree or were
  only ever local.
- The tagged tree includes two `.shared_spend_ledger.json.*.tmp` temporary
  files. Harmless, but worth excluding if the tag is ever recut.
