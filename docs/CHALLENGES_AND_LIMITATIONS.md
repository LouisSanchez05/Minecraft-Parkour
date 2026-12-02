# Challenges and limitations

Updated November 30, 2026. Entries below distinguish reproduced failures,
historical evidence, code inspection and potential risks. Live evidence is in
[evidence/current](evidence/current/); original runs are preserved in
[evidence/historical](evidence/historical/). No mock test proves Minecraft works.

## Legacy installation and runtime selection

**Encountered:** November 11 setup notes record a Miniforge checksum 404 and
Gradle resolution failure for `com.github.SpongePowered:MixinGradle:dcfaf61`.
The versioned Miniforge assets and `scripts/recover_minerl_build.sh` were the
attempted fixes. The original complete installation transcript is not in Git;
do not claim to have reproduced the original network failure this session.
The installed build.gradle now contains the local-Maven recovery hook, and
November 30 doctor passes under Ubuntu: Python 3.8.20, Java/Javac 1.8.0_512,
MineRL 0.4.4, Gym 0.19.0, NumPy 1.23.5. Minecraft's installed Forge build
targets 1.11.2-13.20.1.2588. The current successful runtime confirms recovery,
without proving every installation step is portable to a fresh machine.

Windows `python -m parkour doctor` still reports `ready: false`: Python 3.13.15,
Java 21.0.12.1, no MineRL or Gym, and no xvfb-run. This is the wrong runtime,
not evidence that the Ubuntu installation is missing. Use `scripts/run_wsl.sh`.
The pinned CPU training packages were installed November 30; pip check reports
no broken requirements. Legacy dependencies remain a portability risk.

**Report-ready:** Getting a compatible legacy Minecraft runtime required an
isolated Linux environment and dependency recovery before experiments could run.

## Headless graphics failure

**Encountered historically:** `evidence/historical/smoke-debug.log` records
`java.lang.ArrayIndexOutOfBoundsException: 0` at
`org.lwjgl.opengl.LinuxDisplay.getAvailableDisplayModes`, followed by
`ERROR! MineRL could not detect an X Server, Monitor, or Virtual Monitor!`.
The failed report has fingerprint `ae9705b6…`; the later smoke-launch log and
acceptance report have `799b893f…` and passed. A display-mode initialization
failure is confirmed; a particular GPU driver as its cause is not established.
The working invocation uses `LIBGL_ALWAYS_SOFTWARE=1` and `xvfb-run -a`.
Current live revalidation is recorded separately rather than replacing those
logs. Software rendering trades graphics acceleration for launch reliability.

**Report-ready:** Minecraft needed a usable virtual display and software
rendering; package installation alone did not establish a working simulator.

## Competing episode timers

**Historical source evidence:** README troubleshooting and `parkour/spec.py`
explain removal of `ServerQuitFromTimeUp`: mission startup ticks can exhaust
that timer before 600 agent actions. The exact original early-exit run is not
preserved, so its numerical step count is not an experimental result. The
mission XML test rejects that timer, and acceptance checks idle timeout at
exactly 600 actions. Early backend termination is kept separate from timeout.

**Report-ready:** We assigned the action budget to the wrapper to avoid two
clocks disagreeing about when an attempt should end.

## Landing correctness and reward exploitation

**Found by code inspection November 30:** the former landing check allowed a
feet-height error up to 0.06 and vertical displacement up to 0.02. Two stationary
samples at y=11.04 could therefore earn a checkpoint without feet at the block
surface. This is a demonstrated logical counterexample, not evidence that PPO
exploited it in Minecraft. `test_hovering_near_finish_is_not_a_landing` now
checks this case. Both feet samples must be within 0.001 of y=11; ordered
checkpoint and horizontal margin rules are retained. Backend termination on
the apparent finishing step is classified as a backend failure.

Changing these rules invalidated historical acceptance; fresh live acceptance
is required. Height-based contact remains an approximation without a native
grounded flag. Checkpoint revisiting tests show rewards cannot be farmed in the
wrapper. No dense distance reward is used. Sparse successes and idle behavior
remain learning risks until measured in actual training.

**Report-ready:** We separated reaching the finish coordinates from landing on
the finish and revalidated the course after tightening the success rule.

## Incomplete evaluation records and missing timing

**Encountered in preserved evidence:** `scripted_live_demo_02.metadata.json`
requests five attempts but its CSV contains three successful rows. The reason
the last two rows are absent is unknown. Report 3/3 recorded successes with two
unrecorded requested attempts, never 5/5. Historical CSV wall time excludes
resets, so it cannot establish end-to-end training throughput.

Evaluation now measures resets separately, logs reset/step exceptions as
`backend_error`, flushes each row, then aborts on exceptions rather than reusing
a possibly broken backend. Summaries expose requested and unrecorded attempts.
Unexpected normal backend exits remain `backend_terminated`. Unstarted attempts
are disclosed and are not invented failures. Per-attempt files and run metadata
retain the denominator. A crash at the OS level can still interrupt file writes.

**Report-ready:** We retained incomplete runs and added reset timing and explicit
failure records so performance claims use documented denominators.

## Source and evidence drift

**Encountered November 30:** README/SETUP_STATUS still described an uninstalled
runtime despite live acceptance and baseline CSVs in Ubuntu. The Linux home copy
and Windows checkout coexist; they can drift. Historical source fingerprints
matched the inspected pre-change checkout. The training gate now requires all
mandatory acceptance checks and a current fingerprint, including training code.
Use the Windows checkout through WSL consistently. Historical logs are never
relabeled as current validation. A source hash detects changes but is not a
cryptographic attestation that the report was honestly produced.

**Report-ready:** Documentation and simulator evidence had diverged; we rebuilt
the status from logs and tied training permission to the current source.

During the November 30 rerun, `scripts/validate_live.sh` stopped after successful
smoke with `error reading input file: No data available`, before any baseline
CSV existed. The script had been edited while Bash was reading it through the
Windows mount; that concurrent edit is a suspected cause, not a proven WSL
defect. The acceptance JSON remained intact. The baseline stage was restarted
from `scripts/collect_baselines.sh`, leaving running scripts unchanged.

## PPO, finite horizon and reproducibility

**Confirmed by installed library inspection:** SB3 1.2.0 treats done timeouts as
terminal; it does not implement later timeout reward bootstrapping. We model
the 600-action deadline as part of the finite task, include elapsed time in the
state, and assign zero continuation value after that deadline. This choice must
be stated in the paper. It differs from truncating a continuing task and
bootstrapping its hypothetical future value.

PPO settings were previously partly library defaults, and a requested 100,000
steps could round up to a full 1,024-step rollout. Configuration is now explicit,
and nonmultiples are rejected. Seeds, package versions, source hashes, final
model hashes, update logs and checkpoint status are retained. Exact bitwise
Minecraft reproducibility is not guaranteed. Interrupted models are recovery
artifacts, not selected final results.

**Report-ready:** We fixed the experiment budget and saved enough configuration
to distinguish learning variation from changes in code or dependencies.

## Reset overhead limits training throughput

**Measured November 30:** current ten-attempt baselines averaged 17.01 seconds
per reset for random and 16.85 seconds for scripted, including the first launch.
The final reset of each run took about 13.84 seconds. Action-only rates were
132.12 and 109.58 steps/second, respectively, but end-to-end rates including
resets were only 6.42 and 3.28 steps/second. Evidence is in
`evidence/current/current_random_s0.csv` and `current_scripted_s0.csv` and their
summaries. Short successful episodes can reduce steps/second because they
trigger resets more frequently; this is not slower action simulation.

World/mission regeneration is a plausible contributor, but a detailed breakdown
of Minecraft reset internals was not profiled. No reset shortcut was introduced:
consistent geometry/spawn is necessary for correctness. The pilot uses a fixed
4,096-action budget with a 15-minute wall cap. Longer runs need budgets based on
reset-inclusive throughput, not just simulator step speed.

**Report-ready:** Minecraft simulated actions quickly, but resetting the mission
dominated wall time and constrained the number of training attempts we could run.

## Short pilot did not learn a deterministic solution

**Encountered November 30:** the seed-0 pilot completed 4,096 actions in 642.95
seconds. `evidence/current/ppo_pilot_s0/status.json` confirms completion and the
action budget. Its training monitor records six successes among 40 completed
sampled attempts; the final deterministic model completed 0/10 evaluation
attempts. All ten timed out at 600 actions, with checkpoint zero and return -6;
there were no evaluation falls or backend failures. Evidence is
`evidence/current/ppo_pilot_s0_eval.csv`, the training monitor, PPO metrics and
the diagnostic trajectory. The diagnostic used action 0 for all 600 actions and
stayed at spawn; it is separate from the ten evaluation attempts. Training
sampling and deterministic evaluation are
different policies, so sampled successes do not prove that the selected model
can reliably complete the course.

The reported entropy magnitude remained near 1.77 (maximum ln(6) is about 1.79),
and critic explained variance remained low in logged updates. Insufficient
interaction is a plausible cause after only four PPO updates; these data do not
establish that PPO is unsuitable or identify a single confirmed learning failure
mechanism. Reward or success criteria were not weakened in response. A separate
32,768-action development pilot is recommended before freezing final settings;
it was not launched because it needs a longer established wall budget. There
are no final results for training seeds 1 or 2.

**Report-ready:** Occasional successes while sampling actions during training
did not translate to a deterministic solution after the short pilot. We report
the failed evaluation directly and avoid treating return increases as success.

## Scope limits and potential risks

The one-gap curriculum pilot is documented in [curriculum evidence](evidence/curriculum_pilot/NOTES.md). Live acceptance passed, but a single training-seed comparison with 30 sampled attempts per model is insufficient to establish that curriculum training improves general performance. Both greedy evaluations failed 0/5. The one-gap and two-gap stages have different terminal rewards, and the original-course exposure differs between curriculum and control.

The proposal mentions camera rotation, different movement accelerations, slime,
lava and possible larger courses. The implemented task uses fixed yaw, six
discrete controls, two one-block gaps and ordinary blocks. Those richer examples
are motivation or future work, not implemented experiments. Current division of
work is Louis coding/setup and Joshua/Lawson paper/presentation, superseding the
proposal's original task allocation.

Motion and height are observed but contact state and jump-key history are not.
Observations need not be a sufficient Markov state. Fixed spawn plus deterministic
evaluation can repeat an identical trajectory 100 times. Multiple training seeds
do not demonstrate new-course generalization. Reward growth can come from partial
progress, so completion and failure categories must be inspected separately.
Unstable learning, poor jump timing and sparse-reward exploration are potential
risks unless supported by a named run; the results document records what occurred.
