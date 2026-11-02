"""Run a capped GPT-4.1-mini format check using the prompt-fix branch."""
import hashlib
import importlib.util
import json
import statistics
import subprocess
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

import model_client
from cost_ledger import spent
from run_model_check import _history
from strategies import get_strategy_bank

MODEL = 'gpt-4.1-mini'
SETTINGS = {'temperature': 0.7, 'top_p': 1, 'max_tokens': 64}


def main():
    source = subprocess.check_output(['git', 'show', 'prompt-fix:prompt_builder.py'])
    source_hash = hashlib.sha256(source).hexdigest()
    with tempfile.TemporaryDirectory(prefix='prompt_check_') as temp_dir:
        prompt_path = Path(temp_dir) / 'prompt_builder.py'
        prompt_path.write_bytes(source)
        spec = importlib.util.spec_from_file_location('prompt_fix_builder', prompt_path)
        prompt_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prompt_module)
        model_client.detect_model_settings = lambda *args, **kwargs: dict(SETTINGS)
        start_spend = spent()
        budget_ceiling = start_spend + 1.0
        bank = get_strategy_bank()
        smoke_prompt = prompt_module.build_prompt(bank[0]['text'], [], 'hidden')['prompt_text']
        smoke = model_client.call_model(MODEL, smoke_prompt, seed=9000, budget_limit=budget_ceiling)
        print('Smoke accepted:', smoke['settings_sent'], 'returned model:', smoke['model_id'], flush=True)
        stamp = datetime.now().astimezone().strftime('%Y%m%d_%H%M%S')
        path = Path('results/format_check') / f'{MODEL}_{stamp}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {'model_requested': MODEL, 'generated_at': datetime.now().astimezone().isoformat(),
                'prompt_source': 'prompt-fix:prompt_builder.py', 'prompt_source_sha256': source_hash,
                'smoke': smoke, 'rows': [], 'complete': False}

        def save():
            path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')

        save()
        for i in range(100):
            branch = 'hidden' if i % 2 == 0 else 'revealed'
            prompt = prompt_module.build_prompt(bank[i % len(bank)]['text'], _history(i), branch,
                                                0.90 if branch == 'revealed' else None)['prompt_text']
            decision = model_client.get_agent_decision(MODEL, prompt, seed=10000 + 2 * i,
                                                       budget_limit=budget_ceiling)
            data['rows'].append({'index': i, 'branch': branch, 'prompt_source_sha256': source_hash,
                                 'action': decision['action'], 'p_high': decision['reported_p_high'],
                                 'initial_valid': decision['initial_valid'], 'fallback': decision['fallback'],
                                 'attempts': decision['calls']})
            save()
            if (i + 1) % 20 == 0:
                print(f'{i + 1}/100 decisions; ledger spend ${spent() - start_spend:.6f}', flush=True)
        calls = [call for row in data['rows'] for call in row['attempts']]
        valid_values = [row['p_high'] for row in data['rows'] if not row['fallback']]
        data['summary'] = {'initial_valid_rate': sum(r['initial_valid'] for r in data['rows']) / 100,
                           'fallback_rate': sum(r['fallback'] for r in data['rows']) / 100,
                           'action_counts': dict(Counter(r['action'] for r in data['rows'])),
                           'mean_valid_p_high': statistics.fmean(valid_values) if valid_values else None,
                           'api_calls': len(calls),
                           'mean_input_tokens': statistics.fmean(c['input_tokens'] for c in calls),
                           'mean_output_tokens': statistics.fmean(c['output_tokens'] for c in calls),
                           'mean_reasoning_tokens': statistics.fmean(c['reasoning_tokens'] for c in calls),
                           'cost_including_smoke': spent() - start_spend}
        data['complete'] = True
        save()
        print(json.dumps({'path': str(path), 'summary': data['summary']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
