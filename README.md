# Minecraft parkour RL setup

This project provides a MineRL 0.4.4 fixed course, state-based Gym adapter,
acceptance checks, baselines, episode CSVs and a PPO training entry point.
The course and scripted controller have **not yet been verified in Minecraft**.
Training is gated on the live smoke test; passing unit tests does not establish
that Minecraft works or that the course is solvable.

## Current machine status

Checked November 11, 2026: Windows, Python 3.13.15, Java 21, no installed WSL
distribution, no Conda, no Gym, no MineRL. Network downloads from the shell are
restricted in this agent session. Administrator installation and a possible
restart must be performed by the machine owner. No Minecraft launch or RL
training has been performed. See `docs/SETUP_STATUS.md` for validation results.

## Start here (Windows)

1. Open **PowerShell as Administrator** and run:

   ```powershell
   wsl --install -d Ubuntu-22.04
   ```

   Restart if requested, open Ubuntu, and create your Linux username/password.
   `scripts/setup_windows.ps1` performs this same prerequisite with an admin check.

2. Copy this project into the Linux filesystem and run setup **inside Ubuntu**:

   ```bash
   mkdir -p ~/minecraft-parkour
   cp -r /mnt/c/Personal/Fall2026/AI/final/. ~/minecraft-parkour/
   cd ~/minecraft-parkour
   bash scripts/setup_ubuntu.sh
   ```

   The script installs Ubuntu packages using `sudo`, downloads and verifies the
   Miniforge installer if Conda is missing, creates an isolated Python
   3.8 Conda environment, selects Java 8 for that environment, and installs pinned
   MineRL/Gym dependencies. The first build can be slow. Its log is saved at
   `outputs/install.log`. The installer is a prepared recipe, not a verified build.

3. Reopen Ubuntu, activate the environment and validate it:

   ```bash
   conda activate minecraft-parkour
   cd ~/minecraft-parkour
   python -m parkour doctor
   python -m unittest discover -s tests -v
   xvfb-run -a python -m parkour smoke
   ```

   A successful smoke run writes `outputs/acceptance.json` with `passed: true`.
   It checks 20 resets, spawn/camera consistency, walking, jumping, deliberate
   falling followed by reset, three scripted completions, and timeout.
   Images are saved in `outputs/smoke/`. Any failure exits with a traceback and
   leaves `passed: false`. Do not start expensive training until this passes.

## Course and agent interface

Platforms occupy x=-1..1 and y=10, with z block ranges 0..4, 6..10, 12..16.
There is one empty block between platforms. The player starts at (0.5,11,1.5),
yaw=0 facing +z. The finish platform is gold. A flat world is regenerated with
fixed geometry, time, weather, and no mob spawning. The wrapper exposes no
mining, placing, camera, sprint or flight controls. No external Minecraft server,
launcher configuration, or demonstration-dataset download is part of this setup.

The policy receives 10 float32 features: normalized position, three per-step
position changes, horizontal offsets toward the next landing platform, checkpoint
fraction and elapsed-step fraction. **This is a simulator-state experiment, not
learning parkour from pixels.** POV frames remain available for inspection.
The scripted baseline uses the same available state and known fixed geometry.

Six discrete actions: 0 release, 1 forward, 2 forward+jump, 3 backward,
4 left strafe, 5 right strafe. Each command lasts one simulator step; no frame
skip is used. Every action begins from a fresh noop, preventing held-key leakage.

Rewards: -0.01 each step, +1 for each new platform in order, +10 extra for
finishing, -5 for falling. A checkpoint requires the center over the platform,
feet at platform height and vertical displacement <=0.02 between observations.
Checkpoint rewards cannot be re-earned until reset. Falling below y=9 ends the
attempt. The episode limit is 600 steps (30 seconds of nominal 20-Hz simulation).
Unexpected backend termination is logged separately, never counted as success.
The wrapper's `info['success']` is authoritative, not accumulated reward.
The wrapper counts the 600 actions; the mission has no competing server timer,
which could expire early because it also counts ticks outside the action loop.

The landing detector and jump threshold need live validation. The scripted
controller is a candidate baseline, not a claimed solution. If it fails, inspect
the smoke frames and adjust `scripted_action` in `parkour/core.py`, then rerun
smoke. Do not weaken success or landing checks to force an acceptance pass.

## Baselines and training (after live acceptance)

To watch a baseline with WSLg, use `LIBGL_ALWAYS_SOFTWARE=1 python -m parkour.demo`
inside the active Ubuntu environment, without `xvfb-run`. This opens a persistent
800-pixel window, enlarges the existing 64×64 agent view, and pauses on each result
for three seconds. Minecraft runs in a worker thread so the viewer stays responsive
during resets. The viewer stays open after all five attempts; close it to exit.
Use `--policy random` or `--episodes 10` to change the demonstration. This requires
Tkinter (`python -m tkinter` can check it); it does not write evaluation CSVs.
It changes no mission settings and does not invalidate live acceptance.

Run the baselines before training. Output files must be new to avoid overwriting
experiments. Run from the project root with the Conda environment active:

```bash
xvfb-run -a python -m parkour evaluate --policy random --episodes 100 --seed 0 --output outputs/random_s0.csv
xvfb-run -a python -m parkour evaluate --policy scripted --episodes 100 --seed 0 --output outputs/scripted_s0.csv
python -m pip install -r requirements-training.txt
python -m pip check
python -m pip freeze > outputs/training-lock.txt
xvfb-run -a python -m parkour train --seed 0 --steps 100000 --output outputs/ppo_s0
xvfb-run -a python -m parkour evaluate --policy ppo --model outputs/ppo_s0/model.zip --episodes 100 --seed 0 --output outputs/ppo_s0_eval.csv
```

The initial 100,000-step budget is a pilot, not an estimate of what is sufficient
to learn. Measure simulator throughput before choosing a larger budget. PPO uses
an MLP and CPU initially. Add GPU support only if profiling warrants it.
Repeat training with seeds 1 and 2 in separate output directories. Evaluate the
saved policies without learning, using identical course, actions, observations
and episode limit. The fixed initial state can make a deterministic policy's
evaluation attempts identical; disclose that limitation. Separate training seeds
measure variation in learning, not generalization to new course layouts.

Each evaluation writes a CSV plus JSON metadata containing course configuration,
seed, package versions and source fingerprint. `python -m parkour summarize
outputs/ppo_s0_eval.csv` reports completion rate, falls per attempt and mean
simulation time for successful attempts only. With zero successes, completion
time is null. Wall runtime is a separate CSV field; reset/loading time is excluded.
Falls per attempt is binary because the first fall ends an attempt.
Report each training seed's results, then their mean and spread; do not treat
all attempts across seeds as independent training runs.

Training requires a successful smoke report for the current source fingerprint.
Source edits invalidate acceptance. There are no claims of successful training
or measured agent performance until these commands have actually run.

## Team handoff

- Louis/setup: get doctor and live acceptance passing; preserve install logs and
  dependency locks; run and retain baseline CSVs.
- Joshua/implementation: review the adapter and PPO pilot, then train seed 0,
  save the model and repeat with seeds 1 and 2.
- Lawson/research: review observations, action duration, reward scale, PPO settings
  and budget; freeze the experiment design before collecting final results.
- Louis/evaluation: evaluate frozen models, summarize results per seed, retain
  failed attempts and distinguish falls, timeouts and backend failures.

## Troubleshooting

- Java/Gradle failure: run `java -version`, `javac -version`, and `echo "$JAVA_HOME"`
  inside the active Conda environment. All must select Java 8.
- Gym packaging error: check Python 3.8 and the packaging pins in the setup script;
  do not upgrade Gym to bypass the error (MineRL requires Gym <0.20).
- Display/GLX error: use `xvfb-run -a`; verify the system Mesa/Xvfb packages installed.
  Xvfb provides a virtual display; it does not fix every graphics-driver problem.
- Dependency download/Gradle repository error: preserve the first failing URL and
  full install log. Legacy external build repositories may require investigation.
  For missing `com.github.SpongePowered:MixinGradle:dcfaf61`, run
  `bash scripts/recover_minerl_build.sh` inside Ubuntu after the initial setup.
  It builds that upstream source revision locally, patches a separate MineRL
  v0.4.4 checkout to consult local Maven, and retries installation. Its log is
  `outputs/minerl-recovery.log`. This recovery recipe requires live verification;
  other legacy dependencies may still fail. It does not start training.
- Reset-position or observation error: retain the traceback and raw observation
  keys; do not replace missing position observations with zeroes.
- Smoke reaches scripted successes but idle ends as `backend_terminated` before
  step 600: use the updated `parkour/spec.py`, which removes the competing
  `ServerQuitFromTimeUp` timer. Rerun smoke; idle must reach exactly 600 actions
  and report `timed_out: true`. An early backend exit remains a failure.

## Upstream references

- WSL: https://learn.microsoft.com/en-us/windows/wsl/install
- MineRL versions: https://github.com/minerllabs/minerl/blob/dev/README.md
- MineRL 0.4.4 setup: https://minerl.readthedocs.io/en/v0.4.4/tutorials/index.html
- Custom missions: https://minerl.readthedocs.io/en/v0.4.4/tutorials/custom_environments.html
- Dependency bounds: https://github.com/minerllabs/minerl/blob/v0.4.4/requirements.txt
- Location observations: https://github.com/minerllabs/minerl/blob/v0.4.4/minerl/herobraine/hero/handlers/agent/observations/location_stats.py
- SB3 legacy dependencies: https://github.com/DLR-RM/stable-baselines3/blob/v1.2.0/setup.py

