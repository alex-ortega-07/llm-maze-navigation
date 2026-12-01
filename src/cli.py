"""Command-line helpers shared by run.py and experiment.py."""

import argparse

MAX_SEED = 2**32 - 1  # maze.exe stores the seed in an unsigned int


def seed_type(text: str) -> int:
    """argparse type: an integer between 0 and MAX_SEED, checked here so errors appear before maze.exe starts."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not an integer")

    if not 0 <= value <= MAX_SEED:
        raise argparse.ArgumentTypeError(f"must be between 0 and {MAX_SEED}")

    return value


def build_maze_args(width: int | None, height: int | None, seed: int | None, fast: bool) -> list[str]:
    """Builds the command-line arguments for maze.exe (besides --agent, which MazeConnection adds)."""
    maze_args = []

    if width is not None:
        maze_args += ["--width", str(width)]
    if height is not None:
        maze_args += ["--height", str(height)]
    if seed is not None:
        maze_args += ["--seed", str(seed)]
    if fast:
        maze_args.append("--fast")

    return maze_args
