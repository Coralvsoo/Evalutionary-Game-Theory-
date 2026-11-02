# Decision log

## Role 4

- On 2026-11-02, GPT-4.1-mini completed a 100-decision format check using the `prompt-fix` branch; returned snapshot `gpt-4.1-mini-2025-04-14`, 100% initial valid, 0% fallback, and $0.0337036 including the smoke call. This format check does not clear Gate 1, which also requires 90% comprehension.

- GPT-5-nano and GPT-6-luna were added because comprehension on GPT-4.1-mini and GPT-4.1 was approximately 75–80%, not because of violation rates.
- These are format and screening checks only; they do not clear Gate 1, which also requires 90% comprehension.
- Luna returned no dated ID. The first nano smoke call is missing from the ledger; its cost is unknown.
- Nano fell back on 100 of 100 decisions with empty final replies.

- Planned models for the cost model: `gpt-5-nano`, `gpt-6-luna`, and `gpt-4o-mini`.
- Planned settings: temperature 0.7, top_p 1, and a 64-token output limit.
- `model_client.py` probes each model and records the accepted settings in `config/model_settings.json`; GPT-5-style differences are handled from API errors rather than guessed.
- Smoke tests and 100-call format checks ran on 2026-10-28, Asia/Yekaterinburg, under the $1 task cap. Returned IDs were `gpt-5-nano-2025-08-07`, `gpt-6-luna`, and `gpt-4o-mini-2024-07-18`.
- `gpt-5-nano` accepted `top_p=1` and `max_completion_tokens=64`; the API did not return visible JSON under that limit, producing 100% fallback.
- `gpt-6-luna` accepted `top_p=1` and `max_completion_tokens=64`; it rejected the planned temperature setting, so temperature was omitted based on the API response.
- `gpt-4o-mini` accepted temperature 0.7, top_p 1, and max_tokens 64.
- Format results: `gpt-5-nano` valid-before-fallback 0%, fallback 100%; `gpt-6-luna` 1% and 99%; `gpt-4o-mini` 100% and 0%. Total ledger spend was $0.08732485.
- Prices are copied from the repository's existing pricing file and marked for verification in `config/prices.json`; no new price was invented.
