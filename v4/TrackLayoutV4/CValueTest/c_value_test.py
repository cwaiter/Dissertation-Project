import datetime
import json
import os
from TrackLayoutV4.Classes.MCTS import MCTS
from TrackLayoutV4.track_layout_utilities import STRAIGHT, CURVE, JUNCTION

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

iterations = [5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000, 45000, 50000]

c_values = [0.001, 0.01, 0.1, 0.5, 1, 2, 5, 10]

def appendToFile(filename, c_val, iteration_num, track_length, num_pieces):
    # append result to hierarchical JSON: {number_of_pieces: x, results: {c_val: [{iterations: num, epochs: []}]}}
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    if os.path.exists(filename):
        with open(filename, 'r') as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {"number_of_pieces": num_pieces, "results": {}}
    else:
        data = {"number_of_pieces": num_pieces, "results": {}}

    results = data["results"]

    # Ensure C value key exists
    c_str = str(c_val)
    if c_str not in results:
        results[c_str] = []

    # Find or create iteration entry
    iteration_entry = None
    for entry in results[c_str]:
        if entry.get("iterations") == iteration_num:
            iteration_entry = entry
            break

    if iteration_entry is None:
        iteration_entry = {"iterations": iteration_num, "epochs": []}
        results[c_str].append(iteration_entry)

    # Append epoch result
    epoch_data = {
        "track_length": track_length
    }
    iteration_entry["epochs"].append(epoch_data)

    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

def c_value_test(pieces, epochs=10):
    filename = f"TrackLayoutV4/CValueTest/Results/{len(pieces)}Pieces-{datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")}.json"

    for C in c_values:
        for iteration_num in iterations: 
            for _ in range(epochs):
                MCTS.build_values(pieces, c_val=C)
                MCTS.search(iteration_num)
                best_track = MCTS.find_best_track()
                appendToFile(filename, C, iteration_num, len(best_track), len(pieces))

if __name__ == "__main__":
    for piece_set in pieces:
        c_value_test(piece_set, epochs=5)