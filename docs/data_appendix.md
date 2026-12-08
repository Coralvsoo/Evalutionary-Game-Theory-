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

**Restarted attempts.** Every run attempt writes a directory
`shared_spend_ledger_attempts_<run id>/` holding `manifest.json` (model, prices,
git commit, start time) and `attempts.jsonl` (one row per API call). There are
16 such directories for 12 analysed blocks, so **four attempts were abandoned
and restarted from the beginning**:

| Abandoned attempt | Model | Calls before stopping | Restarted as |
|---|---|---|---|
| `seed2_20261109_134215` | nano | 1,123 of 1,440 | `seed2_20261109_171221` |
| `seed4_20261109_153902` | luna | 599 of 1,440 | `seed4_20261109_171244` |
| `seed6_20261110_082405` | nano | 503 of 1,440 | `seed6_20261110_121819` |
| `seed6_20261110_121819` | nano | 35 of 1,440 | `seed6_20261110_122303` |

So **three blocks were restarted**: nano seed 2, nano seed 6 (twice), and
**luna seed 4**. The nano seed 2 and luna seed 4 attempts were running at the
same time and were restarted within 23 seconds of each other (17:12:21 and
17:12:44), which is consistent with one interruption on a shared machine rather
than two independent model failures.

Only the complete rerun is analysed in each case. A partial attempt is never
merged into a block: the restart writes a fresh run folder, and the analysis
reads run folders, not attempt directories. Two attempt files end in a truncated
JSON line, which is itself a record of the process being cut off mid-write; both
are in abandoned attempts, and no analysed run folder has one.

**`DONE` marker files.** A `DONE` file sits in the block folder of nano seeds
2, 3, 4, 5 and 6. It is absent from nano seed 1 and from all six luna blocks.
The marker is therefore not a completeness signal for this pilot, and its
absence does not indicate an incomplete block: all 12 blocks carry the full
1,440 rows and pass both checkers. Completeness should be read from the row
counts, not from the marker.

**Code provenance.** Each manifest records the git commit the attempt ran at.
The 12 analysed blocks ran at six different commits (`0dbfab0`, `8063c85`,
`e53bed4`, `d31a60b`, `33c6297`, `241e6bc`), every one of them with
`code_dirty: true`, meaning the working tree had uncommitted changes at run
time. The engine files are nevertheless identical across all six commits:
`game.py`, `prompt_builder.py`, `population.py`, `run.py`, `strategies.py`,
`schema.py`, `model_client.py`, `random_schedule.py` and `spend_ledger.py` have
the same blob hash at each. No committed change to the game, the prompts, the
population or the runner occurred during the pilot. The `code_dirty` flag means
this is established for the committed files, not for whatever was in the working
tree, so it stays a caveat rather than a guarantee.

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
| of which reasoning tokens | 4,305,536 (91.0%) | 1,941,341 (92.6%) |

Input length is effectively identical across the two models, as it should be:
the prompts are built by the same code from the same game state. nano writes
**2.26x** as many output tokens as luna per call and takes about twice as long.
Both models spend over 90% of their output budget on reasoning tokens rather
than on the returned JSON, so the difference is in how long each model reasons,
not in what it writes back.

**Prices.** Each run manifest records the price the run was charged at, taken
from the model pages on 2026-11-03:

| | input / Mtok | cached input / Mtok | output / Mtok |
|---|---|---|---|
| gpt-5-nano-2025-08-07 | $0.05 | $0.005 | $0.40 |
| gpt-5.6-luna | $0.20 | $0.02 | $1.20 |

(`costs/model_screening_pricing.json` lists only the gpt-4o and gpt-4.1
families and does not cover this pilot; use the manifests.) No call in the
pilot used cached input.

**Cost.** Summing `cost_usd` over the attempt rows:

| | Cost |
|---|---|
| nano, 6 analysed blocks | $2.2669 |
| luna, 6 analysed blocks | $4.0103 |
| **12 analysed blocks** | **$6.2772** |
| 4 abandoned attempts | $0.7974 |
| Total | $7.0746 |
| Ledger `spent_usd` | $7.0826 |

The $0.008 difference between the summed rows and the ledger is the two
truncated attempt lines plus one reservation that was left at its estimate and
never settled. This reconciles the two figures quoted elsewhere: **$6.28 is the
12 analysed blocks and $7.08 is the ledger including the four abandoned
attempts.**

**nano costs less despite writing more.** luna's output price is three times
nano's and its input price four times, so nano's 2.26x output volume still
comes to 36% of the pilot's spend against luna's 64%. Output-token count is not
a proxy for cost here.
