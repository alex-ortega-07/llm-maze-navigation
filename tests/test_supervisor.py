"""Tests for the supervisor's episode loop, using FakeMaze instead of maze.exe."""

import pytest

from agents.agent import Action
from helpers import U_MAZE_SOLUTION, ScriptedAgent, SpyAgent, u_shaped_maze
from supervisor import EpisodeResult, Supervisor, to_observation

UP, DOWN, LEFT, RIGHT = Action.UP, Action.DOWN, Action.LEFT, Action.RIGHT


def run(actions, max_steps=50):
    maze = u_shaped_maze()
    result = Supervisor(maze, ScriptedAgent(actions), max_steps=max_steps).run_episode()
    return result, maze


# --- Episode loop ---

def test_solved_episode():
    result, _ = run(U_MAZE_SOLUTION)
    assert result == EpisodeResult(reached_exit=True, steps=5, invalid_actions=0, optimal_steps=5)
    assert result.efficiency == 1.0


def test_sends_one_action_message_per_step():
    _, maze = run(U_MAZE_SOLUTION)
    assert maze.sent == [{"type": "action", "action": action.value} for action in U_MAZE_SOLUTION]


def test_stops_at_max_steps():
    # Going right and left forever never reaches the exit
    result, maze = run([RIGHT, LEFT] * 100, max_steps=10)
    assert not result.reached_exit
    assert result.steps == 10
    assert len(maze.sent) == 10


def test_invalid_actions_are_counted_as_steps():
    # Two moves up from the entrance hit the outer wall, then the agent solves the maze
    result, _ = run([UP, UP] + U_MAZE_SOLUTION)
    assert result.reached_exit
    assert result.invalid_actions == 2
    assert result.steps == 7
    assert result.efficiency == pytest.approx(7 / 5)


def test_invalid_actions_do_not_move_the_player():
    # DOWN from the entrance is blocked by the inner wall
    agent = SpyAgent([DOWN, RIGHT])
    Supervisor(u_shaped_maze(), agent, max_steps=2).run_episode()
    after_blocked = agent.updates[0][2]
    assert after_blocked["position"] == (0, 0)
    assert after_blocked["step"] == 1
    assert after_blocked["last_action_valid"] is False


# --- What the agent receives ---

def test_reset_is_called_once_per_episode():
    agent = SpyAgent(U_MAZE_SOLUTION)
    supervisor = Supervisor(u_shaped_maze(), agent)
    supervisor.run_episode()
    supervisor.connection = u_shaped_maze()
    supervisor.run_episode()
    assert agent.resets == 2


def test_agent_does_not_see_optimal_steps_or_done():
    agent = SpyAgent(U_MAZE_SOLUTION)
    Supervisor(u_shaped_maze(), agent).run_episode()
    for obs in agent.seen:
        assert "optimal_steps" not in obs
        assert "done" not in obs


def test_update_receives_each_transition():
    agent = SpyAgent(U_MAZE_SOLUTION)
    Supervisor(u_shaped_maze(), agent).run_episode()

    assert [action for _, action, _, _ in agent.updates] == U_MAZE_SOLUTION
    # Each next_obs is the obs of the following step
    for (_, _, next_obs, _), (obs, _, _, _) in zip(agent.updates, agent.updates[1:]):
        assert next_obs == obs
    # Only the last transition ends the episode
    assert [done for _, _, _, done in agent.updates] == [False] * 4 + [True]
    assert agent.updates[-1][2]["position"] == (1, 0)


# --- to_observation ---

def test_to_observation_converts_types():
    obs = to_observation({"type": "observation", "position": [1, 2], "valid_actions": ["up", "left"],
                          "step": 3, "done": False, "last_action_valid": True, "optimal_steps": 9})
    assert obs == {"position": (1, 2), "valid_actions": [UP, LEFT], "step": 3, "last_action_valid": True}


def test_to_observation_keeps_optional_fields():
    obs = to_observation({"type": "observation", "position": [0, 0], "valid_actions": [], "step": 0,
                          "done": False, "last_action_valid": True, "exit": [4, 5], "grid_size": [5, 6]})
    assert obs["exit"] == (4, 5)
    assert obs["grid_size"] == (5, 6)


def test_to_observation_rejects_other_messages():
    with pytest.raises(ValueError):
        to_observation({"type": "action", "action": "up"})


# --- EpisodeResult.efficiency ---

@pytest.mark.parametrize("result, expected", [
    (EpisodeResult(reached_exit=True, steps=10, optimal_steps=5), 2.0),
    (EpisodeResult(reached_exit=False, steps=10, optimal_steps=5), None),
    (EpisodeResult(reached_exit=True, steps=10, optimal_steps=None), None),
    (EpisodeResult(reached_exit=True, steps=10, optimal_steps=0), None),
])
def test_efficiency(result, expected):
    assert result.efficiency == expected
