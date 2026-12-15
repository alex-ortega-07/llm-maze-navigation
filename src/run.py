"""Entry point: runs an agent on the maze through the supervisor.

Usage:
    python src/run.py --width 10 --height 5
    python src/run.py --agent right-hand --width 10 --height 5
    python src/run.py --agent right-hand --width 10 --height 5 --seed 42
    python src/run.py --agent right-hand --width 20 --height 10 --fast
"""

import argparse

from agents import AGENTS, create_agent
from cli import build_maze_args, seed_type
from supervisor import MazeConnection, Supervisor


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an agent on the maze.")
    parser.add_argument("--agent", choices=AGENTS, default="random", help="agent to run (default: random)")
    parser.add_argument("--exe", default="maze.exe", help="path to the maze executable")
    parser.add_argument("-w", "--width", type=int, help="number of columns")
    parser.add_argument("--height", type=int, help="number of rows")
    parser.add_argument("--max-steps", type=int, default=500, help="stop the episode after this many actions")
    parser.add_argument("--seed", type=seed_type, help="maze and agent seed; the same seed and size give the same maze and the same random choices")
    parser.add_argument("--fast", action="store_true", help="generate the maze instantly and do not limit the agent to one step per frame")
    args = parser.parse_args()

    connection = MazeConnection(args.exe, build_maze_args(args.width, args.height, args.seed, args.fast))
    agent = create_agent(args.agent, args.seed)

    try:
        result = Supervisor(connection, agent, args.max_steps).run_episode()
        efficiency = f"{result.efficiency:.2f}" if result.efficiency is not None else "-"
        print(f"{agent}: reached_exit={result.reached_exit} steps={result.steps} invalid_actions={result.invalid_actions} "
              f"optimal_steps={result.optimal_steps} efficiency={efficiency}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
