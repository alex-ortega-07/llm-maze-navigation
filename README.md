# llm-maze-navigation
A research project on maze navigation by AI agents. A C++/SDL2 application generates a random maze, drawing each step of the generation in real time, and the maze can then be solved either by hand (WASD) or by an agent written in Python.

The maze is built with a **randomized Prim's algorithm**: starting from a random cell, it repeatedly picks a random frontier cell, connects it to an already visited neighbour by removing the wall between them, and continues until every cell has been visited.

## Architecture
The system has three parts:

| Part | File | Role |
| --- | --- | --- |
| **Environment** | `src/main.cpp` (`maze.exe`) | Generates and draws the maze, and owns the player position |
| **Supervisor** | `src/supervisor.py` | Receives the state from the environment, asks the agent for a move and sends it back |
| **Agent** | `src/agents/` | Receives an observation and chooses the next move |

The supervisor launches `maze.exe --agent` as a subprocess, and both sides exchange JSON messages, one per line, over standard input/output. The message format is described in [DECISIONS.md](DECISIONS.md) (decision 11).

## Requirements
- A C++17 compiler (`g++`)
- [SDL2](https://www.libsdl.org/) and SDL2_ttf
- `make`
- Python 3.11 or newer, to run agents (no external packages needed)
- [pytest](https://docs.pytest.org/), only to run the tests: `pip install -r requirements-dev.txt`

### Windows (MSYS2)
Open the **MSYS2 UCRT64** terminal and install:
```bash
pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-make mingw-w64-ucrt-x86_64-SDL2 mingw-w64-ucrt-x86_64-SDL2_ttf
```
To use the tools from PowerShell too, add `C:\msys64\ucrt64\bin` to your `PATH`.

> Run `maze.exe` from PowerShell or the MSYS2 UCRT64 terminal. Git Bash puts its own C++ runtime first in the `PATH`, and `maze.exe` fails to start there.

### Linux (Debian/Ubuntu)
```bash
sudo apt install g++ make libsdl2-dev libsdl2-ttf-dev python3
```

## Build
From the project root:

| Action | PowerShell / cmd | MSYS2 / Linux |
| --- | --- | --- |
| Build | `mingw32-make` | `make` |
| Build and run | `mingw32-make run` | `make run` |
| Remove build files | `mingw32-make clean` | `make clean` |

The executable is created as `maze.exe` in the project root, and object files go to `build/`.

## Playing manually
Run `maze.exe` (or `mingw32-make run`). Once the maze is fully generated, an **entrance** (green) and an **exit** (red) are picked at random on two different border cells, and their outer walls are opened. A yellow **player** square then appears on the entrance.

### Controls
| Key | Action |
| --- | --- |
| `W` / `A` / `S` / `D` | Move the player up / left / down / right |
| `ESC` | Exit |

The player moves one cell per key press (hold the key to keep moving) and cannot go through walls. When it reaches the exit, `You reached the exit!` is printed to the console and the player stops moving.

Note that the window is **borderless, always on top and hides the mouse cursor**, so `ESC` is the way to close it.

### Options
The maze size can be set from the command line (default: 20 columns × 10 rows, allowed range 2–50):

```bash
maze.exe -w 30 -h 15
maze.exe --width 30 --height 15
maze.exe --seed 42
maze.exe --help
```

| Option | Description |
| --- | --- |
| `-w`, `--width <n>` | Number of columns |
| `-h`, `--height <n>` | Number of rows |
| `--agent` | Agent mode: read actions from stdin and write observations to stdout; WASD is disabled. Used by the supervisor |
| `--seed <n>` | Random seed (0–4294967295). The same seed and size always produce the same maze, entrance and exit. Without it, the current time is used; the seed is printed to the console either way, so any maze can be reproduced |
| `--fast` | Generate the maze instantly instead of animating it (a seed gives the same maze with or without it). In agent mode, also reply to each action as soon as it arrives instead of once per frame |
| `--help` | Show the help and exit |

Each cell is 40 px wide, so large values can make the window bigger than the screen.

## Running an agent
Build `maze.exe` first, then run from the project root:

```bash
python src/run.py --width 10 --height 5
```

This launches `maze.exe` in agent mode and lets the agent play one episode. At the end it prints whether the agent reached the exit and how many steps it took, for example:

```
RandomAgent(name='RandomAgent'): reached_exit=True steps=20 invalid_actions=0 optimal_steps=8 efficiency=2.50
```

| Option | Description |
| --- | --- |
| `--agent <name>` | Agent to run: `random` (default), `right-hand` or `left-hand` |
| `--exe <path>` | Path to the maze executable (default `maze.exe`) |
| `-w`, `--width <n>` | Number of columns |
| `--height <n>` | Number of rows (there is no `-h`, which shows the help) |
| `--max-steps <n>` | Stop the episode after this many actions (default 500) |
| `--seed <n>` | Seed (0–4294967295) for the maze, passed to `maze.exe`, and for the agent's random choices (`random`). Use the same seed and size to compare agents on the same maze |
| `--fast` | Passes `--fast` to `maze.exe`: no generation animation and no limit of one step per frame. Use it for experiments; leave it out to watch the agent move |

### Available agents
| Name | Class | Behaviour |
| --- | --- | --- |
| `random` | `RandomAgent` | Picks a random move among the ones not blocked by a wall. Useful to test the whole system and as a baseline |
| `right-hand` | `WallFollowerAgent("right")` | Wall follower: turns right if it can, otherwise goes straight, otherwise turns left, otherwise goes back |
| `left-hand` | `WallFollowerAgent("left")` | Same, preferring left turns |

The generated mazes have no cycles (they are "perfect" mazes), so the wall followers always reach the exit, in at most 2 × (cells − 1) steps. In a maze with cycles they could loop forever.

```bash
python src/run.py --agent right-hand --width 20 --height 10 --max-steps 2000
```

By default the maze generation is animated and the agent moves at most one cell per frame (60 per second), so you can watch it. Add `--fast` to run the same episode in a fraction of a second (for example, 0.2 s instead of 6.3 s for 174 steps on a 20 × 10 maze).

To compare agents on the same maze, give them the same `--seed` and size:

```bash
python src/run.py --agent right-hand --width 10 --height 6 --seed 123
python src/run.py --agent left-hand --width 10 --height 6 --seed 123
```

## Running experiments
`src/experiment.py` runs several agents on the **same set of mazes** (seeds `first-seed`, `first-seed + 1`, …) and saves one row per episode to a CSV file in the `results/` folder (ignored by git). `maze.exe` runs with `--fast`, so each episode takes a fraction of a second.

```bash
python src/experiment.py --episodes 100 --width 10 --height 6 --max-steps 1000
```

While it runs it prints one line per episode, and at the end a summary per agent:

```
agent        episodes   success  mean steps   min   max median eff.  invalid  errors
random            100       80%       388.3     1   979       35.40     0.0%       0
right-hand        100      100%        54.5     1   116        3.53     0.0%       0
left-hand         100      100%        52.8     1   117        3.40     0.0%       0
```

`mean steps`, `min` and `max` only count the episodes where the agent reached the exit. `median eff.` is the median of the efficiency (steps / shortest path) over those episodes: 1.0 means the shortest path, 2.0 twice the steps that were needed. `maze.exe` computes the shortest path with a breadth-first search; the agent does not receive it. The median is used instead of the mean because mazes where the exit is very close to the entrance can give huge values (e.g. 114 steps for a 2-step path is 57) that would pull the mean up: in the example above, the means are 50.51, 8.03 and 8.73. `invalid` is the share of all actions that were blocked by a wall: they count as a step but the player does not move. The current agents only choose valid moves, so it is 0%; it matters for agents that can make mistakes, such as an LLM.

| Option | Description |
| --- | --- |
| `--agents <names>` | Agents to compare, separated by spaces (default: all) |
| `--episodes <n>` | Number of mazes per agent (default 10) |
| `--first-seed <n>` | Seed of the first maze (default 0) |
| `-w`, `--width <n>` / `--height <n>` | Maze size (default 20 × 10) |
| `--max-steps <n>` | Stop each episode after this many actions (default 500) |
| `--output <name>` | Name of the CSV file (default `experiment_<date>_<time>.csv`). It is always written inside the project's `results/` folder, which is created if needed; `.csv` is added if missing |
| `--watch` | Show the animation instead of running with `--fast` (much slower) |
| `--exe <path>` | Path to the maze executable (default `maze.exe`) |

CSV columns: `agent`, `seed`, `width`, `height`, `max_steps`, `reached_exit`, `steps`, `invalid_actions`, `optimal_steps`, `efficiency` (empty if the agent did not reach the exit), `duration_s`, `error`. Rows are written as the experiment runs, so the results are kept if it is interrupted. If an episode fails (for example, `maze.exe` cannot start), the error is written in the `error` column and the experiment continues.

**The same command always gives the same results.** The wall followers are deterministic, and `RandomAgent` uses the maze seed as its own seed, so it makes the same choices every time it plays the same maze. Only `duration_s` changes between runs.

### Writing a new agent
Create a module in `src/agents/` with a subclass of `Agent` (from `src/agents/agent.py`) that implements `act`, and add it to the `AGENTS` dictionary in `src/agents/__init__.py` so it can be chosen with `--agent` (in `run.py`) and `--agents` (in `experiment.py`):

```python
from agents.agent import Action, Agent, Observation

class MyAgent(Agent):
    def act(self, obs: Observation) -> Action:
        ...
```

`reset()` (called at the start of each episode) and `update()` (called after each action) can be overridden to keep a memory between steps.

## Running the tests
From the project root:
```bash
python -m pytest
```

| File | What it tests | Needs `maze.exe` |
|---|---|---|
| `tests/test_agents.py` | `RandomAgent`, `WallFollowerAgent` and `create_agent` | No |
| `tests/test_supervisor.py` | The episode loop: step limit, invalid actions, efficiency, what the agent receives | No |
| `tests/test_cli.py` | Seed and argument checks shared by `run.py` and `experiment.py` | No |
| `tests/test_maze_exe.py` | The real protocol: walls, bad messages, seeds, `--fast`, `optimal_steps` | Yes |

The first three use `FakeMaze` (`tests/helpers.py`), a small maze written in Python that speaks the same protocol as `maze.exe`, so they run in a fraction of a second. `test_maze_exe.py` starts `maze.exe` (a window opens briefly) and is skipped if it has not been built. Run a single file with `python -m pytest tests/test_supervisor.py`.

## Project structure
```
├── src/
│   ├── main.cpp            # Environment: maze generation, drawing, WASD and agent mode
│   ├── Cell.hpp/.cpp       # A maze cell and its walls
│   ├── StdinReader.hpp/.cpp# Reads stdin in a background thread (agent mode)
│   ├── supervisor.py       # Connects maze.exe with an agent
│   ├── run.py              # Entry point to run one episode
│   ├── experiment.py       # Runs several agents on the same mazes and saves a CSV
│   ├── cli.py              # Command-line helpers shared by run.py and experiment.py
│   └── agents/
│       ├── __init__.py     # AGENTS: the agents that can be chosen by name
│       ├── agent.py        # Abstract Agent, Action and Observation
│       ├── random_agent.py # RandomAgent
│       └── wall_follower_agent.py # WallFollowerAgent (right-hand / left-hand rule)
├── tests/
│   ├── helpers.py          # FakeMaze and test agents shared by the tests
│   └── test_*.py           # Tests, run with `python -m pytest`
├── assets/                 # Images and GIFs used in this README
├── DECISIONS.md            # Design decisions and the reasons behind them
├── Makefile
├── pytest.ini              # pytest settings (code in src/, tests in tests/)
└── requirements-dev.txt    # Packages needed only for development (pytest)
```

## Demo
The `right-hand` agent solving a maze:

![Right-hand agent solving a maze](assets/right-hand-agent.gif)
