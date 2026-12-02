# Development diagnostic: model at 7,168 actions

Live acceptance fingerprint: `46e6c2052cd0c62844523f4b50d72dc2935829f7df94145e8071fa8b4a611a38`. Model: `outputs/ppo_resume_3072_retry_s0/model.zip`, SHA-256 `8c4108e583d3302618a003ad0a13ccfac13059562a43ac9319f2eb37d0f1a91e`. Seed 0. These are exploratory diagnostic attempts, not the final evaluation set.

The deterministic attempt chose release all 600 steps and timed out at spawn. Initial probabilities were release 0.1947, forward 0.1331, forward+jump 0.1871, backward 0.1393, left 0.1893, right 0.1566. Release has the largest probability but only a narrow lead; selecting the maximum repeatedly removes the variation available when sampling.

Five sampled attempts produced one success and four falls. This is a very small sample and is not evidence of reliable performance or generalization. Sampling and training both use pseudo-random sequences; seeded results can repeat and are not independent training runs. The raw trajectory and per-attempt outcomes are in this directory.

The first diagnostic invocation failed because running a script by path did not put the repository root on Python's import path. A second failed because SB3 1.2.0 lacks `get_distribution`; the successful `python -m scripts.diagnose_ppo` uses the installed library's internal distribution functions. These errors did not affect the model or live acceptance.
