# Design decisions

This file records the decisions taken in the project and the reasons behind them, so it is clear not only *what* the code does but *why* it is built this way.

To add a decision, append a new entry at the end with the next number, following the same structure: **Decision**, **Why**, and optionally **Details** and **Alternatives considered**.

---

## 1. Explicit Makefile, one rule per file
**Date:** 2026-11-11 · **Commit:** `58d0d75`

**Decision:** Build with a Makefile where every source file has its own written-out rule, instead of generic pattern rules and `wildcard`.

**Why:** The project only has two source files, and an explicit Makefile can be read top to bottom without knowing make's special syntax (`%`, `$<`, `$@`, `wildcard`, `patsubst`). It also only recompiles what changed, and adds `-Wall -Wextra`.

**Alternatives considered:** A compact version using `wildcard` and pattern rules, which picks up new files automatically. It may be worth switching to it if the project grows to many source files.

**Consequence:** Every new `.cpp` file needs its own rule and must be added to the `maze.exe` rule.

## 2. Makefile works from both PowerShell and MSYS2/Linux
**Date:** 2026-11-11 · **Commit:** `58d0d75`

**Decision:** Detect which `make` is running (`MAKE_HOST == Windows32` means `mingw32-make`) and use Windows `cmd` commands there (`if not exist ... mkdir`, `rmdir /s /q`, `del`), and Unix commands (`mkdir -p`, `rm -rf`) otherwise.

**Why:** `mingw32-make` run from PowerShell has no `sh`, `rm` or `mkdir -p`. `make clean` failed, and `mkdir -p build` created a folder literally named `-p`.

**Alternatives considered:** Hard-coding the path to MSYS2's `sh.exe` (machine-specific), or only supporting the MSYS2 terminal.

## 3. Ignore build output in git
**Date:** 2026-11-11 · **Commit:** `8ed0432`

**Decision:** Add a `.gitignore` with `build/` and `maze.exe`.

**Why:** Compiled files can be regenerated at any time and should not be committed.

## 4. `Direction` enum instead of strings in `quit_wall`
**Date:** 2026-11-11 · **Commit:** `93fcf20`

**Decision:** Replace `quit_wall(..., char *wall)` and comparisons like `wall == "right"` with an `enum class Direction { Up, Down, Left, Right }`.

**Why:** Comparing a `char*` with a string literal compares memory addresses, not text. It only worked because the compiler happened to reuse the same literal, and passing a literal to `char*` is not valid in modern C++. An enum is correct by construction and the compiler catches typos.

## 5. Check grid bounds before reading neighbours
**Date:** 2026-11-11 · **Commit:** `5d0e01c`

**Decision:** Move the neighbour logic of `add_visiting` into a `mark_visiting` helper that checks the position is inside the grid **before** reading it.

**Why:** The original code read `grid[y + 1][x]` first and checked the bounds afterwards, reading outside the array on the edges. With a fixed array this went unnoticed; with `std::vector` it can crash. The helper also removed four nearly identical blocks.

## 6. Remove unused code
**Date:** 2026-11-11 · **Commits:** `9089572`, `92bddc4`

**Decision:** Remove an `add_visiting` overload and a `parent_cell` variable that were never used, and make `draw_visiting_cell` actually use its `color` parameter instead of a hard-coded constant.

**Why:** Dead code and ignored parameters make the program harder to understand and hide bugs.

## 7. Maze size from the command line
**Date:** 2026-11-11 · **Commits:** `c3ae08a`, `88b1fe0`

**Decision:** The maze size is chosen when running the program with `-w`/`--width` and `-h`/`--height` (default 20 × 10, allowed range 2–50). `--help` prints the usage. Invalid values or unknown options print an error and exit with code 1, before SDL is initialised.

**Why:** Changing the size should not require editing the code and recompiling.

**Details:**
- The grid became a `std::vector<std::vector<Cell>>` (`Grid`), because a fixed array needs its size at compile time.
- Values are parsed with `strtol`, not `atoi`, so input like `abc` or `20x` is rejected instead of silently becoming `0`.
- The minimum is 2 so that the entrance and exit can be different cells. The maximum of 50 is a sanity limit; with 40 px cells, large values can still produce a window bigger than the screen.

## 8. Entrance and exit on the border
**Date:** 2026-11-12 · **Commit:** `4be8332`

**Decision:** When the maze has finished generating, pick **two different border cells** at random as entrance and exit, and **remove their outer wall** so the opening is visible.

**Why:** It looks like a classic maze and guarantees both ends are on the edge. Choosing them only after generation finishes keeps the generation animation unchanged.

**Details:**
- Corner cells can open on either of their two outer sides.
- A dedicated `open_border_wall` is used instead of `quit_wall`, because `quit_wall` also modifies the neighbouring cell, which does not exist outside the grid.
- The old `cell_start` / `cell_end` code, which was computed at start-up but never drawn, was removed.

**Alternatives considered:** Any cell of the grid, including interior ones, marked only by colour.

## 9. Semi-transparent markers
**Date:** 2026-11-12 · **Commit:** `4be8332`

**Decision:** Draw the entrance (green) and exit (red) as filled squares with alpha 120, enabling `SDL_BLENDMODE_BLEND` only while drawing them.

**Why:** A softer look that lets the background show through. Blending must be enabled for SDL to use the alpha channel; it is switched off afterwards so nothing else is affected.

## 10. Player square moved with WASD
**Date:** 2026-11-12 · **Commit:** `3e70cc8`

**Decision:** Add a separate yellow, smaller player square that starts on the entrance once the maze is finished. It moves one cell per key press with W/A/S/D (holding a key repeats), cannot go through walls, and stops when it reaches the exit, printing `You reached the exit!` to the console.

**Why:** This is the first step towards navigating the maze: it defines the moves (up, down, left, right) and the rules (walls block movement) that an automated agent will later use.

**Details:**
- Keys are read by **scancode** (physical key position), so WASD works the same on any keyboard layout (Spanish, AZERTY…).
- `can_move` also checks the grid bounds, because the entrance and exit have an open outer wall and the player could otherwise walk out of the maze.
- The event loop now processes **every** pending event each frame (`while(SDL_PollEvent(...))`). Before, it read only one event per frame and checked `event.type` even when no event had arrived, so key presses could be lost.
- The player is drawn smaller than the markers so both are visible on the same cell.

**Alternatives considered:** Moving the green entrance marker itself; allowing the player to pass through walls.

## 11. Communication between the environment and the supervisor
**Date:** 2026-11-18 · **Updated:** 2026-11-23 · **Status:** implemented on both sides (`src/supervisor.py` and `src/main.cpp`)

**Decision:** The supervisor launches `maze.exe --agent` as a **subprocess** and both sides communicate through **standard input/output**: the supervisor writes actions to the maze's stdin and reads observations from its stdout. Messages are **JSON, one per line** ([JSON Lines](https://jsonlines.org/)), encoded in UTF-8. Every message has a `type` field that says what kind of message it is. There are two message types:

**`observation`** — environment → supervisor. Sent once the maze has finished generating, and again after every action:
```json
{"type": "observation", "position": [3, 0], "valid_actions": ["up", "right"], "step": 0, "done": false, "last_action_valid": true, "optimal_steps": 12}
```

| Field | Type | Description |
| --- | --- | --- |
| `position` | `[row, col]` | Current player cell, with `[0, 0]` at the top-left |
| `valid_actions` | list of strings | Moves not blocked by a wall: `"up"`, `"down"`, `"left"`, `"right"` |
| `step` | integer | Number of actions received so far in this episode, including invalid ones |
| `done` | boolean | `true` when the player has reached the exit |
| `last_action_valid` | boolean | `false` if the last action was blocked by a wall or was not a valid action; `true` otherwise (and in the first observation) |
| `optimal_steps` | integer | Length of the shortest path from the entrance to the exit; the same in every message of an episode. Used for metrics, not passed to the agent (added in decision 21) |
| `exit` | `[row, col]` | *Optional.* Exit cell, only if it is revealed to the agent |
| `grid_size` | `[rows, cols]` | *Optional.* Maze size, only if it is revealed to the agent |

**`action`** — supervisor → environment. Sent after the agent has chosen a move:
```json
{"type": "action", "action": "right"}
```

| Field | Type | Description |
| --- | --- | --- |
| `action` | string | One of `"up"`, `"down"`, `"left"`, `"right"` |

**Invalid actions:** if the action is blocked by a wall, or the message is not a valid action (unknown value, malformed JSON...), the player **does not move**, `step` **still increases by 1**, and the environment replies with a normal observation with `last_action_valid: false`.

**Logs:** in `--agent` mode, stdout is used **only** for JSON messages. Any other output from `maze.exe` (errors, `You reached the exit!`) goes to stderr.

**Implementation:**
- **`maze.exe --agent`** disables the WASD controls. It sends the first observation once the maze has finished generating, and one more after each action it receives.
- **stdin is read in a background thread** (`StdinReader`, in `src/StdinReader.hpp/.cpp`), which puts each line in a queue protected by a mutex. The SDL loop takes the pending lines once per frame, so the window never freezes while waiting for the supervisor.
- **Actions are parsed with a minimal hand-written JSON reader** (`json_string_field` in `src/main.cpp`), not a library. It only handles flat objects with string values and no escaped quotes, which is all the `action` message needs. Observations are written with `std::cout` and flushed with `std::endl` so the supervisor receives them immediately.
- **`maze.exe` exits on its own when stdin is closed**, so it does not stay open if the supervisor stops.
- **`MazeConnection` launches `maze.exe` with an absolute path**, because on Windows Python does not look for a bare executable name in the current directory.
- **Limitations:**
  - At most about one action is applied per frame (60 FPS), so long episodes take several seconds.
  - `exit` and `grid_size` are not sent yet.
  - ~~The supervisor does not use `last_action_valid` yet: `to_observation` drops it and `EpisodeResult` does not count invalid actions.~~ Solved in decision 20.

**Why:**
- **Standard input/output** is the simplest transport: no network code, the supervisor controls the maze's lifetime, and messages can be tested by running `maze.exe --agent` by hand and typing them.
- **JSON** can be read and written easily from both C++ and Python, and is human-readable, so messages can be inspected by hand while debugging.
- **One message per line** makes it trivial to know where a message ends: the receiver just reads a line.
- **The `type` field** allows new message kinds to be added later (e.g. reset) without breaking the existing ones.
- **The fields match `Observation` and `Action` in `src/agents/agent.py`**, so the supervisor can pass the parsed message to the agent with almost no conversion. Coordinates are sent as JSON arrays and become tuples on the Python side.
- **Actions are lowercase strings** (the values of the `Action` enum) rather than numbers or WASD keys, so the messages are self-explanatory and independent of the keyboard controls.
- **Invalid actions cost a step** instead of being rejected, so an agent that keeps choosing impossible moves (e.g. an LLM that ignores the walls) is penalised and cannot get stuck forever: the supervisor's step limit still applies. `last_action_valid` lets the supervisor count these mistakes as a metric.

**Alternatives considered:**
- A TCP socket on `localhost`: more flexible (separate processes, even separate machines) but more complex. It could replace stdin/stdout later by writing another `Connection` in the supervisor.
- For invalid actions: not counting the step (an agent could loop forever on invalid moves), or replying with a separate `error` message (one more message type to handle on both sides).

**Open questions:**
- Whether the agent may see the whole maze, and whether `exit` and `grid_size` are revealed.

## 12. Abstract `Agent` interface
**Date:** 2026-11-16 · **Commit:** `26d8e37`

**Decision:** Every agent is a subclass of the abstract class `Agent` (`src/agents/agent.py`), with:
- `act(obs) -> Action` (abstract): the only method a subclass must implement.
- `reset()`: called by the supervisor at the start of each episode; does nothing by default.
- `update(obs, action, next_obs, done)`: called after each action is applied; does nothing by default.

Moves are an `Action` enum (`UP`, `DOWN`, `LEFT`, `RIGHT`) whose values are the strings `"up"`, `"down"`, `"left"`, `"right"`, and observations are an `Observation` `TypedDict` (`position`, `valid_actions`, `step`, `last_action_valid` (added in decision 20), and optionally `exit` and `grid_size`).

**Why:**
- **One interface for every agent** (random, rule-based, LLM…), so the supervisor and the experiments work with any of them without changes.
- **`Action` as an enum** closes the set of possible moves: a typo or an invented move fails immediately instead of passing silently. Because it inherits from `str`, `Action.UP == "up"` and it can be sent as JSON directly.
- **`Observation` as a `TypedDict`** documents which fields the agent receives, and editors and type checkers can catch mistakes. At runtime it is still a plain `dict`, so the JSON received from the environment needs almost no conversion.
- **`update` receives the whole transition** (`obs`, `action`, `next_obs`, `done`): what the agent saw, what it did and what happened. Agents that learn or keep a memory (e.g. the history for an LLM) get everything in one call, and it is the only place where the agent sees the final observation that reached the exit.

**Alternatives considered:** Plain strings and dicts (no documentation of the fields, no early errors); a `dataclass` or `pydantic` model for the observation (runtime validation, but conversion to and from JSON). These can be revisited if the observation grows.

## 13. Code organization of the Python side
**Date:** 2026-11-19 · **Updated:** 2026-11-30 · **Commits:** `49ec30e`, `ecac9c2`, `478b70d`, `3eb9676`, `349036c`

**Decision:**
- **`src/agents/`** is a package with the base class (`agent.py`) and **one module per agent** (`random_agent.py`, `wall_follower_agent.py`…). Module names are lowercase with underscores and class names in CamelCase, following [PEP 8](https://peps.python.org/pep-0008/).
- **The agents that can be chosen by name** are registered in a single `AGENTS` dictionary in `src/agents/__init__.py`.
- **`src/supervisor.py`** only contains the connection with `maze.exe` and the episode loop. It does not know which agents exist or how the program is launched.
- **Entry points are separate scripts**: `src/run.py` (one episode) and `src/experiment.py` (many episodes). Command-line helpers they share (`seed_type`, `build_maze_args`) live in `src/cli.py`.

**Why:**
- Adding an agent means creating one file and adding one line to `AGENTS`; the supervisor and the scripts do not change.
- Each agent's dependencies stay in its own module: a future LLM agent can import its API library without forcing it on everything that imports `Agent`.
- Keeping the supervisor free of configuration and command-line code makes it reusable from tests and from different scripts.

## 14. Wall-follower agents as a baseline and as a check for cycles
**Date:** 2026-11-24 · **Commits:** `a9ec47a`, `6ff284e`

**Decision:** Add `WallFollowerAgent`, which follows one wall of the maze. Relative to the direction it is facing, it tries in order: turn to its preferred side, go straight, turn to the other side, go back. It comes in two versions: `right-hand` and `left-hand`. Agents are chosen in `run.py` with `--agent`.

**Why:**
- **It verifies that the mazes have no cycles.** In a "perfect" maze (no cycles, as produced by Prim's algorithm) every wall is connected to the outer wall, so following one always reaches the exit, in at most 2 × (cells − 1) steps. If a wall follower ever got stuck until the step limit, the maze would have a cycle. In every test it reached the exit within that bound.
- **It is a deterministic, non-trivial baseline** to compare other agents against, in addition to `RandomAgent`.

**Details:** At the start the agent does not know which way it is facing, so it takes the first open direction as its initial heading.

## 15. Reproducible mazes with `--seed`
**Date:** 2026-11-26 · **Commits:** `ddbd2b5`, `4df1c5f`

**Decision:** `maze.exe` accepts `--seed <n>` (0–4294967295), and `run.py` passes it through. The same seed and size always produce the same maze, entrance and exit. Without `--seed` the current time is used, and in both cases the seed is printed to stderr (`Seed: <n>`).

**Why:** To compare agents fairly they must play exactly the same mazes, and any interesting maze must be reproducible later. Printing the seed even when it is not given means no maze is lost.

**Details:**
- Every random decision of the maze (Prim's starting cell, each frontier cell picked, entrance and exit) comes from the random generator seeded with `seed`, always in the same order, so the result does not depend on timing. The generator was originally `rand()`; see decision 18.
- The seed is validated on both sides (`parse_seed` in C++ and `seed_type` in Python), and negative numbers are rejected explicitly because `strtoul` would wrap them around.

**Known limitations:**
- ~~`rand()` is implemented differently on Windows and Linux, so the same seed can give different mazes on each.~~ Solved in decision 18.
- ~~Only the maze is fixed: `RandomAgent` is not seeded yet, so its results still vary between runs.~~ Solved in decision 19.
- Adding or reordering a random draw in the generation changes the maze of every seed, so results should be recorded together with the commit.

## 16. Fast mode (`--fast`)
**Date:** 2026-11-27 · **Commits:** `ffbc46c`, `cd0c747`, `7a4fad0`

**Decision:** `maze.exe --fast` (and `run.py --fast`) generates the whole maze before showing it instead of animating it, and in agent mode replies to each action as soon as it arrives instead of once per frame. The window is still shown, redrawn at most 60 times per second.

**Why:** In normal mode an episode is limited by the 60 FPS loop: the generation draws one cell per frame and the agent can take at most one step per frame. A 20 × 10 maze with 174 steps took 6.3 s; with `--fast` it takes about 0.2 s (11–65 times faster in the tests), which makes experiments with hundreds of episodes practical.

**Details:**
- **The same seed gives the same maze with and without `--fast`.** One step of the algorithm was moved into `generation_step`, which the normal mode calls once per frame and `--fast` calls in a loop, making the same `rand()` calls in the same order. This was checked by comparing whole trajectories in both modes.
- **No busy waiting:** between actions the loop sleeps on `StdinReader::wait_for_line` (a condition variable) until a line arrives or it is time to redraw, so the CPU stays almost idle while waiting for the agent.

**Alternatives considered:** A mode without a window (`--headless`), useful to run experiments on a server. It was left for later because it requires not initializing SDL's video.

## 17. Experiments: same mazes for every agent, one CSV row per episode
**Date:** 2026-11-30 · **Commits:** `41ee29e`, `47b7f2d`, `b8049a2`

**Decision:** `src/experiment.py` runs several agents on the mazes generated by the seeds `first-seed`, `first-seed + 1`, … and writes one CSV row per episode (`agent`, `seed`, `width`, `height`, `max_steps`, `reached_exit`, `steps`, `invalid_actions` (added in decision 20), `optimal_steps` and `efficiency` (added in decision 21), `duration_s`, `error`), followed by a summary per agent.

**Why:**
- **The same seeds for every agent** make the comparison fair: differences come from the agents, not from easier or harder mazes.
- **One row per episode (raw data)** instead of only averages, so the results can be analysed later in any way (other statistics, plots…).

**Details:**
- `maze.exe` runs with `--fast` by default; `--watch` shows the animation.
- Each episode uses a new `maze.exe` process and a new agent, so episodes are independent.
- Rows are written and flushed as soon as each episode ends, so the results are kept if the experiment is interrupted.
- If an episode fails (e.g. `maze.exe` cannot start), the error is written in the `error` column and the experiment continues.
- Step statistics in the summary only count the episodes where the agent reached the exit, because failed ones only reflect the step limit.
- **Results always go to the project's `results/` folder** (created if needed and ignored by git), wherever the script is run from. `--output` is only a file name inside it, and paths that would leave the folder are rejected.

## 18. `std::mt19937` instead of `rand()`
**Date:** 2026-12-14

**Decision:** The maze uses a `std::mt19937` generator (`Rng` in `src/main.cpp`), created with the seed and passed by reference to the functions that need random numbers (`generation_step`, `pick_entrance_and_exit`). Random indices are drawn with `random_index(rng, n)`, which takes the raw 32-bit output of the generator and uses rejection sampling to return a value in `[0, n)`.

**Why:**
- **The same seed now gives the same maze on any platform.** The C++ standard does not define how `rand()` works, and the Windows and Linux implementations produce different sequences. `std::mt19937` (the Mersenne Twister) is defined exactly by the standard; the standard even fixes its 10000th output (4123659995), which was checked with the compiler used here.
- **`std::uniform_int_distribution` is not used** because its algorithm is left to each standard library, so it could break the cross-platform guarantee. `random_index` only relies on the generator's raw output.
- **Rejection sampling** removes the small bias of `rng() % n` (values that do not fill a whole block of `n` are drawn again).
- **Passing the generator explicitly** instead of using a hidden global state makes it clear which functions consume random numbers, and in what order.

**Consequences:**
- **Every seed produces a different maze than before this change.** Results obtained with `rand()` (before this decision) cannot be compared seed by seed with new ones and should be run again. For example, the right-hand agent now needs 237 steps on the 20 × 10 maze with seed 123 (174 before).
- A seed still gives the same maze with and without `--fast` and on every run, and the mazes are still perfect: on 100 mazes of 10 × 6 the wall followers always reached the exit within the bound of 2 × (cells − 1) = 118 steps.
- Identical mazes on Linux follow from the standard, but they have not been tested on a Linux machine yet.

## 19. Seeded `RandomAgent`: the maze seed is also the agent's seed
**Date:** 2026-12-14

**Decision:** `RandomAgent` accepts a `seed` and uses its own `random.Random(seed)` generator. `reset()` seeds it again, so every episode starts from the same point of the sequence. `create_agent(name, seed)` passes the seed to every agent (deterministic agents ignore it), and both `run.py` and `experiment.py` give the agent **the same seed as the maze**.

**Why:**
- **Experiments become fully reproducible.** Before, the wall followers always gave the same results but `RandomAgent` did not, so running the same experiment twice produced a different CSV. Now the whole CSV is identical except for `duration_s` (checked with 20 mazes × 3 agents, run twice).
- **Its own generator** instead of the global `random` module, so nothing else in the program (another agent, a library) can shift its sequence.
- **Reusing the maze seed** keeps the command line simple (one `--seed`, one `seed` column in the CSV) and still gives a different sequence for every maze.

**Details:** Without a seed (`run.py` without `--seed`), `RandomAgent` behaves as before and chooses differently every time.

**Alternatives considered:** A separate `--agent-seed` option, to run the random agent several times on the same maze with different choices. It can be added if that kind of experiment is needed.

## 20. Invalid actions: seen by the agent and counted as a metric
**Date:** 2026-12-14

**Decision:** The `last_action_valid` field that `maze.exe` already sent (decision 11) is now used on the Python side:
- **It is part of the `Observation`** the agent receives, so an agent knows when its previous move was blocked by a wall.
- **The supervisor counts invalid actions** in `EpisodeResult.invalid_actions`.
- **`run.py` prints it**, `experiment.py` writes it in a new `invalid_actions` CSV column, and the summary shows `invalid`: the share of all actions (over the episodes without errors) that were invalid.

**Why:**
- **It will be one of the key metrics for an LLM agent**, which, unlike the current agents, can choose a move that a wall blocks. Having the column now keeps the CSV format the same when that agent arrives.
- **Telling the agent** lets it react to its own mistakes (e.g. an LLM can be told "that move was blocked") instead of having to compare positions itself.
- **The share of actions**, rather than an average per episode, does not depend on how long the episodes are.

**Details:**
- Invalid actions still count in `steps` (as decided in 11), so `steps − invalid_actions` is the number of real moves.
- Checked with a test agent that tries a blocked direction before each real move: the counted invalid actions matched the expected number exactly, every blocked move came back with `last_action_valid: false` and the same position, and the wall followers and `RandomAgent` give 0.

## 21. Shortest path and efficiency
**Date:** 2026-12-15

**Decision:**
- **`maze.exe` computes the shortest path** from the entrance to the exit with a breadth-first search (`shortest_path_length`) once the maze is finished, and sends it as `optimal_steps` in every observation (decision 11).
- **The supervisor keeps it for the metrics but does not pass it to the agent** (`to_observation` leaves it out), and stores it in `EpisodeResult.optimal_steps`.
- **Efficiency** = `steps / optimal_steps` for an episode where the agent reached the exit (`EpisodeResult.efficiency`): 1.0 is a perfect run, 2.0 means twice the steps that were needed. It is empty for episodes that did not reach the exit.
- `run.py` prints both, `experiment.py` adds the `optimal_steps` and `efficiency` columns to the CSV, and the summary shows the **median** efficiency of the solved episodes.

**Why:**
- **Steps alone do not say whether an agent did well**: 50 steps is very good if the exit is 48 steps away and very bad if it is 3 steps away. Efficiency compares every episode against the best possible one, so results can be compared between mazes and between maze sizes.
- **The environment computes it** because it is the only part that knows the walls. The supervisor only sees what the agent sees.
- **The BFS follows the same rules as the player** (`can_move`), so the shortest path is exactly the shortest sequence of valid actions.
- **Hidden from the agent** because knowing how far the exit is would be a hint. Whether an agent may see it can be decided per experiment later, like `exit` and `grid_size`.
- **Sent in every observation** (not only the first) so all messages have the same fields.

**Details:**
- Invalid actions count in `steps`, so they lower the efficiency too.
- Checked independently: in a maze without cycles there is only one simple path between two cells, so removing the back-and-forth from a wall follower's trajectory gives the shortest path. Its length matched `optimal_steps` in all 64 episodes tested (8 × 5, 20 × 10 and 50 × 50 mazes, both hands), and `optimal_steps` was the same in every message.

**Median instead of mean in the summary:** the mean of the efficiencies is very sensitive to short paths. When the exit is next to the entrance, a wall follower that goes the wrong way first can get values like 114 / 2 = 57, which pull the mean up a lot. With 100 mazes of 10 × 6, the means were 50.51 (random), 8.03 (right-hand) and 8.73 (left-hand), while the medians were 35.40, 3.53 and 3.40, which describe a typical episode much better. The CSV keeps every episode's efficiency, so other summaries (the mean, or the total steps divided by the total optimal steps) can still be computed.

## 22. Automated tests with pytest
**Date:** 2026-12-18

**Decision:**
- **Tests in `tests/`, run with `python -m pytest`** from the project root. `pytest.ini` adds `src/` to the import path, so the tests import the code the same way it imports itself (`from agents.agent import ...`) without changing it. pytest is listed in `requirements-dev.txt`, since only development needs it.
- **`FakeMaze`** (`tests/helpers.py`): a small maze written by hand in Python that implements the supervisor's `Connection` interface and answers like `maze.exe` (invalid actions count as a step and do not move the player, `done` at the exit). The agent and supervisor tests use it.
- **`test_maze_exe.py` tests the real environment**: the protocol (walls, unknown and malformed messages, closing stdin), seeds, `--fast` giving the same maze, `optimal_steps` and the wall followers always reaching the exit. They use small mazes and `--fast`, and are skipped if `maze.exe` has not been built.

**Why:**
- **Everything so far had been checked with one-off scripts** that were not kept. The LLM agent will change the supervisor and the agents, and the tests show in a few seconds whether something that worked before has broken.
- **A fake maze** makes the supervisor tests fast, independent of the C++ build, and exact: the maze is known, so the expected steps, invalid actions and efficiency can be written down. This is why the supervisor takes a `Connection` instead of starting `maze.exe` itself.
- **The real `maze.exe` still needs its own tests**, because the fake maze only proves that the supervisor works with something that follows the protocol, not that `maze.exe` does.
- **Skipped instead of failing without `maze.exe`**, so the Python tests can be run without building the C++ part.

**Details:**
- The `optimal_steps` test repeats the check from decision 21 on a few mazes: removing the back-and-forth from a wall follower's trajectory must give exactly `optimal_steps`.
- The drawing (SDL) and `experiment.py` are not tested. Running the tests on GitHub Actions is left for later, because `maze.exe` needs SDL2 and a display.
- 74 tests, about 6 seconds in total; almost all of the time is spent starting `maze.exe`.
