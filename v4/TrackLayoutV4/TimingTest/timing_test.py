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

number_of_workers = [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20]

def appendToFile(filename, number_of_workers: int, iteration_num: int, elapsed_time: datetime.timedelta, num_pieces: int):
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
    num_workers_as_str = str(number_of_workers)
    if num_workers_as_str not in results:
        results[num_workers_as_str] = []

    # Find or create iteration entry
    iteration_entry = None
    for entry in results[num_workers_as_str]:
        if entry.get("iterations") == iteration_num:
            iteration_entry = entry
            break

    if iteration_entry is None:
        iteration_entry = {"iterations": iteration_num, "epochs": []}
        results[num_workers_as_str].append(iteration_entry)

    # Append epoch result
    epoch_data = {
        "elapsed_time": elapsed_time.total_seconds()
    }
    iteration_entry["epochs"].append(epoch_data)

    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

def timing_test(pieces, epochs=10):
    filename = f"TrackLayoutV4/TimingTest/Results/{len(pieces)}Pieces-{datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")}.json"

    for num_workers in number_of_workers:
        for iteration_num in iterations: 
            for _ in range(epochs):
                MCTS.build_values(pieces, num_of_simulation_workers=num_workers)
                start_time = datetime.datetime.now()
                MCTS.search(iteration_num)
                end_time = datetime.datetime.now()
                elapsed_time = end_time - start_time
                appendToFile(filename, num_workers, iteration_num, elapsed_time, len(pieces))

if __name__ == "__main__":
    for piece_set in pieces:
        timing_test(piece_set, epochs=5)