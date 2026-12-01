# Experiments and team handoff

## Evidence rules

Only live Minecraft runs establish environment behavior. Unit tests and fake
backends establish code properties. Acceptance is required before training or
evaluation and must match the current source fingerprint. Historical evidence
is preserved without claiming it verifies modified source.

Every evaluation denominator includes recorded successes, falls, timeouts,
normal unexpected backend exits and caught backend exceptions. Requested but
unrecorded attempts are disclosed separately, not silently counted as successes
or invented failures. Mean completion time uses successes only; with no success
it is null. Falls per attempt is binary because one fall terminates an attempt.
Simulation time is steps/20; action wall time and reset wall time are distinct.

## Historical evidence

`evidence/historical/acceptance.json` passed 20 resets, movement, jumping,
fall/reset, three scripted completions and timeout for fingerprint
`799b893fb96615b87718f2d4fcde301fd22aa4057988271c8f6b852ccc10a606`.
This is the pre-change implementation, not the stricter November 30 detector.
The original outputs remain in Ubuntu `~/minecraft-parkour/outputs/`.

The historical random CSV contains 100 attempts. The scripted CSV contains
three successful attempts, although metadata requested five. The two missing
outcomes are unknown. Exact summaries are provided alongside current summaries
in `evidence/current`; historical action timing excludes reset overhead.

| Historical policy | Recorded / requested | Completions | Falls/attempt | Timeouts | Backend failures | Mean successful simulation time |
| --- | --- | --- | --- | --- | --- | --- |
| Random, seed 0 | 100 / 100 | 16 (16%) | 0.84 | 0 | 0 | 8.4125 s |
| Scripted, seed 0 | 3 / 5 | 3/3 recorded | 0 | 0 | 0 recorded | 2.85 s |

## Current development run

Fresh live acceptance passed for fingerprint
`6c56b41fadb561077dee3617fa71efaea10a6a5e708b33ed79023fcd569efe3c`.
The checks include 20 consistent resets, motion, jumping, fall/reset, three
scripted completions and exact 600-action timeout. Current baseline and pilot
outcomes are recorded below and in the per-attempt evidence files.

| Current policy | Recorded / requested | Completions | Falls/attempt | Timeouts | Backend failures | Mean successful simulation time |
| --- | --- | --- | --- | --- | --- | --- |
| Random, seed 0 | 10 / 10 | 1 (10%) | 0.90 | 0 | 0 | 9.60 s |
| Scripted, seed 0 | 10 / 10 | 10 (100%) | 0 | 0 | 0 | 2.85 s |
| PPO pilot, training seed 0 | 10 / 10 | 0 (0%) | 0 | 10 | 0 | null |

Random action throughput was 132.12 steps/s, falling to 6.42 steps/s with resets;
mean reset was 17.01 s. Scripted action throughput was 109.58 steps/s, falling
to 3.28 with resets; mean reset was 16.85 s. First launch is included in reset
averages. A 4,096-action pilot therefore projects roughly 11–21 minutes across
these observed episode mixes; the 15-minute cap limits exposure and may interrupt
the run. Longer learned episodes could improve end-to-end step throughput.

For a candidate 32,768-action run, these baseline rates imply about 85–166
minutes per seed (4.3–8.3 hours for three seeds), before evaluation and PPO
overhead. Final 100-attempt evaluation adds roughly 25–30 minutes per model
if short episodes persist. These are projections, not measured training times.
The budget is a recommendation for a scheduled experiment, not authorization
to start hours of unattended training. Revise the estimate using pilot timing.

Baseline sampling uses seed 0 and ten attempts per policy to measure reset
overhead before committing to a longer experiment. This is a development sample,
not the planned 100-attempt final PPO evaluation. All files use new output paths.
PPO settings are `configs/ppo.json`: n_steps=1024, batch_size=64, 10 epochs,
learning_rate=0.0003, gamma=0.99, lambda=0.95, clip=0.2, entropy=0.01,
value weight=0.5, gradient limit=0.5, separate actor/critic [64,64] Tanh MLPs.
CPU uses one Torch thread.

The completed pilot used 4,096 actions (four rollouts), seed 0, with a 15-minute
wall limit. Its status is `complete`, with exactly 4,096 actions in 642.95 seconds
(10.72 minutes, 6.37 actions/s including resets and PPO work). Forty complete
training attempts were recorded: six successes and 34 falls, totaling 4,057
actions. The last 39 actions belong to a partial attempt and are excluded from
the completed-attempt denominator.
These stochastic, changing-policy training outcomes are not final evaluation.

The additional diagnostic trajectory chose action 0 (release) for all 600
actions and remained exactly at (0.5,11,1.5) before timing out. It is diagnostic
evidence, not an eleventh member of the ten-attempt evaluation set.

The final saved model's deterministic evaluation had ten timeouts, no checkpoint
progress, no falls and no backend failures. Every return was -6.0 and every
attempt lasted 600 actions (30 nominal simulation seconds). Mean completion time
is null because there were no successes. Evaluation reset time averaged 19.58 s,
action throughput was 125.39 actions/s, and reset-inclusive throughput was 24.62
actions/s. Longer stalled attempts amortize resets better; this higher throughput
does not indicate better parkour. The ten-attempt evaluation took about 244
seconds including measured resets and actions.

The policy remains exploratory during training: reported entropy magnitude near
1.77 is close to the six-action maximum ln(6)=1.79. Intermediate sampled
successes and changes in mean return do not establish reliable deterministic
completion. Four PPO updates are too little evidence to freeze final settings.
The diagnostic trajectory and [training plot](evidence/current/pilot_learning.png)
support behavior inspection. Final evaluation has not been used for tuning;
these ten attempts are explicitly development diagnostics.

The first ten completed training attempts averaged -3.856 return with one
success; the last ten averaged -4.172 with one success. This small sample does
not show sustained improvement. SB3's final progress row describes rollout four
and optimization metrics from the preceding update (30 optimizer epochs);
the final model was saved after the fourth update, for 40 epochs in total.
Do not interpret that logger timing as a missing fourth policy update.

Recommendation: keep PPO and the current task rules. Run a separate 32,768-action
development pilot with this configuration before freezing the three-seed final
experiment. At the measured pilot training rate, that budget projects about
86 minutes per seed; shorter learned episodes could push it toward the 166-minute
baseline bound. A 100-attempt evaluation projects about 41 minutes/model for
timeout-heavy behavior. Reserve roughly 6–10 hours for three final seeds plus
evaluation, and define a wall budget explicitly. No such long run was launched.

## Final experiment protocol — freeze before final evaluation

1. Use pilot learning curves, actual completion/failure categories, a diagnostic
   trajectory and measured end-to-end throughput to choose one common budget.
   The recommended next development budget is 32,768 actions, not a promise of
   sufficient learning. Estimate reset-heavy runtime as well as action throughput.
2. Record the chosen config checksum, exact step budget, source fingerprint,
   package lock and expected wall budget before launching the three final runs.
   Final runs are not launched unattended by this handoff.
3. Train independent seeds 0, 1 and 2 using exactly the same settings and action
   budget, in new directories. Require `status.json` to say `complete` and actual
   steps to equal requested steps. Interrupted runs do not qualify.
4. **Checkpoint selection rule:** select `model.zip` saved after the final update
   at the fixed action budget for each seed. Do not select the checkpoint with
   the best final-test score. Intermediate action-interval checkpoints are for
   recovery/diagnostics and are saved before the subsequent policy update.
5. Evaluate each selected model deterministically for 100 attempts, evaluation
   seed 0, same geometry/spawn, action space, observations and 600-action limit.
   Save the model SHA256 in evaluation metadata. No learning during evaluation.
6. Report results separately for each training seed: requested/recorded attempts,
   completions/rate, falls per attempt, timeouts, backend exits/exceptions,
   unknown/unrecorded attempts and mean simulation completion time among successes.
   Aggregate only after presenting all three runs; training seeds are the
   independent replicates. Repeated deterministic attempts are not independent
   evidence of generalization.

Example commands inside the active Ubuntu environment, after the budget is frozen:

```bash
export LIBGL_ALWAYS_SOFTWARE=1
# Example budget only: replace consistently if pilot evidence calls for it.
for seed in 0 1 2; do
  xvfb-run -a python -m parkour train --seed "$seed" --steps 32768 --config configs/ppo.json --output "outputs/final_ppo_s${seed}"
done
for seed in 0 1 2; do
  xvfb-run -a python -m parkour evaluate --policy ppo --model "outputs/final_ppo_s${seed}/model.zip" --episodes 100 --seed 0 --output "outputs/final_ppo_s${seed}_eval.csv"
  python -m parkour summarize "outputs/final_ppo_s${seed}_eval.csv"
done
```

These are manual next-stage commands, not evidence that final runs exist.

## Artifact retrieval

New run outputs are local to this checkout at
`C:/Personal/Fall2026/AI/final/outputs/` (same files under the WSL mount).
The pilot's final model is `outputs/ppo_pilot_s0/model.zip`; checkpoint snapshots
are `checkpoint_*.zip`, and failed-run recovery is `interrupted.zip` if saved.
Copy these files together with config, metadata and status before moving a run
to another machine. Checksums and available files are recorded by
`scripts/package_evidence.py`. A Git clone contains compact evidence, not these
ignored model archives. Joshua/Lawson should obtain named artifacts from Louis's
checkout; no public model hosting URL has been created. Historical screenshots
remain under `~/minecraft-parkour/outputs/smoke/`; current ones are `outputs/smoke/`.
No recording is claimed to exist.

## Joshua and Lawson's paper/presentation

Use [MODEL_EXPLANATION.md](MODEL_EXPLANATION.md) for the MDP, PPO and network
description, including verified local lecture connections. Use
[CHALLENGES_AND_LIMITATIONS.md](CHALLENGES_AND_LIMITATIONS.md) for evidence-backed
difficulties and report-ready summaries. Describe the experiment as state-based,
fixed-course RL with an existing PPO library. Separate implementation, tests,
live acceptance, baseline performance, pilot learning and final experiments.
Do not describe scripted completions as learned completions. Explain the
proposal's narrowed action/course scope and current team roles.
