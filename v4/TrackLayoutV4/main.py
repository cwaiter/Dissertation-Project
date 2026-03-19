import cProfile
import math
import os
import yaml
import threading

from Classes.MCTS import MCTS
from track_layout_utilities import STRAIGHT, CURVE, JUNCTION, show_track


def main(config_yaml_path: str) -> None:
    """
    Run the Monte Carlo Tree Search (MCTS) track layout process.

    This function loads configuration parameters from a YAML file, initializes
    the MCTS engine with the specified piece counts and scoring parameters,
    executes the search for a given number of iterations, evaluates the best
    resulting track, and optionally writes profiling and Graphviz output files.

    The configuration file may define:

    - ``iterations`` (int): Number of MCTS iterations to perform
      (default: 10000).
    - ``profiler_file_name`` (str or None): Base name for the output
      ``.prof`` file. If provided, execution will be profiled using
      :mod:`cProfile`.
    - ``dot_file_name`` (str or None): Name of the Graphviz ``.dot`` file
      to export the search tree.
    - ``pieces`` (dict): Dictionary specifying counts for:
      
      - ``straights`` (int, default: 4)
      - ``curves`` (int, default: 4)
      - ``junctions`` (int, default: 0)

    - ``MCTS_values`` (dict): Optional overrides for MCTS scoring and
      exploration parameters, including:

      - ``c_val`` (float, default: ``math.sqrt(2)``)
      - ``c_min`` (float or None, default: ``None`` -> 25% of ``c_val``)
      - ``track_multiplier`` (int, default: 10)
      - ``branch_multiplier`` (int, default: 10)
      - ``loop_multiplier`` (int, default: 80)
      - ``partially_used_junction_multiplier`` (int, default: 5)
      - ``max_children_per_node`` (int, default: 10)

    If no valid track is found, a message is printed and the function
    returns early. Otherwise, the best track is evaluated and displayed
    using :func:`show_track`.

    :param config_yaml_path: Path to the YAML configuration file
        containing MCTS parameters and piece definitions.
    :type config_yaml_path: str
    :raises SystemExit: If the configuration file does not exist.
    :return: None
    """

    if not os.path.isfile(config_yaml_path):
        print(f"Config file not found at {config_yaml_path}. Please create it with the necessary parameters.")
        exit(1)

    with open(config_yaml_path, 'r') as f:
        config : dict = yaml.safe_load(f)

    iterations = config.get("iterations", 10000)
    profiler_file_name = config.get("profiler_file_name", None)
    dot_file_name = config.get("dot_file_name", None)
    pieces_config = config.get("pieces", {"straights": 4, "curves": 4, "junctions": 0})
    MCTS_config : dict = config.get("MCTS_values", {})
    c_max = MCTS_config.get("c_max", math.sqrt(2))
    c_min = MCTS_config.get("c_min", None)
    track_multiplier = MCTS_config.get("track_multiplier", 10)
    branch_multiplier = MCTS_config.get("branch_multiplier", 10)
    loop_multiplier = MCTS_config.get("loop_multiplier", 80)
    partially_used_junction_multiplier = MCTS_config.get("partially_used_junction_multiplier", 5)
    max_children_per_node = MCTS_config.get("max_children_per_node", 10)
    num_of_simulation_workers = MCTS_config.get("num_of_simulation_workers", 10)

    if profiler_file_name:
        profiler = cProfile.Profile()
        profiler.enable()
        
    pieces = pieces_config["straights"] * [STRAIGHT] + pieces_config["curves"] * [CURVE] + pieces_config["junctions"] * [JUNCTION]

    print("\nStarting MCTS with pieces: ")
    
    print(f"Straights: {pieces_config['straights']}, Curves: {pieces_config['curves']}, Junctions: {pieces_config['junctions']}\n")

    MCTS.build_values(pieces, 
                      c_max=c_max, 
                      c_min=c_min,
                      track_multiplier=track_multiplier, 
                      branch_multiplier=branch_multiplier, 
                      loop_multiplier=loop_multiplier, 
                      partially_used_junction_multiplier=partially_used_junction_multiplier, 
                      max_children_per_node=max_children_per_node,
                      num_of_simulation_workers=num_of_simulation_workers)
    
    best_track_node_path = MCTS.search(iterations)

    if len(best_track_node_path) == 0:
        print("No track found!")
        return

    print("\nTrack found with length:", len(best_track_node_path))
    print(f"{MCTS.root.count_states(include_root=False)} total states explored.")

    best_track = [node.piece for node in best_track_node_path if node.piece is not None]

    MCTS.evaluate_track(best_track, root_pieces=pieces, branchPoints=best_track_node_path[-1].branchPoints if best_track_node_path else [], verbose=True)

    just_pieces = []

    for piece in best_track:
        just_pieces.append(piece)

    if profiler_file_name:
        profiler.disable()
        prof_base_path = f'Profiling/Modified/'
        
        # Count existing .prof files and create numbered filename, so we don't overwrite
        prof_files = [f for f in os.listdir(prof_base_path) if f.endswith('.prof')]
        count = len(prof_files)
        prof_filename = f'{count+1}-{profiler_file_name}-{iterations}Iterations.prof'
        prof_path = os.path.join(prof_base_path, prof_filename)
        
        profiler.dump_stats(prof_path)

    if dot_file_name:
        def export_dot_file():
            print(f"\nExporting search tree to Graphviz .dot file: {dot_file_name}. This make take a moment for large trees...")
            chosen_path = best_track_node_path[-1].path if best_track_node_path else None
            MCTS.root.write_tree_to_dot(output_path=os.path.join("GraphViz/", dot_file_name), highlight_path=chosen_path)
        
        # Use a separate thread as the dot file export can be slow for large trees and we don't want to block the main thread which shows the track.
        # Keep it non-daemon so the process waits for SVG conversion to complete on exit.
        dot_thread = threading.Thread(target=export_dot_file)
        dot_thread.start()
    
    show_track(just_pieces)

if __name__ == "__main__":
    config_default_path = "Config/config.yaml"

    main(config_default_path)