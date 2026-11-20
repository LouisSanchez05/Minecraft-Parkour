"""Watch baseline attempts in a persistent, enlarged POV window."""

import argparse
import queue
import random
import threading
import time
import traceback


def main():
    import tkinter as tk
    from PIL import Image, ImageTk

    from parkour.core import scripted_action

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=("scripted", "random"), default="scripted")
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if args.episodes < 1:
        parser.error("--episodes must be positive")

    root = tk.Tk()
    root.title("Minecraft parkour — {} baseline".format(args.policy))
    root.geometry("800x860")
    status = tk.StringVar(value="Starting Minecraft… Loading and resets can take a while.")
    tk.Label(root, textvariable=status, wraplength=760, font=("Arial", 14)).pack(pady=10)
    view = tk.Label(root, background="black")
    view.pack(fill="both", expand=True)
    tk.Label(root, text="Enlarged 64×64 agent view • results pause for 3 seconds • close to stop").pack(pady=8)
    frames = queue.Queue(maxsize=1)
    messages = queue.Queue()
    stop = threading.Event()

    def publish(env):
        frame = env.last_raw["pov"].copy()
        try:
            frames.get_nowait()
        except queue.Empty:
            pass
        frames.put_nowait(frame)

    def run():
        env = None
        rng = random.Random(args.seed)
        successes = 0
        try:
            from parkour.env import ParkourEnv

            env = ParkourEnv()
            env.seed(args.seed)
            for attempt in range(args.episodes):
                if stop.is_set():
                    break
                messages.put("Attempt {}/{} — loading course…".format(attempt + 1, args.episodes))
                env.reset()
                publish(env)
                while not stop.is_set():
                    started = time.monotonic()
                    action = scripted_action(env.episode) if args.policy == "scripted" else rng.randrange(6)
                    _, _, done, info = env.step(action)
                    publish(env)
                    messages.put("Attempt {}/{} • step {} • checkpoint {} • successes {}".format(
                        attempt + 1, args.episodes, info["simulator_steps"],
                        info["furthest_checkpoint"], successes))
                    if done:
                        successes += int(info["success"])
                        result = "Attempt {}/{}: {} • successes {}".format(
                            attempt + 1, args.episodes, info["termination_reason"], successes)
                        print(result, flush=True)
                        messages.put(result)
                        stop.wait(3)
                        break
                    stop.wait(max(0, 0.05 - (time.monotonic() - started)))
            if not stop.is_set():
                messages.put("Finished: {}/{} successes. Close this window to exit.".format(
                    successes, args.episodes))
        except Exception as error:
            traceback.print_exc()
            messages.put("Demo failed: {}. See terminal for details; close to exit.".format(error))
        finally:
            if env is not None:
                env.close()

    def refresh():
        try:
            while True:
                status.set(messages.get_nowait())
        except queue.Empty:
            pass
        try:
            frame = frames.get_nowait()
            size = max(64, min(view.winfo_width(), view.winfo_height()))
            picture = ImageTk.PhotoImage(Image.fromarray(frame).resize((size, size), Image.NEAREST))
            view.configure(image=picture)
            view.image = picture
        except queue.Empty:
            pass
        root.after(30, refresh)

    def close():
        stop.set()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    worker = threading.Thread(target=run, name="parkour-demo")
    worker.start()
    root.after(30, refresh)
    root.mainloop()
    stop.set()
    print("Closing Minecraft; an in-progress reset may take a while to finish.", flush=True)
    worker.join()


if __name__ == "__main__":
    main()
