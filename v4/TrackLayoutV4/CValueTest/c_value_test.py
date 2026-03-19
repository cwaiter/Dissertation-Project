import datetime
import json
import os
from Classes.MCTS import MCTS
from Classes.MCTSNode import MCTSNode
from track_layout_utilities import STRAIGHT, CURVE, JUNCTION

# run track generator for x amount of times, collect results and output them to a file

twenty_pieces = [
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    JUNCTION,
    JUNCTION,
    JUNCTION,
    JUNCTION,
]

fifteen_pieces = [
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    JUNCTION,
    JUNCTION,
    JUNCTION,
]

ten_pieces = [
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    JUNCTION,
    JUNCTION,
]

five_pieces = [
    STRAIGHT,
    STRAIGHT,
    CURVE,
    CURVE,
    JUNCTION,
]

pieces = [twenty_pieces, fifteen_pieces, ten_pieces, five_pieces]

static_iterations = 20000

c_values = [0.001, 0.01, 0.1, 0.5, 1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20]

def appendToFile(filename, c_min, c_max, track_score, num_pieces, iteration_num):
    # append result to hierarchical JSON:
    # {number_of_pieces: x, iterations: n, results: [{c_min: x, c_max: y, epochs: [{track_score: z}]}]}
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    if os.path.exists(filename):
        with open(filename, 'r') as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {"number_of_pieces": num_pieces, "iterations": iteration_num, "results": []}
    else:
        data = {"number_of_pieces": num_pieces, "iterations": iteration_num, "results": []}

    if "iterations" not in data:
        data["iterations"] = iteration_num
    if "results" not in data or not isinstance(data["results"], list):
        data["results"] = []

    results = data["results"]

    # Find or create c_min/c_max entry
    result_entry = None
    for entry in results:
        if entry.get("c_min") == c_min and entry.get("c_max") == c_max:
            result_entry = entry
            break

    if result_entry is None:
        result_entry = {"c_min": c_min, "c_max": c_max, "epochs": []}
        results.append(result_entry)

    # Append epoch result
    epoch_data = {
        "track_score": track_score
    }
    result_entry["epochs"].append(epoch_data)

    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

def best_track_score(best_track_path: list[MCTSNode], root_pieces: list[str]) -> float:
    track = [node.piece for node in best_track_path if node.piece is not None]
    branch_points = best_track_path[-1].branchPoints if best_track_path else None
    return MCTS.evaluate_track(track, root_pieces=root_pieces, branchPoints=branch_points)


def c_value_test(pieces, epochs=10):
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
    filename = f"CValueTest/Results/{len(pieces)}Pieces-{timestamp}.json"

    for c_max in c_values:
        for c_min in c_values:
            if c_min >= c_max:
                continue
            for _ in range(epochs):
                MCTS.build_values(pieces, c_max=c_max, c_min=c_min)
                MCTS.search(static_iterations)
                best_track = MCTS.find_best_track()
                track_score = best_track_score(best_track, pieces)
                appendToFile(filename, c_min, c_max, track_score, len(pieces), static_iterations)

if __name__ == "__main__":
    for piece_set in pieces:
        c_value_test(piece_set, epochs=5)