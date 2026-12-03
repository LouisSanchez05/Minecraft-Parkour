"""Record 10 live sampled PPO attempts for review at nominal 20 simulator FPS."""
import csv
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import torch
from stable_baselines3 import PPO
from parkour.__main__ import fingerprint, require_acceptance
from parkour.env import ParkourEnv

require_acceptance()
source = Path('outputs/curriculum_curriculum_s0/model.zip')
out = Path('outputs/recording_sampled_curriculum_s0_seed48')
out.mkdir(parents=True, exist_ok=False)
seed, requested = 48, 10
model = PPO.load(str(source), device='cpu')
random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.set_num_threads(1)
video = cv2.VideoWriter(str(out / 'sampled_10_attempts.mp4'),
                        cv2.VideoWriter_fourcc(*'mp4v'), 20.0, (640, 520))
if not video.isOpened():
    raise RuntimeError('OpenCV could not open the MP4 video writer')
metadata = dict(created_utc=datetime.now(timezone.utc).isoformat(), seed=seed,
    requested_attempts=requested, action_selection='sampled', training_seed=0,
    model=str(source), model_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    source_sha256=fingerprint(), acceptance=json.loads(Path('outputs/acceptance.json').read_text()),
    frame_source='MineRL 64x64 POV enlarged with nearest-neighbor interpolation',
    video_fps=20, note='Reset wall time omitted; one simulator step per frame; captions add pauses.')
(out / 'metadata.json').write_text(json.dumps(metadata, indent=2))
env = None

def frame(raw, caption, detail):
    image = cv2.cvtColor(raw['pov'], cv2.COLOR_RGB2BGR)
    image = cv2.resize(image, (640, 480), interpolation=cv2.INTER_NEAREST)
    canvas = np.zeros((520, 640, 3), dtype=np.uint8)
    canvas[:480] = image
    cv2.putText(canvas, caption, (8, 497), cv2.FONT_HERSHEY_SIMPLEX, .48, (255,255,255), 1, cv2.LINE_AA)
    cv2.putText(canvas, detail, (8, 515), cv2.FONT_HERSHEY_SIMPLEX, .42, (210,210,210), 1, cv2.LINE_AA)
    return canvas

try:
    with (out / 'attempts.csv').open('x', newline='', encoding='utf-8') as handle:
        fields=['attempt','success','fell','timed_out','termination_reason','simulator_steps',
                'simulation_seconds','furthest_checkpoint','episode_return','reset_wall_seconds','error']
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); handle.flush()
        try:
            env = ParkourEnv(); env.seed(seed)
            for attempt in range(1, requested+1):
                started = time.monotonic()
                try:
                    obs=env.reset(); reset_seconds=time.monotonic()-started
                    for _ in range(20):
                        video.write(frame(env.last_raw, 'Attempt %d / %d | sampled PPO' % (attempt,requested), 'Start'))
                    while True:
                        action,_=model.predict(obs,deterministic=False)
                        obs,_,done,info=env.step(int(action))
                        video.write(frame(env.last_raw, 'Attempt %d / %d | sampled PPO' % (attempt,requested),
                                          'Step %d | checkpoint %d' % (info['simulator_steps'],info['furthest_checkpoint'])))
                        if done: break
                    for _ in range(30):
                        video.write(frame(env.last_raw, 'Attempt %d / %d | %s' % (attempt,requested,info['termination_reason'].upper()),
                                          '%d steps | checkpoint %d' % (info['simulator_steps'],info['furthest_checkpoint'])))
                    row={k:info[k] for k in fields if k in info}
                    row.update(attempt=attempt,simulation_seconds=info['simulator_steps']/20,
                               reset_wall_seconds=reset_seconds,error='')
                    writer.writerow(row); handle.flush()
                    print('Attempt %d: %s' % (attempt,info['termination_reason']),flush=True)
                except Exception as error:
                    writer.writerow(dict(attempt=attempt,success=False,fell=False,timed_out=False,
                                         termination_reason='backend_error',error=repr(error)))
                    handle.flush(); raise
        finally:
            if env is not None: env.close()
finally:
    video.release()
