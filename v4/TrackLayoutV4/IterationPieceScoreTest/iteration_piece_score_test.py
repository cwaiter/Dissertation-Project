import datetime
import json
import os

from Classes.MCTS import MCTS
from Classes.MCTSNode import MCTSNode
from track_layout_utilities import CURVE, JUNCTION, STRAIGHT

MCTS_C_MAX = 15
MCTS_C_MIN = 0.05
MCTS_TRACK_MULTIPLIER = 15
MCTS_BRANCH_MULTIPLIER = 5
MCTS_LOOP_MULTIPLIER = 80
MCTS_PARTIAL_JUNCTION_PENALTY = 10
MCTS_MAX_CHILDREN_PER_NODE = None
MCTS_NUM_OF_SIMULATION_WORKERS = 4


def best_track_score(best_track_path: list[MCTSNode], root_pieces: list[str]) -> float:
    track = [node.piece for node in best_track_path if node.piece is not None]
    branch_points = best_track_path[-1].branchPoints if best_track_path else None
    return MCTS.evaluate_track(track, root_pieces=root_pieces, branchPoints=branch_points)


def write_results(
    filename: str,
    runs_per_config: int,
    results: list[dict],
    completed_configs: int,
    total_configs: int,
) -> None:
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    data = {
        "runs_per_config": runs_per_config,
        "progress": {
            "completed_configs": completed_configs,
            "total_configs": total_configs,
        },
        "results": results,
    }
    with open(filename, "w") as file:
        json.dump(data, file, indent=2)


def iteration_piece_score_test(piece_sets: list[list[str]], iterations: list[int], name: str, runs_per_config: int = 5) -> str:
    filename = f"IterationPieceScoreTest/Results/{name}.json"
    results: list[dict] = []
    total_configs = len(piece_sets) * len(iterations)
    completed_configs = 0

    # Initialize file immediately so long runs always have a checkpoint.
    write_results(filename, runs_per_config, results, completed_configs, total_configs)

    for pieces in piece_sets:
        for iteration_num in iterations:
            result_entry = {
                "number_of_pieces": len(pieces),
                "iterations": iteration_num,
                "scores": [],
                "average_score": 0.0,
            }
            results.append(result_entry)

            for _ in range(runs_per_config):
                MCTS.build_values(
                    pieces,
                    c_max=MCTS_C_MAX,
                    c_min=MCTS_C_MIN,
                    track_multiplier=MCTS_TRACK_MULTIPLIER,
                    branch_multiplier=MCTS_BRANCH_MULTIPLIER,
                    loop_multiplier=MCTS_LOOP_MULTIPLIER,
                    partial_junction_penalty=MCTS_PARTIAL_JUNCTION_PENALTY,
                    max_children_per_node=MCTS_MAX_CHILDREN_PER_NODE,
                    num_of_simulation_workers=MCTS_NUM_OF_SIMULATION_WORKERS,
                )
                MCTS.search(iteration_num)
                best_track = MCTS.find_best_track()
                score = best_track_score(best_track, pieces)
                result_entry["scores"].append(score)
                result_entry["average_score"] = sum(result_entry["scores"]) / len(result_entry["scores"])
                write_results(filename, runs_per_config, results, completed_configs, total_configs)

            completed_configs += 1
            write_results(filename, runs_per_config, results, completed_configs, total_configs)

    return filename


if __name__ == "__main__":
    # twenty_pieces = 10 * [STRAIGHT] + 10 * [CURVE]

    # sixteen_pieces = 8 * [STRAIGHT] + 8 * [CURVE]

    # twelve_pieces = 6 * [STRAIGHT] + 6 * [CURVE] 

    # piece_sets = [twenty_pieces, sixteen_pieces, twelve_pieces]

    # iterations = [1600, 3200, 4800, 6400, 8000, 9600, 11200, 12800, 14400, 16000]

    # output_file = iteration_piece_score_test(piece_sets, iterations, "no-junctions", runs_per_config=10)

    twenty_pieces = 8 * [STRAIGHT] + 8 * [CURVE] + 4 * [JUNCTION]

    sixteen_pieces = 6 * [STRAIGHT] + 6 * [CURVE] + 4 * [JUNCTION]

    twelve_pieces = 4 * [STRAIGHT] + 4 * [CURVE]  + 4 * [JUNCTION]

    piece_sets = [twenty_pieces, sixteen_pieces, twelve_pieces]

    iterations = [1000, 2500, 5000, 7500, 10000, 15000, 20000, 30000, 40000, 50000]

    output_file = iteration_piece_score_test(piece_sets, iterations, "with-junctions", runs_per_config=10)