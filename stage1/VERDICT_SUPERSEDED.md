   # Stage 1 verdict: superseded

   The Stage 1 verdict "FEASIBLE" (stage1/feasibility_summary.csv,
   stage1/feasibility_gate_summary.csv, stage1/gpt-4.1-mini.json,
   stage1/gpt-4.1.json) no longer counts.

   Reason: the comprehension gate used one question per group (5 in total),
   and the model was recorded as "latest", which is not a dated snapshot.

   The Stage 2 comprehension banks replace it. Each bank has 40 questions,
   10 per group, asked 3 times, on the dated snapshots gpt-4.1-mini-2025-04-14
   and gpt-4.1-2025-04-14.

   Overall accuracy:
   - Bank 1: 75% (gpt-4.1-mini), 75% (gpt-4.1)
   - Bank 2: 80% (gpt-4.1-mini), 77.5% (gpt-4.1)

   Both are below the 90% bar per question group. The wrong-answer breakdown
   is in stage2/step1/wrong_answer_table.csv.

   The route decision (main study, Fallback A or Fallback B) must not use the
   Stage 1 verdict.