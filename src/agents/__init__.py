"""Agents: the abstract base class (`agent.py`) and its implementations."""

from agents.agent import Agent
from agents.random_agent import RandomAgent
from agents.wall_follower_agent import WallFollowerAgent

# Agents that can be chosen by name from the command line (run.py, experiment.py).
# Each value creates a new agent from a seed, so every episode can start from a fresh one.
# Deterministic agents ignore the seed.
AGENTS = {
    "random": lambda seed: RandomAgent(seed=seed),
    "right-hand": lambda seed: WallFollowerAgent("right"),
    "left-hand": lambda seed: WallFollowerAgent("left"),
}


def create_agent(name: str, seed: int | None = None) -> Agent:
    """Creates the agent called `name`. `seed` is used by agents that make random choices."""
    return AGENTS[name](seed)
