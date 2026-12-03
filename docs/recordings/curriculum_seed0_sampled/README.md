# Ten sampled PPO attempts

[Download the recording](sampled_10_attempts.mp4) (MP4, approximately 65 seconds; use GitHub's download button if the browser cannot play it). The video shows ten consecutive live Minecraft attempts on the original two-gap course, using the seed-0 curriculum PPO model and sampled actions, evaluation seed 48. Attempts 4 and 10 succeeded; the other eight fell. No attempts timed out or had backend failures. These are ten development attempts, not the final 100-attempt evaluation.

The frames are the agent's 64×64 MineRL point of view enlarged to 640×480, with captions added below. One action corresponds to one video frame at 20 frames per second. Reset/loading waits are omitted and short start/outcome pauses are added, so video duration is not experiment wall time. The policy uses state features, not the displayed images. `attempts.csv` retains outcomes and timings; `metadata.json` records the model hash, evaluation seed, source fingerprint, and live acceptance. The recorded model archive remains local at `outputs/curriculum_curriculum_s0/model.zip` and is not included in Git.

Recording: `scripts/record_sampled_attempts.py`. The video is an experiment artifact, not evidence of generalization to other courses.
