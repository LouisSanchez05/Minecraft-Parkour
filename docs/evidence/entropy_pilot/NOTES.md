# Greedy trace and entropy pilot

Development comparison on the original fixed course; the course, reward and landing rules were unchanged. Live acceptance fingerprint `46e6c2052cd0c62844523f4b50d72dc2935829f7df94145e8071fa8b4a611a38` matched the source. The same 23,552-action starting model and seed 0 were used for both continuations, each adding 8,192 actions. Evaluation seed 43 was used for both modes and both resulting models. This is one training seed with small development evaluations, not the planned final evaluation.

The original model's greedy trace took two left actions and five forward+jump actions, then release for 593 actions. It timed out on the first platform at approximately (1.238, 11, 2.900). The trajectory and per-step probabilities are in `trace/`. It did not remain exactly at spawn, unlike the earlier 7,168-action model.

| Continuation | Entropy coefficient | Greedy successes / attempts | Greedy falls | Sampled successes / attempts | Sampled falls | Mean successful simulation seconds (sampled) |
| --- | --- | --- | --- | --- | --- | --- |
| Control | 0.01 | 0/10 | 10 | 4/20 (20%) | 16 | 5.325 |
| Lower entropy | 0.001 | 0/10 | 10 | 6/20 (30%) | 14 | 4.975 |

All 60 attempts were recorded, with zero timeouts and zero backend failures. Both greedy policies fell every attempt; repeated greedy attempts at the fixed spawn are not independent course variations. Sampled differences of two successes in 20 are too small to establish a causal improvement, especially using one starting model, one training seed and one evaluation seed. Both models share their initial training history. Sampled trajectories differ as policies diverge; sharing a seed does not make the attempts identical paired trials. Both Minecraft training processes ran concurrently, so their wall times are not a speed comparison.

The legacy resume implementation normally keeps the checkpoint's entropy setting even when a different config is supplied. `scripts/entropy_pilot.py` explicitly changes `model.ent_coef` immediately after loading and checks that the original value was 0.01. Both final models were reloaded to verify their entropy settings and 31,744 total action counts. The control model is `outputs/ppo_entropy_control_s0/model.zip` (SHA-256 `3a98cde831cdb5e258920b05e16a6dd8b36d29b4380dfe1214a63e6872a307f3`); the low-entropy model is `outputs/ppo_entropy_0001_s0/model.zip` (SHA-256 `5e6cc068fe8b8e9607ddfe6989694fb33fd7603df85f119093f7fd2c12ba07a4`). Model files remain local and are not committed.

Both runs completed their 8,192-action budgets; status `actual_steps` is cumulative from the starting checkpoint. The random stream/environment were restarted at resume, so these are continuations, not bitwise reproductions of uninterrupted training. Attempt CSVs, hashes, settings, training monitor files, source fingerprints, and acceptance report are preserved here. The sampled 20% result for the prior model used seed 42 and 30 attempts; it is a separate development comparison, not a matched baseline for these runs.

Recommendation: retain the original setting for the final protocol until replicated training seeds and larger evaluations justify a change. The 30% sampled outcome is promising but does not demonstrate reliable completion or improved greedy performance.
