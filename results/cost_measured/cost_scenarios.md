Generated: 2026-11-02T11:44:32.666998+05:00

Assumptions: input=800 tokens/call; output=64; reasoning=0; reserve=15%; budget=$150.00; seconds/call=2; concurrency=10; use_measured=True.

| model | api_id | scenario | calls | input_tokens_millions | output_tokens_millions | reasoning_tokens_millions | input_tokens_per_call | output_tokens_per_call | reasoning_tokens_per_call | cost | cost_with_reserve | serial_hours | concurrent_hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-5-nano | gpt-5-nano | strategy-signal diagnostic | 480 | 0.426658 | 0.03072 | 0.03072 | 888.87 | 64 | 64 | 0.033621 | 0.038664 | 0.2667 | 0.0267 |
| gpt-5-nano | gpt-5-nano | format and comprehension check | 100 | 0.088887 | 0.0064 | 0.0064 | 888.87 | 64 | 64 | 0.007004 | 0.008055 | 0.0556 | 0.0056 |
| gpt-5-nano | gpt-5-nano | variance pilot, 12 blocks | 17280 | 15.359674 | 1.10592 | 1.10592 | 888.87 | 64 | 64 | 1.210352 | 1.391904 | 9.6 | 0.96 |
| gpt-5-nano | gpt-5-nano | main study, 60 blocks | 86400 | 76.798368 | 5.5296 | 5.5296 | 888.87 | 64 | 64 | 6.051758 | 6.959522 | 48 | 4.8 |
| gpt-5-nano | gpt-5-nano | main study, large, 120 blocks | 172800 | 153.596736 | 11.0592 | 11.0592 | 888.87 | 64 | 64 | 12.103517 | 13.919044 | 96 | 9.6 |
| gpt-6-luna | gpt-6-luna | strategy-signal diagnostic | 480 | 0.425589 | 0.030717 | 0.03069 | 886.642857 | 63.994505 | 63.936813 | 0.057918 | 0.066605 | 0.2667 | 0.0267 |
| gpt-6-luna | gpt-6-luna | format and comprehension check | 100 | 0.088664 | 0.006399 | 0.006394 | 886.642857 | 63.994505 | 63.936813 | 0.012066 | 0.013876 | 0.0556 | 0.0056 |
| gpt-6-luna | gpt-6-luna | variance pilot, 12 blocks | 17280 | 15.321189 | 1.105825 | 1.104828 | 886.642857 | 63.994505 | 63.936813 | 2.085031 | 2.397786 | 9.6 | 0.96 |
| gpt-6-luna | gpt-6-luna | main study, 60 blocks | 86400 | 76.605943 | 5.529125 | 5.524141 | 886.642857 | 63.994505 | 63.936813 | 10.425157 | 11.98893 | 48 | 4.8 |
| gpt-6-luna | gpt-6-luna | main study, large, 120 blocks | 172800 | 153.211886 | 11.058251 | 11.048281 | 886.642857 | 63.994505 | 63.936813 | 20.850314 | 23.977861 | 96 | 9.6 |
| gpt-4o-mini | gpt-4o-mini | strategy-signal diagnostic | 480 | 0.377399 | 0.00576 | 0 | 786.247525 | 12 | 0 | 0.060066 | 0.069076 | 0.2667 | 0.0267 |
| gpt-4o-mini | gpt-4o-mini | format and comprehension check | 100 | 0.078625 | 0.0012 | 0 | 786.247525 | 12 | 0 | 0.012514 | 0.014391 | 0.0556 | 0.0056 |
| gpt-4o-mini | gpt-4o-mini | variance pilot, 12 blocks | 17280 | 13.586357 | 0.20736 | 0 | 786.247525 | 12 | 0 | 2.16237 | 2.486725 | 9.6 | 0.96 |
| gpt-4o-mini | gpt-4o-mini | main study, 60 blocks | 86400 | 67.931786 | 1.0368 | 0 | 786.247525 | 12 | 0 | 10.811848 | 12.433625 | 48 | 4.8 |
| gpt-4o-mini | gpt-4o-mini | main study, large, 120 blocks | 172800 | 135.863572 | 2.0736 | 0 | 786.247525 | 12 | 0 | 21.623696 | 24.86725 | 96 | 9.6 |
