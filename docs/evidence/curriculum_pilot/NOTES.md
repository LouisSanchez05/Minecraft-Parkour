# One-gap curriculum development pilot

One-gap live acceptance passed: 20 consistent resets, movement, jumping, fall/reset, three scripted landings and a 600-action timeout. The report binds the curriculum script and original code to experiment fingerprint `b69988b8666609c8a7e06f9e7e4c2124b9dec15d6a017ec1c94d4f4255388475`. The original-course acceptance also remained in force. All 30 unit tests passed. One-gap success requires the same strict two-sample surface landing as the original task.

Two models were trained from scratch with seed 0 and identical PPO settings for 8,192 total actions. Curriculum spent 4,096 actions on one gap followed by 4,096 on the original two-gap course; control spent all 8,192 on the original course. They have equal total interaction but unequal original-course exposure. Both processes ran concurrently; model selection was fixed to final model after the last update. Logs and plans are preserved in `curriculum/` and `control/`.

All evaluations below are on the original course, fixed spawn, with strict original success criteria. Sampled runs used seeds 45 (10 attempts) and 46 (20 attempts); greedy used seed 45 (5 attempts). There were no timeouts, backend failures or missing attempts.

| Training schedule | Sampled seed 45 | Sampled seed 46 | Sampled total | Falls / attempt | Mean successful simulation time | Greedy |
| --- | --- | --- | --- | --- | --- | --- |
| Curriculum | 4/10 | 7/20 | 11/30 (36.7%) | 19/30 (0.633) | 5.786 s | 0/5, five falls |
| Original-course control | 1/10 | 5/20 | 6/30 (20%) | 24/30 (0.8) | 5.217 s | 0/5, five falls |

The curriculum result is promising but does not establish an improvement: only one model per schedule and 30 sampled attempts were tested. The attempt outcomes are not independent training seeds; shared evaluation seeds do not make trajectories identical paired samples. Both models start with the same initialization seed and experience different tasks and numbers of resets. Fixed-spawn deterministic repeats do not establish generalization. Both greedy models still failed all attempts. This is development evidence, not final model selection or a held-out final evaluation.

During sampled training, curriculum's one-gap stage had 26 successes and 28 falls in 54 completed episodes; its original stage had 14 successes and 26 falls in 40 completed episodes. The control had 18 successes and 63 falls in 81 completed original-course episodes. These are changing-policy training data and not evaluation performance. The stages' reward scales differ (one-gap finish after one checkpoint), so compare course completion rather than raw episode returns. On stage transition the environment and rollout state are reset while the model and optimizer continue; SB3's rolling training metrics can include prior-stage episodes.

Local final models: `outputs/curriculum_curriculum_s0/model.zip`, SHA-256 `730713d4f3a67833013d7f0e265e66cd61af4a6a94e746dbbcd852a481c5db0e`; and `outputs/curriculum_control_s0/model.zip`, SHA-256 `487dfd583b125bb062fc4be63173e091c6aa804e9bf85aec444d3ab91933ada4`. Models and intermediate checkpoints remain on the original machine and are excluded from Git. Checkpoints are taken during collection before the next update; final models are saved after the final update.

The stage-one shortcut makes the middle platform the final platform, so success and +10 are awarded after a single jump. The agent's next-target position and movement features have the same meaning, but the checkpoint-fraction feature and reward/terminal distribution differ at that final transition. This is a training aid, not a claim that the original course was solved on every attempt.
