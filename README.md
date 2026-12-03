# Minecraft Parkour — CS 4710

Train a state-based PPO agent on one fixed three-platform Minecraft course.
Louis handles coding/setup; Joshua and Lawson lead the paper and presentation.
See [status](docs/SETUP_STATUS.md), [model explanation](docs/MODEL_EXPLANATION.md),
[experiments](docs/EXPERIMENTS.md), and [challenges](docs/CHALLENGES_AND_LIMITATIONS.md).

The latest development comparison trains on one gap before the original course.
On the original course with sampled actions, training seed 0 scored 11/30 for
the curriculum and 6/30 for the control; seed 1 scored 6/20 and 8/20,
respectively. These are small development evaluations, and the ordering reversed
between seeds. They do not establish which approach is better or demonstrate
generalization. See [seed 0 results](docs/evidence/curriculum_pilot/NOTES.md)
and [seed 1 results](docs/evidence/curriculum_seed1/NOTES.md). The planned seed 2
and final 100-attempt evaluations remain outstanding.

Watch [ten recorded sampled attempts](docs/recordings/curriculum_seed0_sampled/README.md)
on the original course, with successes and failures retained.

## Runtime and live verification

Use Ubuntu 22.04 WSL, Conda environment `minecraft-parkour`: Python 3.8.20,
Java 8u512, MineRL 0.4.4, Minecraft 1.11.2, Gym 0.19.0, NumPy 1.23.5,
CPU PyTorch 1.13.1 and Stable-Baselines3 1.2.0. Windows Python is not this runtime.
Fresh November 30 live acceptance passed for the tightened landing rule.

From this checkout in PowerShell:

```powershell
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh python -m parkour doctor
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh python -m unittest discover -s tests -v
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh xvfb-run -a python -m parkour smoke
```

The wrapper selects Conda and software rendering. Keep using this checkout
through WSL rather than maintaining another source copy. Fresh-machine recipes
are `scripts/setup_windows.ps1`, `scripts/setup_ubuntu.sh`, and
`scripts/recover_minerl_build.sh`. WSL installation requires Administrator
PowerShell and may require a restart. Legacy repositories and graphics remain
dependencies; recipes do not prove a fresh installation. No external Minecraft
server, launcher setup or demonstration dataset is required.

## Course and interface

Platforms occupy x block coordinates -1..1, y=10, z ranges 0..4, 6..10, 12..16.
The gold platform is the finish. Spawn is (0.5,11,1.5), yaw=0 toward +z.
The policy receives 10 state features: position, per-action displacement,
next-platform offsets, checkpoint progress and elapsed time. Images are for
inspection only. Actions are release, forward, forward+jump, backward, left
and right. Each advances one simulator step. No camera or sprint is exposed.

Reward is -0.01/action, +1 per new ordered platform, +10 extra for completion,
and -5 for falling below y=9. Landing requires the center inside the platform
and two consecutive feet-height samples within 0.001 blocks of y=11. Passing
near or above the finish cannot win. Success, fall, a 600-action deadline or
backend termination ends an attempt. `info['success']` is authoritative. This
is a finite task; legacy SB3 assigns zero continuation value after the deadline.

Smoke checks 20 resets, spawn/camera consistency, movement, jumping, fall/reset,
three scripted completions and exact timeout. Training and evaluation require
`outputs/acceptance.json` to pass and match the current source fingerprint.
Source changes require fresh smoke. Never copy historical acceptance into place
to bypass validation.

## Experiments

Inside Ubuntu, activate Conda, use this checkout and export
`LIBGL_ALWAYS_SOFTWARE=1`. Choose fresh output paths:

```bash
xvfb-run -a python -m parkour evaluate --policy random --episodes 100 --seed 0 --output outputs/random_final_s0.csv
xvfb-run -a python -m parkour evaluate --policy scripted --episodes 100 --seed 0 --output outputs/scripted_final_s0.csv
python -m parkour summarize outputs/random_final_s0.csv
xvfb-run -a python -m parkour train --seed 0 --steps 4096 --config configs/ppo.json --output outputs/ppo_new_pilot_s0
xvfb-run -a python -m parkour evaluate --policy ppo --model outputs/ppo_new_pilot_s0/model.zip --episodes 10 --seed 0 --output outputs/ppo_new_pilot_s0_eval.csv
```

The 4,096-step example is a development pilot. Freeze final settings only after
inspecting learning and behavior; follow [the protocol](docs/EXPERIMENTS.md).
`configs/ppo.json` specifies settings and architecture. Steps must be a multiple
of rollout length. Runs save configuration, metadata, architecture, episode
records, update metrics, checkpoints and completion status. A failed run is not
a completed experiment. Intermediate checkpoints precede the next PPO update;
the final model is saved after all updates.

Evaluation preserves backend failures. A caught reset/step exception writes a
failed row and aborts. Summaries expose requested versus recorded attempts.
Reset and action wall times are separate; simulation seconds are nominal
steps/20. Report completion, falls, timeouts, backend failures and successful
completion time directly. Return alone does not prove success. One fall ends
an attempt. Fixed-course, fixed-spawn results do not show generalization.

For a visible diagnostic viewer, run `python -m parkour.demo` inside WSLg
without xvfb-run. It needs Tkinter and does not write evaluation records.

Compact evidence is in `docs/evidence/`, with historical and current runs kept
separate. Outputs, runtimes, environments, caches and models are excluded from
Git. Model paths/checksums and retrieval instructions are in the experiment
document; no external download is implied without a recorded URL.
The proposal's camera rotation, slime, lava and larger courses remain future
work. This implementation uses a state MLP, no CNN and no imitation learning.
