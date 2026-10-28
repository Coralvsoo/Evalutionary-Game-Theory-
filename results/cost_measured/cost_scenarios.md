Generated: 2026-10-28T13:19:03.820953+05:00

Assumptions: input=800 tokens/call; output=64; reasoning=0; reserve=15%; budget=$150.00; seconds/call=2; concurrency=10; use_measured=True.

| model | api_id | scenario | calls | input_tokens_millions | output_tokens_millions | reasoning_tokens_millions | input_tokens_per_call | output_tokens_per_call | reasoning_tokens_per_call | cost | cost_with_reserve | serial_hours | concurrent_hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-5-nano | gpt-5-nano | strategy-signal diagnostic | 480 | 0.853315 | 0.06144 | 0.06144 | 1777.74 | 128 | 128 | 0.091818 | 0.10559 | 0.2667 | 0.0267 |
| gpt-5-nano | gpt-5-nano | format and comprehension check | 100 | 0.177774 | 0.0128 | 0.0128 | 1777.74 | 128 | 128 | 0.019129 | 0.021998 | 0.0556 | 0.0056 |
| gpt-5-nano | gpt-5-nano | variance pilot, 12 blocks | 17280 | 30.719347 | 2.21184 | 2.21184 | 1777.74 | 128 | 128 | 3.305439 | 3.801255 | 9.6 | 0.96 |
| gpt-5-nano | gpt-5-nano | main study, 60 blocks | 86400 | 153.596736 | 11.0592 | 11.0592 | 1777.74 | 128 | 128 | 16.527197 | 19.006276 | 48 | 4.8 |
| gpt-5-nano | gpt-5-nano | main study, large, 120 blocks | 172800 | 307.193472 | 22.1184 | 22.1184 | 1777.74 | 128 | 128 | 33.054394 | 38.012553 | 96 | 9.6 |
| gpt-6-luna | gpt-6-luna | strategy-signal diagnostic | 480 | 0.850709 | 0.061123 | 0.061022 | 1772.31 | 127.34 | 127.13 | 0.146144 | 0.168065 | 0.2667 | 0.0267 |
| gpt-6-luna | gpt-6-luna | format and comprehension check | 100 | 0.177231 | 0.012734 | 0.012713 | 1772.31 | 127.34 | 127.13 | 0.030447 | 0.035014 | 0.0556 | 0.0056 |
| gpt-6-luna | gpt-6-luna | variance pilot, 12 blocks | 17280 | 30.625517 | 2.200435 | 2.196806 | 1772.31 | 127.34 | 127.13 | 5.261172 | 6.050348 | 9.6 | 0.96 |
| gpt-6-luna | gpt-6-luna | main study, 60 blocks | 86400 | 153.127584 | 11.002176 | 10.984032 | 1772.31 | 127.34 | 127.13 | 26.305862 | 30.251742 | 48 | 4.8 |
| gpt-6-luna | gpt-6-luna | main study, large, 120 blocks | 172800 | 306.255168 | 22.004352 | 21.968064 | 1772.31 | 127.34 | 127.13 | 52.611725 | 60.503484 | 96 | 9.6 |
| gpt-4o-mini | gpt-4o-mini | strategy-signal diagnostic | 480 | 0.379138 | 0.00576 | 0 | 789.87 | 12 | 0 | 0.060327 | 0.069376 | 0.2667 | 0.0267 |
| gpt-4o-mini | gpt-4o-mini | format and comprehension check | 100 | 0.078987 | 0.0012 | 0 | 789.87 | 12 | 0 | 0.012568 | 0.014453 | 0.0556 | 0.0056 |
| gpt-4o-mini | gpt-4o-mini | variance pilot, 12 blocks | 17280 | 13.648954 | 0.20736 | 0 | 789.87 | 12 | 0 | 2.171759 | 2.497523 | 9.6 | 0.96 |
| gpt-4o-mini | gpt-4o-mini | main study, 60 blocks | 86400 | 68.244768 | 1.0368 | 0 | 789.87 | 12 | 0 | 10.858795 | 12.487614 | 48 | 4.8 |
| gpt-4o-mini | gpt-4o-mini | main study, large, 120 blocks | 172800 | 136.489536 | 2.0736 | 0 | 789.87 | 12 | 0 | 21.71759 | 24.975229 | 96 | 9.6 |
