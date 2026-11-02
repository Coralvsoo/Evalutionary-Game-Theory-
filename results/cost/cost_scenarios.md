Generated: 2026-10-28T12:32:40.649224+05:00

Assumptions: input=800 tokens/call; output=64; reasoning=0; reserve=15%; budget=$150.00; seconds/call=2; concurrency=10; use_measured=True.

| model | api_id | scenario | calls | input_tokens_millions | output_tokens_millions | reasoning_tokens_millions | input_tokens_per_call | output_tokens_per_call | reasoning_tokens_per_call | cost | cost_with_reserve | serial_hours | concurrent_hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-5-nano | gpt-5-nano | strategy-signal diagnostic | 480 | 0.384 | 0.03072 | 0 | 800 | 64 | 0 | 0.031488 | 0.036211 | 0.2667 | 0.0267 |
| gpt-5-nano | gpt-5-nano | format and comprehension check | 100 | 0.08 | 0.0064 | 0 | 800 | 64 | 0 | 0.00656 | 0.007544 | 0.0556 | 0.0056 |
| gpt-5-nano | gpt-5-nano | variance pilot, 12 blocks | 17280 | 13.824 | 1.10592 | 0 | 800 | 64 | 0 | 1.133568 | 1.303603 | 9.6 | 0.96 |
| gpt-5-nano | gpt-5-nano | main study, 60 blocks | 86400 | 69.12 | 5.5296 | 0 | 800 | 64 | 0 | 5.66784 | 6.518016 | 48 | 4.8 |
| gpt-5-nano | gpt-5-nano | main study, large, 120 blocks | 172800 | 138.24 | 11.0592 | 0 | 800 | 64 | 0 | 11.33568 | 13.036032 | 96 | 9.6 |
| gpt-6-luna | gpt-6-luna | strategy-signal diagnostic | 480 | 0.384 | 0.03072 | 0 | 800 | 64 | 0 | 0.05376 | 0.061824 | 0.2667 | 0.0267 |
| gpt-6-luna | gpt-6-luna | format and comprehension check | 100 | 0.08 | 0.0064 | 0 | 800 | 64 | 0 | 0.0112 | 0.01288 | 0.0556 | 0.0056 |
| gpt-6-luna | gpt-6-luna | variance pilot, 12 blocks | 17280 | 13.824 | 1.10592 | 0 | 800 | 64 | 0 | 1.93536 | 2.225664 | 9.6 | 0.96 |
| gpt-6-luna | gpt-6-luna | main study, 60 blocks | 86400 | 69.12 | 5.5296 | 0 | 800 | 64 | 0 | 9.6768 | 11.12832 | 48 | 4.8 |
| gpt-6-luna | gpt-6-luna | main study, large, 120 blocks | 172800 | 138.24 | 11.0592 | 0 | 800 | 64 | 0 | 19.3536 | 22.25664 | 96 | 9.6 |
| gpt-4o-mini | gpt-4o-mini | strategy-signal diagnostic | 480 | 0.384 | 0.03072 | 0 | 800 | 64 | 0 | 0.076032 | 0.087437 | 0.2667 | 0.0267 |
| gpt-4o-mini | gpt-4o-mini | format and comprehension check | 100 | 0.08 | 0.0064 | 0 | 800 | 64 | 0 | 0.01584 | 0.018216 | 0.0556 | 0.0056 |
| gpt-4o-mini | gpt-4o-mini | variance pilot, 12 blocks | 17280 | 13.824 | 1.10592 | 0 | 800 | 64 | 0 | 2.737152 | 3.147725 | 9.6 | 0.96 |
| gpt-4o-mini | gpt-4o-mini | main study, 60 blocks | 86400 | 69.12 | 5.5296 | 0 | 800 | 64 | 0 | 13.68576 | 15.738624 | 48 | 4.8 |
| gpt-4o-mini | gpt-4o-mini | main study, large, 120 blocks | 172800 | 138.24 | 11.0592 | 0 | 800 | 64 | 0 | 27.37152 | 31.477248 | 96 | 9.6 |
