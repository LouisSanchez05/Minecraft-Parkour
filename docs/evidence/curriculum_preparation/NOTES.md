# Curriculum preparation — interrupted by user

The user requested wrap-up before the 20-attempt diagnostic and one-gap smoke finished. No curriculum or control training was started. `one_gap_acceptance.json` is **failed/incomplete** because the smoke process was interrupted; it does not establish a simulator defect or successful acceptance. The original acceptance remains separate and unchanged. The training script checks both the original report and a passing one-gap report tied to its own source fingerprint before either experimental run.

The sampled failure trace uses the 31,744-action low-entropy model, seed 44, on the original course. Ten of 20 requested attempts were completed before interruption: two successes, seven falls before reaching checkpoint 1, and one fall after reaching checkpoint 1. Ten requested attempts remain unrecorded; the raw trajectory may include an incomplete final attempt. These are diagnostic observations, not a completed 20-attempt evaluation or a reliable success estimate.

`scripts/curriculum.py` prepares a one-gap course that ends on the original middle-platform geometry with the same strict surface landing rule. The proposed equal-action pilot uses 4,096 one-gap actions plus 4,096 original-course actions versus 8,192 original-course actions from scratch, seed 0 and matching PPO settings. This compares the training schedules, not equal exposure to the original course. The curriculum has not been verified live; train and evaluate only after smoke passes and inspect the implementation/metadata first. Two unit tests validate the one-gap landing rule and acceptance-gate checks; they do not simulate Minecraft.

An initial one-gap smoke was deliberately interrupted after a JSON tuple/list comparison problem was noticed; that comparison was corrected and the second smoke was then interrupted at the user's request. No live success is claimed.

Next commands, from this checkout using WSL:

```powershell
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh python -m unittest discover -s tests
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh xvfb-run -a python -m scripts.curriculum smoke
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh xvfb-run -a python -m scripts.curriculum curriculum
wsl -d Ubuntu-22.04 -- bash scripts/run_wsl.sh xvfb-run -a python -m scripts.curriculum control
```

Do not start the training commands unless smoke passes. After both finish, evaluate their final models on the original course with both sampled and greedy modes using the same fresh seed and equal attempt counts. Do not compare one-gap success directly with original-course success. The separate original acceptance gate must remain in force.
