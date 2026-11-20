# Setup status — November 11, 2026

## Installation progress reported from Ubuntu

- Ubuntu 22.04 was installed and its Linux user was created.
- System package setup and Miniforge bootstrap progressed to Python 3.8 builds.
- Fixed a Miniforge checksum 404 by pinning versioned installer/checksum assets.
- Gym and getch wheels built. MineRL failed at Gradle dependency resolution for
  `com.github.SpongePowered:MixinGradle:dcfaf61`.
- Added `scripts/recover_minerl_build.sh` to build the same upstream plugin
  revision locally and retry MineRL v0.4.4 with local Maven enabled. Bash syntax
  validation passed; the recovery build has not been executed in Ubuntu.
- Minecraft launch, course completion, live acceptance and training remain
  unverified. The original machine inventory below predates this progress.

## Completed in this workspace

- Prepared Windows prerequisite and Ubuntu installation scripts.
- Implemented a three-platform MineRL mission and a six-action Gym adapter.
- Implemented ordered, one-time landing rewards and explicit success/fall/timeout
  outcomes, reset validation, and state observations.
- Added live acceptance checks, random/scripted baselines, PPO entry point,
  evaluation CSVs, source/configuration metadata and summaries.
- Documented install, team handoff, and a three-training-seed evaluation protocol.

## Executed verification

`python -m unittest discover -s tests -v`: 20 tests discovered; **16 passed,
4 skipped** because legacy Gym is absent. Passing tests cover episode rules,
reward revisiting, ordered checkpoints, reset state, action release, geometry,
termination reasons and successful-attempt timing. They do not emulate Minecraft
physics. The skipped tests exercise the adapter with a fake backend.

`python -m compileall -q parkour tests`: passed.

`python -m parkour --help`: passed.

Git Bash `bash -n scripts/setup_ubuntu.sh` and PowerShell AST parsing of
`scripts/setup_windows.ps1`: passed syntax checks only; installation not executed.

`python -m parkour doctor`: correctly returned exit code 1 and `ready: false`.
The detailed report is `docs/runtime_check.json`.

## External blockers

The machine has Python 3.13.15, Java/Javac 21.0.12.1, and NumPy 2.5.3.
MineRL, Gym, Conda and an installed WSL distribution are absent. The current
session cannot perform administrator installation or reboot Windows, and shell
network requests fail with Windows socket permission error 10013. No elevated
approval request was made and no system installation was attempted.

**Minecraft launch, graphics, generated mission, scripted completion, package
installation, shell installer execution and PPO training remain unverified.**
The setup scripts still depend on availability of legacy external package and
Gradle repositories. Do not report this project as an installed working MineRL
environment until the live acceptance command passes.

## Next action

The machine owner must run `wsl --install -d Ubuntu-22.04` in Administrator
PowerShell, restart if requested and create the Ubuntu user. Then run the Ubuntu
setup commands in README.md. There is no need to manually configure rewards,
course geometry or training scripts before that installation.

