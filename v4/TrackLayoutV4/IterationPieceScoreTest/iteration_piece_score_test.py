import datetime
import json
import os

from Classes.MCTS import MCTS
from Classes.MCTSNode import MCTSNode
from track_layout_utilities import CURVE, JUNCTION, STRAIGHT


twenty_two_pieces = pieces = 10 * [STRAIGHT] + 10 * [CURVE] + 2 * [JUNCTION]

eighteen_pieces = pieces = 8 * [STRAIGHT] + 8 * [CURVE] + 2 * [JUNCTION]

fourteen_pieces = pieces = 6 * [STRAIGHT] + 6 * [CURVE] + 2 * [JUNCTION]

ten_pieces = pieces = 4 * [STRAIGHT] + 4 * [CURVE] + 2 * [JUNCTION]

piece_sets = [twenty_two_pieces, eighteen_pieces, fourteen_pieces, ten_pieces]
iterations = [1000, 3000, 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000]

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


def iteration_piece_score_test(runs_per_config: int = 5) -> str:
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    filename = f"IterationPieceScoreTest/Results/IterationPieceScore-{timestamp}.json"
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
    output_file = iteration_piece_score_test(runs_per_config=5)
    print(f"Wrote score benchmark results to: {output_file}")