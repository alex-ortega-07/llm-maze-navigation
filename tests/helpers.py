"""Shared test helpers: a fake maze that replaces maze.exe, and simple agents with a known behaviour."""

from agents.agent import Action, Agent, Observation

MOVES = {
    Action.UP: (-1, 0),
    Action.DOWN: (1, 0),
    Action.LEFT: (0, -1),
    Action.RIGHT: (0, 1),
}

Cell = tuple[int, int]


class FakeMaze:
    """A maze written by hand that speaks the same protocol as `maze.exe --agent`.

    It implements the supervisor's Connection interface (send / receive / close),
    so the supervisor can be tested without starting maze.exe. Like maze.exe:
        - an invalid action (blocked by a wall, unknown or malformed) does not move the player,
          but still counts as a step and sets last_action_valid to false;
        - every action is answered with one observation;
        - `done` becomes true when the player reaches the exit.

    `passages` lists the pairs of neighbouring cells with no wall between them.
    """

    def __init__(self, passages: list[tuple[Cell, Cell]], entrance: Cell, exit: Cell,
                 optimal_steps: int | None = None) -> None:
        self.passages = {frozenset(pair) for pair in passages}
        self.position = entrance
        self.exit = exit
        self.optimal_steps = optimal_steps
        self.step = 0
        self.last_action_valid = True
        self.sent: list[dict] = []
        """Every message the supervisor sent, in order."""
        self.closed = False
        self._pending = [self._observation()]  # maze.exe sends the first observation without waiting

    def valid_actions(self, cell: Cell) -> list[Action]:
        # Same order as maze.exe: up, down, left, right
        return [action for action in MOVES if frozenset((cell, self._neighbour(cell, action))) in self.passages]

    def send(self, message: dict) -> None:
        self.sent.append(message)

        action = message.get("action") if message.get("type") == "action" else None
        valid = action in {a.value for a in self.valid_actions(self.position)}

        if valid:
            self.position = self._neighbour(self.position, Action(action))

        self.step += 1
        self.last_action_valid = valid
        self._pending.append(self._observation())

    def receive(self) -> dict:
        if not self._pending:
            raise ConnectionError("the fake maze has no message to send")
        return self._pending.pop(0)

    def close(self) -> None:
        self.closed = True

    def _observation(self) -> dict:
        message = {
            "type": "observation",
            "position": list(self.position),
            "valid_actions": [action.value for action in self.valid_actions(self.position)],
            "step": self.step,
            "done": self.position == self.exit,
            "last_action_valid": self.last_action_valid,
        }
        if self.optimal_steps is not None:
            message["optimal_steps"] = self.optimal_steps
        return message

    @staticmethod
    def _neighbour(cell: Cell, action: Action) -> Cell:
        dy, dx = MOVES[action]
        return (cell[0] + dy, cell[1] + dx)


def u_shaped_maze() -> FakeMaze:
    """A 2x3 perfect maze shaped like a U turned on its side:

        E . .        E = entrance (0, 0)
        ----+        X = exit (1, 0)
        X . .        the only path: right, right, down, left, left (5 steps)
    """
    return FakeMaze(
        passages=[((0, 0), (0, 1)), ((0, 1), (0, 2)), ((0, 2), (1, 2)), ((1, 2), (1, 1)), ((1, 1), (1, 0))],
        entrance=(0, 0),
        exit=(1, 0),
        optimal_steps=5,
    )


U_MAZE_SOLUTION = [Action.RIGHT, Action.RIGHT, Action.DOWN, Action.LEFT, Action.LEFT]


class ScriptedAgent(Agent):
    """Plays a fixed list of actions, then repeats the last one."""

    def __init__(self, actions: list[Action]) -> None:
        super().__init__()
        self.actions = actions
        self.index = 0

    def reset(self) -> None:
        self.index = 0

    def act(self, obs: Observation) -> Action:
        action = self.actions[min(self.index, len(self.actions) - 1)]
        self.index += 1
        return action


class SpyAgent(ScriptedAgent):
    """A ScriptedAgent that records every call the supervisor makes."""

    def __init__(self, actions: list[Action]) -> None:
        super().__init__(actions)
        self.resets = 0
        self.seen: list[Observation] = []
        self.updates: list[tuple[Observation, Action, Observation, bool]] = []

    def reset(self) -> None:
        super().reset()
        self.resets += 1

    def act(self, obs: Observation) -> Action:
        self.seen.append(obs)
        return super().act(obs)

    def update(self, obs: Observation, action: Action, next_obs: Observation, done: bool) -> None:
        self.updates.append((obs, action, next_obs, done))


def make_obs(valid_actions: list[Action], position: Cell = (0, 0), step: int = 0) -> Observation:
    """An observation with only the required fields, for testing agents on their own."""
    return {"position": position, "valid_actions": valid_actions, "step": step, "last_action_valid": True}
