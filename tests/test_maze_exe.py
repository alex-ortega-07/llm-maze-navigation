"""Tests for the real environment: the JSON Lines protocol of `maze.exe --agent`.

They start maze.exe (a window opens for a moment), so they use small mazes and --fast.
If maze.exe has not been built (`mingw32-make`), they are skipped.
"""

import json
from pathlib import Path

import pytest

from agents.agent import Action
from agents.wall_follower_agent import WallFollowerAgent
from supervisor import MazeConnection, Supervisor

MAZE_EXE = Path(__file__).resolve().parent.parent / "maze.exe"

pytestmark = pytest.mark.skipif(not MAZE_EXE.exists(), reason="maze.exe not built (run mingw32-make)")


class RecordingConnection:
    """Wraps a connection and keeps every message received from it."""

    def __init__(self, connection) -> None:
        self.connection = connection
        self.received: list[dict] = []

    def send(self, message: dict) -> None:
        self.connection.send(message)

    def receive(self) -> dict:
        message = self.connection.receive()
        self.received.append(message)
        return message

    def close(self) -> None:
        self.connection.close()


@pytest.fixture
def open_maze():
    """Starts maze.exe with the given arguments; every process is closed at the end of the test."""
    connections = []

    def _open(*args: str) -> MazeConnection:
        connection = MazeConnection(str(MAZE_EXE), list(args))
        connections.append(connection)
        return connection

    yield _open

    for connection in connections:
        connection.close()


def play(open_maze, hand: str, *args: str) -> tuple:
    """Plays one episode with a wall follower and returns (result, messages received)."""
    connection = RecordingConnection(open_maze(*args))
    result = Supervisor(connection, WallFollowerAgent(hand), max_steps=10_000).run_episode()
    return result, connection.received


def send_raw(connection: MazeConnection, line: str) -> dict:
    """Sends a line exactly as given (possibly not valid JSON) and returns the reply."""
    connection.process.stdin.write(line + "\n")
    connection.process.stdin.flush()
    return connection.receive()


# --- Protocol ---

def test_first_observation(open_maze):
    message = open_maze("-w", "8", "-h", "5", "--seed", "1", "--fast").receive()

    assert message["type"] == "observation"
    row, col = message["position"]
    assert 0 <= row < 5 and 0 <= col < 8
    assert message["valid_actions"]
    assert set(message["valid_actions"]) <= {action.value for action in Action}
    assert message["step"] == 0
    assert message["done"] is False
    assert message["last_action_valid"] is True
    assert message["optimal_steps"] > 0


def test_action_blocked_by_a_wall(open_maze):
    connection = open_maze("-w", "8", "-h", "5", "--seed", "1", "--fast")
    first = connection.receive()
    blocked = [action.value for action in Action if action.value not in first["valid_actions"]]
    assert blocked, "the entrance is on the border, so at least one move must be blocked"

    connection.send({"type": "action", "action": blocked[0]})
    reply = connection.receive()

    assert reply["position"] == first["position"]
    assert reply["step"] == 1
    assert reply["last_action_valid"] is False


def test_valid_action_moves_the_player(open_maze):
    connection = open_maze("-w", "8", "-h", "5", "--seed", "1", "--fast")
    first = connection.receive()

    connection.send({"type": "action", "action": first["valid_actions"][0]})
    reply = connection.receive()

    assert reply["position"] != first["position"]
    assert reply["step"] == 1
    assert reply["last_action_valid"] is True


@pytest.mark.parametrize("line", [
    json.dumps({"type": "action", "action": "jump"}),  # unknown action
    json.dumps({"type": "hello"}),                     # unknown message type
    "this is not json",                                # malformed
])
def test_bad_messages_are_invalid_actions(open_maze, line):
    connection = open_maze("-w", "8", "-h", "5", "--seed", "1", "--fast")
    first = connection.receive()

    reply = send_raw(connection, line)

    assert reply["position"] == first["position"]
    assert reply["step"] == 1
    assert reply["last_action_valid"] is False


def test_exits_when_stdin_is_closed(open_maze):
    connection = open_maze("-w", "8", "-h", "5", "--seed", "1", "--fast")
    connection.receive()

    connection.process.stdin.close()

    assert connection.process.wait(timeout=5) is not None


# --- Seeds ---

def test_same_seed_same_maze(open_maze):
    _, first = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "42", "--fast")
    _, second = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "42", "--fast")
    assert first == second


def test_different_seeds_different_mazes(open_maze):
    _, first = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "1", "--fast")
    _, second = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "2", "--fast")
    assert first != second


def test_fast_mode_does_not_change_the_maze(open_maze):
    _, normal = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "42")
    _, fast = play(open_maze, "right", "-w", "8", "-h", "5", "--seed", "42", "--fast")
    assert normal == fast


# --- Shortest path and perfect mazes ---

def loop_erased_length(positions: list[tuple[int, int]]) -> int:
    """Length of the path left after removing every dead end the agent walked into and back out of.

    In a perfect maze (no cycles) this is the only path from the entrance to the exit.
    """
    path: list[tuple[int, int]] = []
    for position in positions:
        if position in path:
            del path[path.index(position) + 1:]
        else:
            path.append(position)
    return len(path) - 1


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("size", [("8", "5"), ("15", "10")])
def test_optimal_steps_is_the_shortest_path(open_maze, seed, size):
    width, height = size
    result, messages = play(open_maze, "right", "-w", width, "-h", height, "--seed", str(seed), "--fast")

    assert result.reached_exit
    positions = [tuple(message["position"]) for message in messages]
    assert loop_erased_length(positions) == result.optimal_steps


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("hand", ["right", "left"])
def test_wall_followers_always_reach_the_exit(open_maze, seed, hand):
    width, height = 8, 5
    result, _ = play(open_maze, hand, "-w", str(width), "-h", str(height), "--seed", str(seed), "--fast")

    assert result.reached_exit
    assert result.invalid_actions == 0
    # In a perfect maze a wall follower walks each passage at most twice (there and back)
    assert result.steps <= 2 * (width * height - 1)
