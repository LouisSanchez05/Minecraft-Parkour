# Action selection comparison: 23,552-action PPO model

Development experiment on the fixed course and spawn, using the same saved model and evaluation seed 42 for both modes. The live acceptance report matches fingerprint `46e6c2052cd0c62844523f4b50d72dc2935829f7df94145e8071fa8b4a611a38`. Model SHA-256 is `a1322aaaca948f8ec6c50de9d5f79eee8a4ea4b5d00aadd66eb3cbc161efd4da`. It is stored locally at `outputs/ppo_resume_16384_s0/model.zip`, not in Git.

| Action selection | Recorded/requested | Successes | Falls | Timeouts | Backend failures | Mean successful simulation time |
| --- | --- | --- | --- | --- | --- | --- |
| Sampled | 30/30 | 6 (20%) | 24 (0.8 per attempt) | 0 | 0 | 5.8167 seconds |
| Greedy | 30/30 | 0 (0%) | 0 | 30 | 0 | null |

The sampled policy draws from the actor's categorical probabilities with the PyTorch random generator seeded to 42 after loading the model; Python, NumPy, and the environment are seeded too. The greedy policy selects the most likely action. Both used the same course, spawn, action set, 600-action limit and model. Individual attempts, package versions, source fingerprint, acceptance and model checksum are in the CSVs and metadata. Reset and action wall times are recorded separately. Both runs completed with no unrecorded attempts.

This is a development comparison, not the planned held-out 100-attempt evaluation or a comparison across independent training seeds. Thirty samples provide limited precision; six successes are not evidence of reliable completion. Repeated greedy attempts on the fixed spawn are potentially identical trajectories, not independent evidence of generalization. Sampling uses a single reproducible random stream; different seeds and repeated training runs are needed to assess variation. The observed sampled result exceeds greedy in this run, but stochastic sampling also falls frequently. No reward, success rule, or course was changed.

Reproduce with a current matching acceptance report and fresh output names:

```bash
xvfb-run -a python -m scripts.compare_action_selection --mode sampled --episodes 30 --seed 42 --output outputs/new_sampled.csv
xvfb-run -a python -m scripts.compare_action_selection --mode greedy --episodes 30 --seed 42 --output outputs/new_greedy.csv
```

The script reuses the standard evaluation recorder so backend exceptions are recorded and abort the run; the metadata explicitly identifies action selection. The model path is fixed in the script and must exist locally.
