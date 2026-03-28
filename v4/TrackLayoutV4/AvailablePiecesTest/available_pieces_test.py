import datetime
import json
import os
from Classes.MCTS import MCTS
from track_layout_utilities import JUNCTION, STRAIGHT, CURVE

MCTS_ITERATIONS = 20000
MCTS_C_MAX = 15
MCTS_C_MIN = 0.05
MCTS_TRACK_MULTIPLIER = 15
MCTS_BRANCH_MULTIPLIER = 5
MCTS_LOOP_MULTIPLIER = 80
MCTS_PARTIAL_JUNCTION_PENALTY = 10
MCTS_MAX_CHILDREN_PER_NODE = None
MCTS_NUMBER_OF_SIMULATION_WORKERS = 4

MAX_PIECES = 10

def append_to_file(filename, num_straights, num_curves, score, num_junctions=0):
    """Store per-combination scores in a heatmap-friendly structure."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    try:
        with open(filename, 'r') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {"results": {}}

    key = f"{num_straights}_{num_curves}"
    if key not in data["results"]:
        data["results"][key] = {
            "straights": num_straights,
            "curves": num_curves,
            "epochs": [],
            "avg_score": 0.0,
        }
        # Add junctions field only if junctions are present
        if num_junctions > 0:
            data["results"][key]["junctions"] = num_junctions

    entry = data["results"][key]
    entry["epochs"].append(score)
    entry["avg_score"] = sum(entry["epochs"]) / len(entry["epochs"])

    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

def available_pieces_test(epochs=5):
    filename = f"AvailablePiecesTest/Results/heatmap_data-{datetime.datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.json"

    for straights in range(1, MAX_PIECES + 1):
        for curves in range(1, MAX_PIECES + 1): 
            pieces = [STRAIGHT] * straights + [CURVE] * curves + 4 * [JUNCTION]
            print(f"Testing {straights} straights and {curves} curves...")
            for i in range(epochs):
                print(f"  Epoch {i+1}/{epochs}")
                MCTS.build_values(
                    pieces,
                    c_max=MCTS_C_MAX,
                    c_min=MCTS_C_MIN,
                    track_multiplier=MCTS_TRACK_MULTIPLIER,
                    branch_multiplier=MCTS_BRANCH_MULTIPLIER,
                    loop_multiplier=MCTS_LOOP_MULTIPLIER,
                    partial_junction_penalty=MCTS_PARTIAL_JUNCTION_PENALTY,
                    max_children_per_node=MCTS_MAX_CHILDREN_PER_NODE,
                    num_of_simulation_workers=MCTS_NUMBER_OF_SIMULATION_WORKERS,
                )
                best_track_node_path = MCTS.search(MCTS_ITERATIONS)
                best_track = [node.piece for node in best_track_node_path if node.piece is not None]
                best_leaf = best_track_node_path[-1] if best_track_node_path else MCTS.root
                best_score = MCTS.evaluate_track(
                    best_track,
                    pieces,
                    branchPoints=best_leaf.branchPoints,
                )
                num_junctions = pieces.count(JUNCTION)
                append_to_file(filename, straights, curves, best_score, num_junctions)

if __name__ == "__main__":
    available_pieces_test(epochs=5)