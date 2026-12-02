# Status — November 30, 2026

## Update — seed-1 curriculum comparison

The one-gap curriculum passed its separate live acceptance. For training seed 0,
sampled original-course evaluation produced 11/30 curriculum completions and
6/30 control completions. For training seed 1, it produced 6/20 and 8/20,
respectively. The ordering reversed; small development samples and differing
evaluation seeds do not establish an advantage. Seed 2 and the planned final
100-attempt evaluations have not run. See the full [seed 0](evidence/curriculum_pilot/NOTES.md)
and [seed 1](evidence/curriculum_seed1/NOTES.md) records. Models are stored locally
and excluded from Git.

The November 11 status was stale. Ubuntu and the recovered MineRL runtime are
installed. Historical acceptance/baselines from November 12 are preserved under
`evidence/historical`, without changing fingerprints or denominators.

| Component | Inspected version |
| --- | --- |
| OS | Ubuntu 22.04 under WSL |
| Python / Java | 3.8.20 / OpenJDK 1.8.0_512 |
| MineRL / Minecraft | 0.4.4 / 1.11.2 (Forge 13.20.1.2588) |
| Gym / NumPy | 0.19.0 / 1.23.5 |
| PyTorch / SB3 | 1.13.1+cpu / 1.2.0 |
| Graphics | Xvfb and Mesa software rendering |

Doctor ran on Windows (not ready) and Ubuntu (ready). The Linux report is
`evidence/current/doctor.json`. Pinned CPU training packages installed and
`pip check` passed. Version checks alone do not establish a working simulator.

Logic tests cover ordered one-time rewards, surface landing, termination,
feature resets and key release. Fake-backend adapter tests cover spawn/camera
rejection and wrapper behavior, without simulating physics. The mission XML
test checks timer ownership. The current transcript is `evidence/current/tests.txt`.

Fresh live acceptance passed: 20 consistent resets, movement, jumping,
fall/reset, three scripted completions and timeout at exactly 600 actions.
`evidence/current/acceptance.json` records the source fingerprint. Training
requires every mandatory check and matching core/spec/env/CLI/training source.
Edits to those files require fresh smoke. Docs/tests/scripts do not change that
fingerprint. [EXPERIMENTS.md](EXPERIMENTS.md) records actual baseline/PPO outcomes;
scripted success alone does not establish learned performance.

The local October 22 proposal was inspected. Camera rotation, varying movement
acceleration, slime/lava and possible larger courses are not implemented. The
task uses fixed yaw, six discrete actions and state features rather than pixels.
PPO uses an existing library. Current roles supersede the proposal: Louis
coding/setup; Joshua and Lawson paper/presentation.

The former README incorrectly described WSL/MineRL as absent and live checks
as unverified. It suggested a 100,000-step pilot without throughput evidence.
We now measure resets and reject silent rollout rounding. Historical scripted
metadata requests five attempts but only three rows exist; two outcomes remain
unknown. See [challenges](CHALLENGES_AND_LIMITATIONS.md) for evidence and risks.
