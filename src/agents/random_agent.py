import random

from agents.agent import Action, Agent, Observation


class RandomAgent(Agent):
    """Picks a random move among the ones not blocked by a wall.

    Useful to test the whole system end to end and as a baseline to compare
    other agents against.

    With a `seed`, the agent makes the same choices every time it plays the same
    maze, so experiments can be repeated exactly. Without one, it uses a
    different random sequence each time.
    """

    def __init__(self, seed: int | None = None, name: str | None = None) -> None:
        super().__init__(name)
        self.seed = seed
        # Own generator instead of the global `random` module, so nothing else can change its sequence
        self.rng = random.Random(seed)

    def reset(self) -> None:
        # Start every episode from the same point of the sequence, so an episode does not depend on earlier ones
        if self.seed is not None:
            self.rng.seed(self.seed)

    def act(self, obs: Observation) -> Action:
        return self.rng.choice(obs["valid_actions"])
