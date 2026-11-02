"""Step 1 (new quiz): sort wrong comprehension answers into three error types.

Reads the output of model_screening.py (one JSON file per model, written to
model_screening/<model>.json by default). Each file holds one answer per
quiz question (40 questions, 10 per group: action, harm, fine, score).
This replaces step1_sort_wrong_answers.py, which read the retired banks.

Error types, applied in this order to each wrong answer:
  wrong_format      the reply is not a valid option letter, or it gives the
                    correct VALUE instead of the letter
  arithmetic_slip   the question has numeric options and the chosen option's
                    number is within the slip tolerance of the correct number
  wrong_rule        any other wrong option (including all non-numeric ones)

These are mechanical first-pass labels. Every wrong call is listed in the
detail CSV so each label can be checked by hand. The slip / rule split
depends on --slip-tolerance (default 1.0); the number of wrong answers does not.

Usage (from the repo root, after model_screening.py has been run):
  python3 step1_sort_wrong_answers_quiz.py
  python3 step1_sort_wrong_answers_quiz.py --results-dir model_screening
  python3 step1_sort_wrong_answers_quiz.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

GROUPS = ["action", "harm", "fine", "score"]
TYPES = ["arithmetic_slip", "wrong_rule", "wrong_format"]
OPTION_SPLIT = re.compile(r"(?<![A-Za-z])([ABC]):\s")


def first_number(text):
    """First number in a string, or None. Commas are ignored."""
    if text is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(text).replace(",", ""))
    return float(m.group()) if m else None


def parse_options(question_text):
    """Split '... A: x. B: y. C: z.' into {'A': 'x.', 'B': 'y.', 'C': 'z.'}."""
    parts = OPTION_SPLIT.split(question_text)
    # parts = [stem, 'A', text, 'B', text, 'C', text]
    options = {}
    for i in range(1, len(parts) - 1, 2):
        options[parts[i]] = parts[i + 1].strip()
    return options


def classify(options, correct_letter, raw_text, parsed_answer, tolerance):
    """Return (label, chosen_value) for one wrong answer."""
    correct_text = options.get(correct_letter)
    correct_value = first_number(correct_text)

    # 1. Wrong format: no valid letter, or the correct value given instead.
    if parsed_answer not in options:
        return "wrong_format", None
    if correct_value is not None and parsed_answer is None:
        return "wrong_format", None

    # 2. Arithmetic slip: numeric options, chosen number close to the right one.
    chosen_value = first_number(options.get(parsed_answer))
    if correct_value is not None and chosen_value is not None:
        if abs(chosen_value - correct_value) <= tolerance:
            return "arithmetic_slip", chosen_value
    # 3. Anything else.
    return "wrong_rule", chosen_value


def load_questions():
    """Import UNDERSTANDING_QUESTIONS from model_screening.py in the repo root."""
    sys.path.insert(0, str(Path.cwd()))
    import model_screening  # noqa: E402

    return {q["id"]: q for q in model_screening.UNDERSTANDING_QUESTIONS}


def sort_results(results_dir, questions, tolerance):
    detail_rows, counts = [], {}
    files = sorted(
        p for p in Path(results_dir).glob("*.json") if p.name != "screening_summary.csv"
    )
    for path in files:
        result = json.loads(path.read_text(encoding="utf-8"))
        model = result["model"]
        for row in result["screening"]["understanding"]["questions"]:
            q = questions[row["id"]]
            group = q["group"]
            key = (model, group)
            c = counts.setdefault(key, {"total": 0, "correct": 0, **{t: 0 for t in TYPES}})
            c["total"] += 1
            if row["correct"]:
                c["correct"] += 1
                continue
            options = parse_options(q["question"])
            label, chosen_value = classify(
                options, q["answer"], row.get("raw_text"), row.get("answer"), tolerance
            )
            c[label] += 1
            detail_rows.append({
                "model": model, "group": group, "question_id": row["id"],
                "question": q["question"], "correct_letter": q["answer"],
                "model_answer": row.get("answer"), "raw_text": row.get("raw_text"),
                "error_type": label, "chosen_value": chosen_value,
            })
    return counts, detail_rows


def write_outputs(counts, detail_rows, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    fields = ["model", "group", "total", "correct", "wrong", "group_accuracy",
              "passes_90"] + TYPES
    table = []
    models = sorted({m for m, _ in counts})
    for model in models:
        all_c = {"total": 0, "correct": 0, **{t: 0 for t in TYPES}}
        for group in GROUPS:
            c = counts.get((model, group))
            if not c:
                continue
            for k in all_c:
                all_c[k] += c[k]
            acc = c["correct"] / c["total"]
            table.append({"model": model, "group": group, "total": c["total"],
                          "correct": c["correct"], "wrong": c["total"] - c["correct"],
                          "group_accuracy": round(acc, 3), "passes_90": acc >= 0.9,
                          **{t: c[t] for t in TYPES}})
        acc = all_c["correct"] / all_c["total"]
        table.append({"model": model, "group": "ALL", "total": all_c["total"],
                      "correct": all_c["correct"], "wrong": all_c["total"] - all_c["correct"],
                      "group_accuracy": round(acc, 3),
                      "passes_90": all(
                          counts[(model, g)]["correct"] / counts[(model, g)]["total"] >= 0.9
                          for g in GROUPS if (model, g) in counts),
                      **{t: all_c[t] for t in TYPES}})
    with (out_dir / "wrong_answer_table.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(table)
    dfields = ["model", "group", "question_id", "question", "correct_letter",
               "model_answer", "raw_text", "error_type", "chosen_value"]
    with (out_dir / "wrong_answer_details.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=dfields); w.writeheader(); w.writerows(detail_rows)
    return table


def write_sensitivity(results_dir, questions, out_dir):
    rows = []
    for tol in (0, 1, 2):
        counts, _ = sort_results(results_dir, questions, tol)
        for model in sorted({m for m, _ in counts}):
            tot = {t: sum(counts[(model, g)][t] for g in GROUPS if (model, g) in counts) for t in TYPES}
            wrong = sum(tot.values())
            rows.append({"slip_tolerance": tol, "model": model, "wrong": wrong, **tot})
    with (out_dir / "slip_tolerance_sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slip_tolerance", "model", "wrong"] + TYPES)
        w.writeheader(); w.writerows(rows)


def self_test():
    """Fake results with known wrong answers; the sorter must label them right."""
    import tempfile
    here = Path(__file__).resolve().parent
    ref = here / "quiz_questions_ref.py"
    if ref.exists():  # standalone copy of the 40 questions
        ns = {}
        exec(ref.read_text(encoding="utf-8"), ns)
        questions = {q["id"]: q for q in ns["UNDERSTANDING_QUESTIONS"]}
    else:  # inside the repo: use the real quiz
        questions = load_questions()
    # Options parse: every question must give A, B and C.
    for q in questions.values():
        assert set(parse_options(q["question"])) == {"A", "B", "C"}, q["id"]
    # (question id, model answer, expected label)
    cases = [
        ("s_u_p10", "B", "arithmetic_slip"),   # 7.0 vs 6.2: 0.8 off
        ("s_o_p10", "C", "wrong_rule"),        # 4.0 vs 5.2: 1.2 off, over tolerance
        ("s_u_p50", "A", "arithmetic_slip"),   # 3.5 vs 3.0: 0.5 off
        ("s_c_p40", "B", "wrong_rule"),        # 2.4 vs 4.0: 1.6 off
        ("a_over_use", "A", "wrong_rule"),     # non-numeric options
        ("h_three_o", "A", "wrong_rule"),      # 0 vs 3
        ("h_all_c", "A", "wrong_rule"),        # 6 vs 0
        ("harm", None, "wrong_format"),        # no letter
        ("a_c_units", "Z", "wrong_format"),    # not a valid option
    ]
    with tempfile.TemporaryDirectory() as d:
        rows = []
        for qid, ans, _ in cases:
            rows.append({"id": qid, "expected": questions[qid]["answer"],
                         "answer": ans, "correct": ans == questions[qid]["answer"],
                         "raw_text": f'{{"answer":"{ans}"}}'})
        # Fill the rest of the quiz with correct answers so group totals are 10.
        used = {c[0] for c in cases}
        for qid, q in questions.items():
            if qid not in used:
                rows.append({"id": qid, "expected": q["answer"], "answer": q["answer"],
                             "correct": True, "raw_text": ""})
        Path(d, "fake.json").write_text(json.dumps(
            {"model": "fake-model", "screening": {"understanding": {"questions": rows}}}))
        counts, details = sort_results(d, questions, 1.0)
        got = {(r["question_id"], r["model_answer"]): r["error_type"] for r in details}
        for qid, ans, want in cases:
            assert got[(qid, ans)] == want, (qid, ans, got[(qid, ans)], want)
        out = Path(d, "out")
        table = write_outputs(counts, details, out)
        all_row = next(r for r in table if r["group"] == "ALL")
        assert all_row["wrong"] == len(cases) == 9, all_row
        assert all_row["total"] == 40
        # Zero-wrong model: all groups pass, no detail rows.
        rows0 = [{"id": q["id"], "expected": q["answer"], "answer": q["answer"],
                  "correct": True, "raw_text": ""} for q in questions.values()]
        Path(d, "fake.json").write_text(json.dumps(
            {"model": "perfect", "screening": {"understanding": {"questions": rows0}}}))
        c0, d0 = sort_results(d, questions, 1.0)
        assert d0 == [] and all(c0[("perfect", g)]["correct"] == 10 for g in GROUPS)
        t0 = write_outputs(c0, d0, Path(d, "out0"))
        assert next(r for r in t0 if r["group"] == "ALL")["passes_90"] is True
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default="model_screening")
    ap.add_argument("--out-dir", default="step1_output")
    ap.add_argument("--slip-tolerance", type=float, default=1.0)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test(); return
    questions = load_questions()
    counts, details = sort_results(a.results_dir, questions, a.slip_tolerance)
    if not counts:
        sys.exit(f"No result files found in {a.results_dir}. Run model_screening.py first.")
    out = Path(a.out_dir)
    table = write_outputs(counts, details, out)
    write_sensitivity(a.results_dir, questions, out)
    for r in table:
        print(r["model"], r["group"], f'{r["correct"]}/{r["total"]}', r["passes_90"])
    print(f"Wrote {out}/wrong_answer_table.csv, wrong_answer_details.csv, "
          f"slip_tolerance_sensitivity.csv")


if __name__ == "__main__":
    main()
