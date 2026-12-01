"""Agents: the abstract base class (`agent.py`) and its implementations."""

from agents.agent import Agent
from agents.random_agent import RandomAgent
from agents.wall_follower_agent import WallFollowerAgent

# Agents that can be chosen by name from the command line (run.py, experiment.py).
# Each value creates a new agent, so every episode can start from a fresh one.
AGENTS = {
    "random": lambda: RandomAgent(),
    "right-hand": lambda: WallFollowerAgent("right"),
    "left-hand": lambda: WallFollowerAgent("left"),
}


def create_agent(name: str) -> Agent:
    return AGENTS[name]()
