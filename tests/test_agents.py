"""Tests for the agents on their own, and for solving a small maze with the supervisor."""

import itertools

import pytest

from agents import AGENTS, create_agent
from agents.agent import Action
from agents.random_agent import RandomAgent
from agents.wall_follower_agent import WallFollowerAgent
from helpers import make_obs, u_shaped_maze
from supervisor import Supervisor

UP, DOWN, LEFT, RIGHT = Action.UP, Action.DOWN, Action.LEFT, Action.RIGHT

# Every non-empty set of valid actions a cell can have
ALL_VALID_SETS = [list(combo) for n in range(1, 5) for combo in itertools.combinations(Action, n)]


def play(agent, valid_sets):
    return [agent.act(make_obs(valid)) for valid in valid_sets]


# --- RandomAgent ---

def test_random_agent_only_picks_valid_actions():
    agent = RandomAgent(seed=0)
    for valid in ALL_VALID_SETS * 20:
        assert agent.act(make_obs(valid)) in valid


def test_random_agent_same_seed_same_choices():
    assert play(RandomAgent(seed=7), ALL_VALID_SETS * 5) == play(RandomAgent(seed=7), ALL_VALID_SETS * 5)


def test_random_agent_different_seeds_different_choices():
    assert play(RandomAgent(seed=1), ALL_VALID_SETS * 5) != play(RandomAgent(seed=2), ALL_VALID_SETS * 5)


def test_random_agent_reset_restarts_the_sequence():
    agent = RandomAgent(seed=7)
    first = play(agent, ALL_VALID_SETS * 5)
    agent.reset()
    assert play(agent, ALL_VALID_SETS * 5) == first


# --- WallFollowerAgent ---

# Facing UP, the right-hand rule tries: right, straight (up), left, back (down)
@pytest.mark.parametrize("valid, expected", [
    ([UP, DOWN, LEFT, RIGHT], RIGHT),
    ([UP, DOWN, LEFT], UP),
    ([DOWN, LEFT], LEFT),
    ([DOWN], DOWN),
])
def test_right_hand_priority(valid, expected):
    agent = WallFollowerAgent("right")
    agent.heading = UP
    assert agent.act(make_obs(valid)) == expected


# The left-hand rule is the mirror image: left, straight, right, back
@pytest.mark.parametrize("valid, expected", [
    ([UP, DOWN, LEFT, RIGHT], LEFT),
    ([UP, DOWN, RIGHT], UP),
    ([DOWN, RIGHT], RIGHT),
    ([DOWN], DOWN),
])
def test_left_hand_priority(valid, expected):
    agent = WallFollowerAgent("left")
    agent.heading = UP
    assert agent.act(make_obs(valid)) == expected


def test_wall_follower_turns_with_its_heading():
    # Facing RIGHT, "turn right" means going DOWN
    agent = WallFollowerAgent("right")
    agent.heading = RIGHT
    assert agent.act(make_obs([UP, DOWN, LEFT, RIGHT])) == DOWN
    assert agent.heading == DOWN


def test_wall_follower_reset_forgets_heading():
    agent = WallFollowerAgent("right")
    agent.act(make_obs([LEFT]))
    agent.reset()
    assert agent.heading is None


@pytest.mark.parametrize("hand", ["right", "left"])
def test_wall_follower_solves_a_perfect_maze(hand):
    result = Supervisor(u_shaped_maze(), WallFollowerAgent(hand), max_steps=50).run_episode()
    assert result.reached_exit


# --- create_agent ---

@pytest.mark.parametrize("name, agent_type", [
    ("random", RandomAgent),
    ("right-hand", WallFollowerAgent),
    ("left-hand", WallFollowerAgent),
])
def test_create_agent_by_name(name, agent_type):
    assert isinstance(create_agent(name, seed=0), agent_type)


def test_every_registered_agent_can_be_created():
    for name in AGENTS:
        create_agent(name, seed=0)


def test_create_agent_passes_the_seed():
    assert create_agent("random", seed=5).seed == 5


def test_create_agent_unknown_name():
    with pytest.raises(KeyError):
        create_agent("does-not-exist")
