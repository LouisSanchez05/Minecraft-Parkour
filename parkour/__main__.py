"""python -m parkour: diagnostics, live acceptance, baselines and PPO."""

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import statistics
import time

from parkour.core import Course, scripted_action


FIELDS = ["seed", "policy", "episode", "success", "fell", "timed_out",
          "termination_reason", "simulator_steps", "simulation_seconds",
          "wall_seconds", "furthest_checkpoint", "episode_return",
          "reset_wall_seconds", "error"]


def fingerprint():
    digest = hashlib.sha256()
    for name in ("core.py", "spec.py", "env.py", "__main__.py", "training.py"):
        digest.update(Path(__file__).with_name(name).read_bytes())
    return digest.hexdigest()


def metadata(path, args):
    import platform
    from importlib.metadata import version, PackageNotFoundError
    packages = {}
    for name in ("minerl", "gym", "numpy", "torch", "stable-baselines3"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    model_path = getattr(args, 'model', None)
    model_sha = hashlib.sha256(Path(model_path).read_bytes()).hexdigest() if model_path else None
    path.write_text(json.dumps({
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "command": vars(args), "course": asdict(Course()),
        "code_sha256": fingerprint(), "python": platform.python_version(),
        "packages": packages, "model_sha256": model_sha,
        "acceptance": json.loads(Path('outputs/acceptance.json').read_text())
            if Path('outputs/acceptance.json').exists() else None,
    }, indent=2), encoding="utf-8")


def require_acceptance():
    path = Path("outputs/acceptance.json")
    if not path.exists():
        raise RuntimeError("Run python -m parkour smoke successfully before training")
    report = json.loads(path.read_text(encoding="utf-8"))
    if not report.get("passed") or report.get("code_sha256") != fingerprint():
        raise RuntimeError("Live acceptance failed or code changed; rerun smoke")
    checks = report.get('checks', {})
    if (checks.get('resets', 0) < 20 or checks.get('scripted_successes') != 3
            or not all(checks.get(key) is True for key in
                       ('same_spawn', 'forward', 'jump', 'fall_and_reset', 'timeout'))):
        raise RuntimeError('Live acceptance lacks required checks; rerun smoke')


def smoke(args):
    if args.resets < 20:
        raise ValueError('Live acceptance requires at least 20 resets')
    from PIL import Image
    from parkour.env import ParkourEnv

    directory = Path("outputs/smoke")
    directory.mkdir(parents=True, exist_ok=True)
    report_path = Path("outputs/acceptance.json")
    report = {"passed": False, "code_sha256": fingerprint(), "checks": {},
              "created_utc": datetime.now(timezone.utc).isoformat()}
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    env = None
    try:
        env = ParkourEnv()
        env.seed(args.seed)
        env.reset()
        starts = []
        for attempt in range(args.resets):
            env.reset()
            starts.append(env.episode.position)
            Image.fromarray(env.last_raw["pov"]).save(
                str(directory / "reset_{:02d}.png".format(attempt)))
            env.step(attempt % 6)
        report["checks"]["resets"] = len(starts)
        report["checks"]["same_spawn"] = all(
            max(abs(a - b) for a, b in zip(start, starts[0])) <= 0.02
            for start in starts)
        if not report["checks"]["same_spawn"]:
            raise RuntimeError("Spawn varied across resets")
        env.reset()
        initial_z = env.episode.position[2]
        for _ in range(8):
            _, _, done, _ = env.step(1)
            if done:
                raise RuntimeError("Walking ended unexpectedly")
        if env.episode.position[2] - initial_z < 0.1:
            raise RuntimeError("Forward movement not observed")
        report["checks"]["forward"] = True
        env.reset()
        highest_y = env.episode.position[1]
        for _ in range(10):
            _, _, done, _ = env.step(2)
            highest_y = max(highest_y, env.episode.position[1])
            if done:
                break
        if highest_y < env.course.feet_y + 0.3:
            raise RuntimeError("Jump height not observed")
        report["checks"]["jump"] = True
        env.reset()
        for _ in range(env.course.max_steps):
            _, _, done, info = env.step(1)
            if done:
                break
        if not info["fell"]:
            raise RuntimeError("Walking off first gap did not produce a fall")
        env.reset()
        report["checks"]["fall_and_reset"] = True
        for attempt in range(3):
            env.reset()
            for _ in range(env.course.max_steps):
                _, _, done, info = env.step(scripted_action(env.episode))
                if done:
                    break
            if not info["success"]:
                raise RuntimeError("Scripted baseline failed: {}. Inspect platform images "
                                   "and tune scripted_action before training.".format(info))
        report["checks"]["scripted_successes"] = 3
        # Verify a stalled episode terminates as a timeout.
        env.reset()
        for _ in range(env.course.max_steps):
            _, _, done, info = env.step(0)
            if done:
                break
        if not info["timed_out"] or info['simulator_steps'] != env.course.max_steps:
            raise RuntimeError("Idle episode did not time out: {}".format(info))
        report["checks"]["timeout"] = True
        report["passed"] = True
    except Exception as error:
        report["error"] = str(error)
        raise
    finally:
        try:
            if env is not None:
                if env.last_raw is not None and "pov" in env.last_raw:
                    Image.fromarray(env.last_raw["pov"]).save(str(directory / "last_frame.png"))
        finally:
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(json.dumps(report, indent=2))
            if env is not None:
                env.close()


def evaluate(args):
    require_acceptance()
    from parkour.env import ParkourEnv
    model = None
    if args.policy == "ppo":
        if not args.model:
            raise ValueError("--model is required for PPO evaluation")
        from stable_baselines3 import PPO
        model = PPO.load(args.model)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.with_suffix('.metadata.json').exists():
        raise FileExistsError("Choose a fresh --output; refusing to overwrite " + str(destination))
    env = None
    rng = random.Random(args.seed)
    try:
        metadata(destination.with_suffix(".metadata.json"), args)
        with destination.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            for attempt in range(args.episodes):
                reset_started = time.monotonic()
                started = None
                reset_seconds = None
                try:
                    if env is None:
                        env = ParkourEnv()
                        env.seed(args.seed)
                    observation = env.reset()
                    reset_seconds = time.monotonic() - reset_started
                    started = time.monotonic()
                    while True:
                        if args.policy == "random":
                            action = rng.randrange(6)
                        elif args.policy == "scripted":
                            action = scripted_action(env.episode)
                        else:
                            action, _ = model.predict(observation, deterministic=True)
                            action = int(action)
                        observation, _, done, info = env.step(action)
                        if done:
                            break
                except Exception as error:
                    steps = env.episode.steps if env is not None and started is not None else 0
                    writer.writerow(dict(seed=args.seed, policy=args.policy, episode=attempt,
                        success=False, fell=False, timed_out=False,
                        termination_reason='backend_error', simulator_steps=steps,
                        simulation_seconds=steps / 20,
                        wall_seconds=time.monotonic() - started if started is not None else 0,
                        reset_wall_seconds=reset_seconds if reset_seconds is not None
                            else time.monotonic() - reset_started, error=repr(error)))
                    handle.flush()
                    raise  # Keep the failed attempt; do not reuse a broken backend.
                row = {key: info[key] for key in FIELDS if key in info}
                row.update(seed=args.seed, policy=args.policy, episode=attempt,
                           simulation_seconds=info["simulator_steps"] / 20,
                           wall_seconds=time.monotonic() - started,
                           reset_wall_seconds=reset_seconds, error='')
                writer.writerow(row)
                handle.flush()
                print("Attempt {}: {}".format(attempt, info["termination_reason"]))
    finally:
        if env is not None:
            env.close()
    summarize(destination)


def summarize(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("CSV has no completed attempts")
    successes = [row for row in rows if row["success"] == "True"]
    result = {
        "attempts": len(rows), "successes": len(successes),
        "completion_rate": len(successes) / len(rows),
        "falls_per_attempt": sum(row["fell"] == "True" for row in rows) / len(rows),
        "timeouts": sum(row["timed_out"] == "True" for row in rows),
        "backend_terminations": sum(row["termination_reason"] == "backend_terminated"
                                    for row in rows),
        "backend_errors": sum(row['termination_reason'] == 'backend_error' for row in rows),
        "mean_success_simulation_seconds": statistics.mean(
            float(row["simulation_seconds"]) for row in successes) if successes else None,
    }
    meta_path = Path(path).with_suffix('.metadata.json')
    if meta_path.exists():
        requested = json.loads(meta_path.read_text())['command']['episodes']
        result.update(requested_attempts=requested, unrecorded_attempts=requested - len(rows))
    if all(row.get('reset_wall_seconds') for row in rows):
        step_wall = sum(float(row['wall_seconds']) for row in rows)
        reset_wall = sum(float(row['reset_wall_seconds']) for row in rows)
        steps = sum(int(row['simulator_steps']) for row in rows)
        result.update(mean_reset_wall_seconds=reset_wall / len(rows),
                      action_steps_per_wall_second=steps / step_wall if step_wall else None,
                      steps_per_wall_second_including_resets=steps / (step_wall + reset_wall)
                          if step_wall + reset_wall else None)
    print(json.dumps(result, indent=2))
    return result


def train(args):
    from parkour.training import run
    run(args)


def positive_int(value):
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    accept = commands.add_parser("smoke")
    accept.add_argument("--seed", type=int, default=0)
    accept.add_argument("--resets", type=positive_int, default=20)
    evaluation = commands.add_parser("evaluate")
    evaluation.add_argument("--policy", choices=("random", "scripted", "ppo"), required=True)
    evaluation.add_argument("--model")
    evaluation.add_argument("--episodes", type=positive_int, default=100)
    evaluation.add_argument("--seed", type=int, default=0)
    evaluation.add_argument("--output", required=True)
    training = commands.add_parser("train")
    training.add_argument("--seed", type=int, default=0)
    training.add_argument("--steps", type=positive_int, default=4096)
    training.add_argument("--config", default='configs/ppo.json')
    training.add_argument('--resume', help='Continue from a saved PPO zip checkpoint')
    training.add_argument("--output", required=True)
    summary = commands.add_parser("summarize")
    summary.add_argument("csv")
    args = parser.parse_args()
    if args.command == "doctor":
        from parkour.doctor import main as doctor
        return doctor()
    if args.command == "summarize":
        summarize(args.csv)
    elif args.command == "smoke":
        smoke(args)
    elif args.command == "evaluate":
        evaluate(args)
    elif args.command == "train":
        train(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

