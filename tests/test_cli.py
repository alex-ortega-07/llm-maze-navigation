"""Tests for the command-line helpers shared by run.py and experiment.py."""

import argparse

import pytest

from cli import MAX_SEED, build_maze_args, seed_type


@pytest.mark.parametrize("text, expected", [("0", 0), ("42", 42), (str(MAX_SEED), MAX_SEED)])
def test_seed_type_accepts_valid_seeds(text, expected):
    assert seed_type(text) == expected


@pytest.mark.parametrize("text", ["-1", str(MAX_SEED + 1), "abc", "1.5", ""])
def test_seed_type_rejects_invalid_seeds(text):
    with pytest.raises(argparse.ArgumentTypeError):
        seed_type(text)


def test_build_maze_args_empty():
    assert build_maze_args(None, None, None, False) == []


def test_build_maze_args_all_options():
    assert build_maze_args(20, 10, 42, True) == ["--width", "20", "--height", "10", "--seed", "42", "--fast"]


def test_build_maze_args_keeps_seed_zero():
    # 0 is a valid seed: it must not be dropped as if it were "no seed"
    assert build_maze_args(None, None, 0, False) == ["--seed", "0"]
