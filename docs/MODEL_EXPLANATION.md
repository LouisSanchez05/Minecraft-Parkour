# How our Minecraft parkour model works

This project asks whether a reinforcement-learning agent can learn to finish one
small, fixed Minecraft parkour course. We use MineRL 0.4.4, Minecraft 1.11.2,
Gym 0.19.0 and Stable-Baselines3 1.2.0 PPO. The agent learns from simulator state,
not images. Implementation and live performance are different claims; see
[experiment results](EXPERIMENTS.md) for the evidence actually collected.

## The task as an MDP (Lecture 7)

An MDP describes states, actions, transitions, rewards and a discount factor.
Minecraft supplies the transition process: movement, inertia, gravity and collision
determine the next state after an action. We do not have an explicit transition
table and do not run value iteration over a known model.

The full simulator state includes more information than our policy sees. Our
10-element float32 observation is:

| Index | Value |
| --- | --- |
| 0–2 | x/4, (feet y − 11)/4, z/20 |
| 3–5 | change in x, y and z since the previous action |
| 6 | (0.5 − x)/4, toward the center line |
| 7 | (next platform's first-block center z − z)/20 |
| 8 | furthest ordered checkpoint / 2 |
| 9 | elapsed action steps / 600 |

Motion features distinguish traveling forward from standing still at the same
position. Height and vertical displacement give information about jumping and
falling. There is no direct on-ground flag, exact velocity, jump-key history,
camera input or recurrent memory. Reset initializes displacement to zero.
The representation is an approximation to a Markov state: it does not guarantee
that observations fully determine the next-state distribution. Fixed geometry
and fixed camera make this approximation more practical. Pixels are retained
only for inspection, not supplied to PPO.

The six actions are release all keys, forward, forward+jump, backward, left
strafe, and right strafe. A fresh noop clears keys before every action. Each
action advances one simulator step; simulation time is conventionally steps/20.
Wall time can differ substantially from simulation time.

The rewards are −0.01 per action, +1 for the first landing on each new platform
in order, +10 additionally for landing on the final platform, and −5 for a fall.
There are two rewarded transitions between platforms, so an N-step successful
attempt returns 12 − 0.01N. Revisiting a platform cannot earn another reward.
There is no distance reward, demonstration reward or imitation-learning loss.

The player's center must be inside the platform bounds with a 0.05-block margin.
Both consecutive feet heights must be within 0.001 blocks of y=11 to award a
landing. Passing above or beside the finish cannot win. This is a surface-height
test, not a simulator contact sensor; it relies on the fixed course geometry.
Success ends the attempt after reaching platform 1 then platform 2. Feet below
y=9 end it as a fall. Action 600 ends a stalled attempt as a timeout. Unexpected
early backend termination is a separate failure and takes precedence over a
landing on that step. A reset validates spawn and camera, then clears progress,
motion and reward history. The wrapper owns the action budget, without a
competing Minecraft server timer.

The discount factor is gamma=0.99. A reward k actions away contributes gamma^k
times its value to discounted return. Earlier safe completion is encouraged by
both discounting and the step cost.

## Learning from interaction (Lectures 9–10)

The learner chooses actions, receives observations and rewards, and updates its
policy from these experiences. This is model-free learning. The scripted baseline
instead uses hand-written jump thresholds and known geometry; it is a comparison
controller, not a learned policy or training demonstration.

During training, PPO samples an action from a categorical distribution over the
six actions. Sampling supplies exploration: even a lower-probability action can
be tried. An entropy bonus of 0.01 discourages premature collapse to one action.
As probabilities favor useful actions, the agent exploits what it has learned.
This is not epsilon-greedy exploration. Evaluation uses the highest-probability
action deterministically and performs no learning.

Tabular Q-learning stores an action value for each discrete state/action pair
and updates toward a reward plus the best next-state value. Our continuous state
would require discretization for a table. PPO instead fits neural networks and
directly updates a stochastic policy. It uses fresh on-policy rollouts rather
than a replay buffer or a Q-learning max target.

## Networks and optimization (Lectures 16–17)

The actor maps the 10 state features through two 64-unit fully connected layers
with Tanh activations to six action logits. Softmax defines the action
probabilities. The critic has its own two 64-unit Tanh layers and produces one
scalar estimate V(s), the expected discounted future return. These are separate
MLP branches after the parameter-free flattened feature input.

PyTorch computes derivatives by backpropagation. Adam uses learning rate 0.0003
and epsilon 0.00001. Gradients have a maximum norm of 0.5. Value loss has weight
0.5, and entropy has weight 0.01. There is no CNN, image encoder, attention model,
recurrent network or supervised imitation stage in this implementation.

## PPO updates (Lecture 19)

One environment collects 1,024 actions using the current actor and critic. These
rollouts include actions, rewards, predicted values and old action log
probabilities. Generalized advantage estimation (lambda=0.95, gamma=0.99)
combines temporal-difference errors to estimate whether each action did better
or worse than the critic expected. SB3 normalizes advantages in each minibatch.

PPO compares the new probability of an observed action with its old probability.
The ratio is r = pi_new(a|s) / pi_old(a|s). Its policy objective uses the smaller
of r*A and clip(r, 0.8, 1.2)*A. This limits the incentive for large policy changes;
it is not a guarantee that every probability ratio stays inside that interval.
The critic learns return targets while the entropy term encourages exploration.
Each rollout is reused for 10 optimization epochs in minibatches of 64, then
replaced with newly collected interaction.

Success, falls and the finite 600-action deadline end the task. The adapter also
marks the deadline with `TimeLimit.truncated` for reporting. Inspection of the
installed SB3 1.2.0 `collect_rollouts` confirms it does not bootstrap terminal
timeouts. We define a finite-horizon task: remaining time is observable and
continuation value after the deadline is zero. This is not a continuing task
with timeout correction. A backend exception aborts
training and writes an error/status record and an interrupted checkpoint when
possible; an interrupted run is not a completed experiment.

## Reproducibility and limits

[configs/ppo.json](../configs/ppo.json) contains explicit settings. Seeds control
Python/NumPy/PyTorch through SB3 and the environment/action spaces. Minecraft
scheduling and floating-point computation can still prevent bitwise repeatability.
Run directories save configuration, source fingerprint, package versions,
training episode records, PPO update metrics, architecture, checkpoints and status.
Intermediate checkpoints are recovery snapshots taken at action intervals;
the final model is saved after the last rollout's updates. Final checkpoint
selection is fixed before held-out evaluation, not based on its outcome.

A higher return alone does not establish better parkour. For example, earning
one checkpoint and falling differs from completing the course, and avoiding
movement can produce a timeout. We report completion, falls, timeout and backend
failure counts directly. One-time ordered rewards prevent checkpoint farming;
strict surface checks address the observed near-height loophole.

These evaluations concern one course and one spawn. Repeated deterministic
evaluation can produce identical trajectories. Three training seeds measure
variation in learning; they do not show generalization to new maps or camera
orientations.

## Local course sources

The local directory `../slides_export/` contains `Lec7_MDP-1.pdf`,
`Lec9_RL-1.pdf`, `Lec10_RL-2.pdf`, `Lec16-DL-1.pdf`, `Lec17-DL-2.pdf`, and
`Lec19-DRL.pdf`. The PDFs were extracted locally with `scripts/extract_course.py`.
Lecture 7 PDF page 5 defines MDP components; pages 7–8 discuss the Markov property
and state design. Lecture 9 PDF pages 7 and 34–38 cover interaction and Q-learning;
Lecture 10 PDF pages 6–8 discuss exploration. Lecture 17 PDF pages 9 and 18 explain
backpropagation and gradient issues. Lecture 19 PDF pages 43 and 46 explain
cautious PPO updates and the fixed rollout reference. These are PDF page indices,
which can differ from slide numbers. Lecture 16 supplies neural-network
background. Course PDFs are not redistributed.
