# Curriculum versus control, training seed 1

The one-gap live acceptance report passed for experiment fingerprint `c5cfb2bcc89c1a699d6c80b5312f7cc32bcf4a3089147fb1448d37b7d6885df0`, with 20 resets, movement, jump, fall/reset, three scripted completions and timeout. The original-course acceptance remains in force. The experiment script was changed only to accept a configurable training seed and output path; the one-gap acceptance was rerun after that change.

Both models started from scratch using seed 1 and the same PPO configuration. Curriculum used 4,096 one-gap actions followed by 4,096 original-course actions; control used 8,192 original-course actions. Both completed their budgets. Their original-course sampled evaluation used seed 47, 20 attempts per model, and the final model after its final update.

| Model | Completions | Falls | Timeouts | Backend failures | Mean successful simulation time |
| --- | --- | --- | --- | --- | --- |
| Curriculum | 6/20 (30%) | 14/20 (0.7/attempt) | 0 | 0 | 5.95 s |
| Control | 8/20 (40%) | 12/20 (0.6/attempt) | 0 | 0 | 5.61875 s |

All requested attempts are recorded. In the prior seed-0 pilot, curriculum scored 11/30 and control 6/30, using evaluation seeds 45 and 46. The ordering reversed for seed 1. The evaluation seeds and attempt counts differ across the two training seeds, so don't pool attempts as independent training runs or claim the difference is a controlled estimate of average performance. Two training seeds and small fixed-course samples cannot establish which schedule is better or that either generalizes. Greedy evaluation and seed 2 were not run in this experiment.

Curriculum model: `outputs/curriculum_curriculum_s1/model.zip`, SHA-256 `fbaaff045545c6697caff2febefc17aabf4e5b7c4b3b031ebae4541cc4217441`. Control: `outputs/curriculum_control_s1/model.zip`, SHA-256 `81324edf32617c6b6519c6a138707e1f72d12d8637eb9ba9b26cbc4e0de1883c`. Model files remain local and are not in Git. The run logs, metadata, per-attempt records and acceptance report are preserved in this directory.
