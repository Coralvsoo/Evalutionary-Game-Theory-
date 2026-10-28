# Decision log

## Role 4

- Planned models: `gpt-4o-mini` and `gpt-4.1-mini`; `gpt-4.1-nano` is excluded because it was shut down.
- Planned settings: temperature 0.7, top_p 1, and a 64-token output limit.
- `model_client.py` probes each model and records the accepted settings in `config/model_settings.json`; GPT-5-style differences are handled from API errors rather than guessed.
- Real format-check results and exact API model IDs belong in `results/format_check/` after credentials are available.
- Prices are copied from the repository's existing pricing file and marked for verification in `config/prices.json`; no new price was invented.
