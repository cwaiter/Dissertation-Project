import math
import random
from typing import Sequence
import networkx as nx
import time

from Classes.BranchPoint import BranchPoint
from Classes.Junction import Junction
from Classes.TrackPiece import TrackPiece
from Classes.MCTSNode import MCTSNode
from Classes.Workers.WorkerPool import WorkerPool

class MCTS:
    """Monte Carlo Tree Search orchestration and scoring utilities."""

    @staticmethod
    def get_c_for_level(level: int) -> float:
        """
        Returns a depth-scaled exploration constant.

        Exploration starts higher near the root and narrows as depth increases.

        :param level: Current node depth in the search tree.
        :type level: int
        :returns: Exploration constant for the given depth.
        :rtype: float
        """
        max_depth = max(1, len(MCTS.pieces))
        depth_progress = min(1.0, max(0.0, level / max_depth))
        return MCTS.c_max - (MCTS.c_max - MCTS.c_min) * depth_progress

    @staticmethod
    def build_values(pieces: list[str], c_max=10, c_min: float | None = None, track_multiplier=10, branch_multiplier=10, loop_multiplier=80, partial_junction_penalty=5, max_children_per_node: int | None = 10, num_of_simulation_workers=10) -> None:
        """
        Initialises the MCTS tree with the given pieces and parameters. This should be called before starting the search.

        :param pieces: List of track pieces to use in the MCTS search.
        :type pieces: list[str]
        :param c_max: Maximum exploration parameter for the UCB1 formula.
        :type c_max: float
        :param c_min: Minimum exploration parameter used near the root. If None, defaults to 25% of c_max.
        :type c_min: float | None
        :param track_multiplier: Multiplier for the track score.
        :type track_multiplier: int
        :param branch_multiplier: Multiplier for the branch score.
        :type branch_multiplier: int
        :param loop_multiplier: Multiplier for the loop score.
        :type loop_multiplier: int
        :param partial_junction_penalty: Penalty for partially used junctions.
        :type partial_junction_penalty: int
        :param max_children_per_node: Maximum number of child nodes for each MCTS node.
            If set to 0 or None, no child cap is applied.
        :type max_children_per_node: int | None
        :param num_of_simulation_workers: Number of simulation workers for the MCTS search.
        :type num_of_simulation_workers: int
        :returns: ``None``.
        :rtype: None
        """
        MCTS.c_max = c_max
        MCTS.c_min = c_min if c_min is not None else (c_max * 0.25)
        MCTS.track_multiplier = track_multiplier
        MCTS.branch_multiplier = branch_multiplier
        MCTS.loop_multiplier = loop_multiplier
        MCTS.partial_junction_penalty = partial_junction_penalty
        if max_children_per_node is None or max_children_per_node <= 0:
            MCTS.max_children_per_node = None
        else:
            MCTS.max_children_per_node = int(max_children_per_node)
        MCTS.num_of_simulation_workers = num_of_simulation_workers
        MCTS.root = MCTSNode(pieces, None)        
        MCTS.pieces = pieces
        MCTS.root.pieces_left = pieces.copy()
        print("Starting values: ")
        print(f"c_max: {MCTS.c_max}")
        print(f"c_min: {MCTS.c_min}")
        print(f"track_multiplier: {MCTS.track_multiplier}")
        print(f"branch_multiplier: {MCTS.branch_multiplier}")
        print(f"loop_multiplier: {MCTS.loop_multiplier}")
        print(f"partial_junction_penalty: {MCTS.partial_junction_penalty}")
        print(f"max_children_per_node: {MCTS.max_children_per_node}")
        print(f"num_of_simulation_workers: {MCTS.num_of_simulation_workers}\n")

    @staticmethod
    def search(iterations=10000) -> list[MCTSNode]:
        """
        WU-UCT Algorithm Pseudocode from the paper:
        Input: environment emulator E, root tree node sroot, maximum simulation step Tmax, maximum simulation
        depth dmax, number of expansion workers Nexp, and number of simulation workers Nsim
        Initialize: expansion worker pool expansion_worker, simulation worker pool simulation_worker, game-state buffer B, t ← 0, and
        tcomplete ← 0
        while tcomplete < Tmax do
            Selection Step:
            Traverse the tree top down from root node sroot following (4) until (i) its depth greater than dmax, (ii) it
            is a leaf node, or (iii) it is a node that has not been fully expanded and random() < 0.5
            
            Expansion/Simulation Step:
            if expansion is required then
                ¯s ← shallow copy of the current node
                Assign expansion task (t, ¯s) to pool expansion_worker // t is the task index
            else
                assign simulation task (t, s) to pool simulation_worker if episode not terminated
                Call incomplete update(s); if episode terminated, call complete update(t, s, 0.0)
            end if

            if expansion_worker fully occupied then
                Wait for a expansion task with return: (task index τ , game state s, reward r, terminal signal d, task
                index τ ); expand the tree according to s, τ , r, and d; assign simulation task (τ, s) to pool simulation_worker
                Call incomplete update(t, s)
            else continue
                if simulation_worker fully occupied then
                Wait for a simulation task with return: (task index τ , node s, cumulative reward ¯r)
                Call complete update(τ, s, ¯r); tcomplete ← tcomplete + 1
            else continue
            t ← t + 1
        end while

        :param iterations: Number of MCTS iterations to execute.
        :type iterations: int
        :returns: Path of nodes representing the best discovered track.
        :rtype: list[MCTSNode]
        """
        # Keep expansion synchronous, parallelize only simulation rollouts.
        num_simulation_workers = MCTS.num_of_simulation_workers
        max_pending_simulations = num_simulation_workers * 4
        simulation_worker = WorkerPool(num_simulation_workers, MCTS.simulation, "Simulation Workers", [MCTS.pieces, (MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier, MCTS.partial_junction_penalty)])

        completed_simulations = 0
        pending_simulations = 0
        pending_task_paths: dict[str, list[int]] = {}

        def merge_simulation_result(result: dict, pending_simulations: int, completed_simulations: int) -> tuple[int, int]:
            """Merge one finished rollout result back into the real tree.

            :param result: Worker result payload containing a rollout reward.
            :param pending_simulations: Number of currently queued simulations.
            :param completed_simulations: Number of completed simulations.
            :type result: dict
            :type pending_simulations: int
            :type completed_simulations: int
            :returns: Updated ``(pending_simulations, completed_simulations)`` counters.
            :rtype: tuple[int, int]
            """
            reward: float = result["result"]
            task_id: str = result["task_id"]
            path = pending_task_paths.pop(task_id, None)
            if path is None:
                pending_simulations -= 1
                completed_simulations += 1
                return pending_simulations, completed_simulations

            real_node = MCTS.root
            for index in path:
                real_node = real_node.children[index]
            real_node.complete_update(reward)
            completed_simulations += 1
            pending_simulations -= 1
            return pending_simulations, completed_simulations

        def enqueue_simulation(target_node: MCTSNode, task_id: str, pending_simulations: int, completed_simulations: int) -> tuple[int, int]:
            """Schedule a rollout task while honoring the pending-work cap.

            :param target_node: Node to simulate from.
            :param task_id: Identifier for correlating async results.
            :param pending_simulations: Number of currently queued simulations.
            :param completed_simulations: Number of completed simulations.
            :type target_node: MCTSNode
            :type task_id: str
            :type pending_simulations: int
            :type completed_simulations: int
            :returns: Updated ``(pending_simulations, completed_simulations)`` counters.
            :rtype: tuple[int, int]
            """
            while pending_simulations >= max_pending_simulations:
                pending_simulations, completed_simulations = merge_simulation_result(simulation_worker.get_result(), pending_simulations, completed_simulations)
            pending_task_paths[task_id] = target_node.path.copy()
            simulation_worker.add_task(target_node, task_id)
            target_node.incomplete_update()
            return pending_simulations + 1, completed_simulations
        
        start_time = time.time()

        for iteration in range(iterations):
            # Selection Step
            node = MCTS.selection(MCTS.root)

            if node is None:
                continue

            # Expansion/Simulation Step
            if not node.is_fully_expanded():
                expansion_result = MCTS.expansion(node)
                new_child_node: MCTSNode | None = expansion_result["child"]
                if new_child_node is not None:
                    pending_simulations, completed_simulations = enqueue_simulation(new_child_node, str(iteration), pending_simulations, completed_simulations)
                elif node.is_terminal_node():
                    node.complete_update(MCTS.evaluate_track(node.getTrackSoFar(), MCTS.pieces, (MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier, MCTS.partial_junction_penalty)))
                    completed_simulations += 1
            else:
                if not node.is_terminal_node():
                    pending_simulations, completed_simulations = enqueue_simulation(node, str(iteration), pending_simulations, completed_simulations)
                else:
                    node.complete_update(MCTS.evaluate_track(node.getTrackSoFar(), MCTS.pieces, (MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier, MCTS.partial_junction_penalty)))
                    completed_simulations += 1
            
            # Process completed simulations as they arrive
            while True:
                result = simulation_worker.try_get_result()
                if result is None:
                    break
                pending_simulations, completed_simulations = merge_simulation_result(result, pending_simulations, completed_simulations)

            if iteration % (iterations // 10) == 0:
                fraction_complete = (iteration / iterations)
                print(f"Iteration {iteration}/{iterations} ({fraction_complete * 100}%) complete. Completed simulations: {completed_simulations}")

        #Process any remaining simulation results
        print(f"Processing remaining simulations. Pending: {pending_simulations}")
        while pending_simulations > 0:
            results = simulation_worker.batch_get_results()
            for result in results:
                if result is None:
                    break
                pending_simulations, completed_simulations = merge_simulation_result(result, pending_simulations, completed_simulations)
            if pending_simulations % (iterations // 10) == 0 or pending_simulations < 10:
                print(f"Processing remaining simulations: {completed_simulations}/{completed_simulations + pending_simulations}")

        print(f"\nSearch complete. Total time: {time.time() - start_time:.2f}s")

        simulation_worker.shutdown()

        best_track_node_path = MCTS.find_best_track()
        return best_track_node_path
    
    @staticmethod
    def selection(node: MCTSNode) -> MCTSNode:
        """
        Selects the next node to explore in the MCTS tree.
        
        :param node: The current MCTSNode to start selection from.
        :type node: MCTSNode
        :returns: The selected MCTSNode for expansion or simulation.
        :rtype: MCTSNode
        """
        while not node.is_terminal_node() and node.is_fully_expanded():
            next_node = node.ucb_select()
            node = next_node
        return node

    @staticmethod
    def expansion(node: MCTSNode) -> dict:
        """
        Expands the given MCTSNode by creating a new child node.
        
        :param node: The MCTSNode to expand.
        :type node: MCTSNode
        :returns: Dictionary containing the parent node and an optional new child node.
        :rtype: dict
        """
        from track_layout_utilities import next_moves, JUNCTION
        
        if node.level == 2:
            pass

        if node.is_terminal_node():
            return {"parent": node, "child": None}

        current_track = []
        if node.piece is not None:
            current_track = node.getTrackSoFar() + [node.piece]

        if not node.untried_actions:
            if node.branchPoints is None:
                node.untried_actions = next_moves(None, node.pieces_left, current_track)
            else:
                seen_signatures: set[tuple] = set()
                candidate_actions = []
                for bps in node.branchPoints:
                    actions = next_moves(bps, node.pieces_left, current_track)
                    for action in actions:
                        sig = action.piece.get_piece_signature()
                        if sig in seen_signatures:
                            continue
                        seen_signatures.add(sig)
                        candidate_actions.append(action)

                if (
                    MCTS.max_children_per_node is not None
                    and len(candidate_actions) > MCTS.max_children_per_node
                ):
                    node.untried_actions = random.sample(candidate_actions, MCTS.max_children_per_node)
                else:
                    node.untried_actions = candidate_actions

        if MCTS.max_children_per_node is not None and len(node.children) >= MCTS.max_children_per_node:
            node.untried_actions = []
            return {"parent": node, "child": None}

        if not node.untried_actions:
            return {"parent": node, "child": None}

        action = node.untried_actions.pop(random.randrange(len(node.untried_actions)))

        new_move = action.piece
        updated_branchPoints = []
        if action.branchPoints:
            updated_branchPoints = action.branchPoints.copy()

        new_pieces = node.pieces_left.copy()
        if isinstance(new_move, Junction):
            new_pieces.remove(JUNCTION)
        else:
            new_pieces.remove(new_move.type)

        child = MCTSNode(new_pieces, new_move, updated_branchPoints, parent=node)
        node.children.append(child)
        child.path = node.path + [node.children.index(child)]

        return {"parent": node, "child": child}

    @staticmethod
    def simulation(node: MCTSNode, root_pieces: list[str] =None, config: tuple[float, float, float, float] =None, show: bool = False) -> float:
        """
        Simulates a random rollout from the given MCTSNode and returns the rollout reward.

        :param node: The MCTSNode to simulate from.
        :type node: MCTSNode
        :param root_pieces: The original list of pieces available at the root of the MCTS tree, used for scoring.
        :type root_pieces: list[str] | None
        :param config: The configuration parameters for the simulation.
        :type config: tuple[float, float, float, float] | None
        :param show: Whether to display the track during simulation.
        :type show: bool
        :returns: Rollout reward score.
        :rtype: float
        """
        from track_layout_utilities import show_track, next_moves, print_track, JUNCTION

        # enhance simulation policy
        track: list[TrackPiece | Junction] = node.getTrackSoFar()

        if (node.piece is None or node.branchPoints is None):
            return MCTS.evaluate_track(track, root_pieces, config)

        pieces_left = node.pieces_left.copy()
        branchPoints = node.branchPoints.copy()
        current_piece = node.piece
        
        track.append(current_piece)

        while len(pieces_left) > 0:

            # if there are no branching points break (its a leaf node)
            if branchPoints == []:
                # print("no more branching points!")
                break

            possible_moves: list[tuple[BranchPoint, TrackPiece | Junction, list[BranchPoint]]] = []
            
            for bp in branchPoints:
                for action in next_moves(bp, pieces_left, track):
                    possible_moves.append((bp, action.piece, action.branchPoints))

            # if there are no more possible moves then return
            if possible_moves == []:
                break

            # choose a random move from set of created moves
            (branchingPoint, chosen_move, new_branchPoints) = random.choice(possible_moves)

            # if more than half the moves are used start taking the move that minimises the distance between branch points
            if node.parent and len(pieces_left) <= (len(node.parent.pieces_left)/2):

                moves_with_scores: list[tuple[BranchPoint, float, tuple[BranchPoint, TrackPiece | Junction, list[BranchPoint]]]] = []

                for bp in branchPoints:
                    for moveBp, move, moveNewBps in possible_moves:
                        # if the move isn't branching off current branch point
                        if moveBp == bp:
                            continue

                        # calculate the manhatten distance from the ends created
                        for end in moveNewBps:
                            score = math.dist(bp.location, end.location)

                            if len(moves_with_scores) == 0:
                                moves_with_scores.append((bp, score, (moveBp, move, moveNewBps)))
                                continue

                            for i in range(len(moves_with_scores)):
                                # if the score is < than the score in the list insert it
                                if score < moves_with_scores[i][1]:
                                    moves_with_scores.insert(i, (bp, score, (moveBp, move, moveNewBps)))
                                    break

                if len(moves_with_scores) != 0:
                    # choose the move with the lowest score
                    lowest_scores: list[tuple[BranchPoint, TrackPiece | Junction, list[BranchPoint]]] = []
                    # the lowest score will be the score of the first element in the array
                    lowest_score = moves_with_scores[0][1]
                    # collect all the other moves with the lowest score
                    for bp, score, move in moves_with_scores:
                        if score > lowest_score:
                            break
                        lowest_scores.append(move)

                    branchingPoint, chosen_move, new_branchPoints = random.choice(lowest_scores)


                if show and len(moves_with_scores) != 0:
                    print("moves with scores: ")
                    for bp, score, (moveBp, move, moveNewBps) in moves_with_scores:
                        string = ""
                        string += str(bp) + ', ' + str(score) + ', '
                        if isinstance(move, TrackPiece):
                            string += str((moveBp, move, moveNewBps))
                        else:
                            string += '(' + str(moveBp) + ', '
                            string += str(move.type) + ' junction @ ' + str(move.location) + ' r: ' + str(move.rotation)
                            string += ' | ' + str(move.straight) + ',' + str(move.curve)
                        print(string)
                    print()

                    print("selected move: ")
                    print((branchingPoint, chosen_move, new_branchPoints))
                    print()

            # remove the chosen move type from the list of pieces and add it to the track
            if isinstance(chosen_move, Junction):
                pieces_left.remove(JUNCTION)
            else:
                pieces_left.remove(chosen_move.type)

            track.append(chosen_move)

            # remove the used branch point and add the newly created ones
            branchPoints.remove(branchingPoint)
            branchPoints += new_branchPoints

        if show:
            print_track(track)
            print()
            print("total pieces: ", len(root_pieces) if root_pieces else 0)
            print("pieces in track: ", len(track))
            print("tracks score: ", MCTS.evaluate_track(track, root_pieces, config, branchPoints))
            show_track(track)
        
        return MCTS.evaluate_track(track, root_pieces, config, branchPoints)
    
    @staticmethod
    def evaluate_track(track: Sequence[TrackPiece | Junction], root_pieces: list[str] = None, config: tuple[float, float, float, float] = None, branchPoints=None, verbose: bool = False) -> float:
        """
        Evaluates the quality of a given track based on various criteria.

        :param track: The list of track pieces and junctions forming the track.
        :type track: Sequence[TrackPiece | Junction]
        :param root_pieces: The original list of pieces available at the root of the MCTS tree, used for scoring.
        :type root_pieces: list[str] | None
        :param config: The configuration parameters for the evaluation.
        :type config: tuple[float, float, float, float] | None
        :param branchPoints: The list of branch points in the track.
        :type branchPoints: list[BranchPoint] | None
        :param verbose: Whether to display detailed evaluation information.
        :type verbose: bool
        :returns: The evaluated score of the track.
        :rtype: float
        """
        from track_layout_utilities import JUNCTION
        # each track is rated 0-100
        # 0 being a track with no pieces and 100 being the best track ever

        # points 0 - 50 are used for lack of branches (more connected tracks rank higher)
        # points 50 - 100 are for how many pieces a track uses

        score = 0

        total_pieces = len(root_pieces)

        # empty track has a score of 0
        if len(track) == 0:
            return score

        partially_used_junctions = 0

        def get_junction_connection_points(junction: Junction) -> list[tuple[float, float]]:
            """Return the three expected connection points for a junction piece."""
            from track_layout_utilities import SPLIT, STRAIGHT, CURVE

            if junction.type == SPLIT:
                return [junction.location, junction.straight.getEnd(), junction.curve.getEnd()]
            if junction.type == STRAIGHT:
                return [junction.location, junction.straight.getEnd(), junction.curve.location]
            if junction.type == CURVE:
                return [junction.location, junction.straight.location, junction.curve.getEnd()]
            return [junction.location, junction.straight.getEnd(), junction.curve.getEnd()]

        def get_piece_connection_points(piece: TrackPiece | Junction) -> set[tuple[float, float]]:
            """Return all endpoints where a piece can connect to another piece."""
            if isinstance(piece, Junction):
                return {
                    piece.straight.location,
                    piece.straight.getEnd(),
                    piece.curve.location,
                    piece.curve.getEnd(),
                }
            return {piece.location, piece.getEnd()}

        # Precompute how many pieces touch each endpoint so junction connectivity checks are O(1).
        endpoint_touch_counts: dict[tuple[float, float], int] = {}
        for piece in track:
            for point in get_piece_connection_points(piece):
                endpoint_touch_counts[point] = endpoint_touch_counts.get(point, 0) + 1

        trackPercentage = (len(track) / total_pieces)

        loop_lengths = 0
        total_length = 0
        junc_in_track = 0
        for piece in track:
            if isinstance(piece, Junction):
                junc_in_track += 1
                connected_points = sum(
                    1
                    for point in get_junction_connection_points(piece)
                    if endpoint_touch_counts.get(point, 0) > 1
                )
                if connected_points < 3:
                    partially_used_junctions += 1

        branchPercentage = 0
        if branchPoints != None:
            total_branches = 2 + junc_in_track
            # (inverse, less branches == higher score)
            branchPercentage = 1 - (len(branchPoints) / total_branches)

        # if the number of branchpoints is less than the amount of branchpoints in the track there must be a cycle
        if branchPoints is not None and len(branchPoints) < 2 + junc_in_track:
            edges = []
            edge_lengths: dict[tuple[tuple[float, float], tuple[float, float]], float] = {}

            def normalize_edge(a: tuple[float, float], b: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]]:
                return (a, b) if a <= b else (b, a)

            # build a graph of coordinates
            for piece in track:
                if isinstance(piece, TrackPiece):
                    edges.append((piece.location, piece.getEnd()))
                    segment_length = math.dist(piece.location, piece.getEnd())
                    total_length += segment_length
                    edge_lengths[normalize_edge(piece.location, piece.getEnd())] = segment_length
                else:
                    edges.append((piece.straight.location, piece.straight.getEnd()))
                    straight_length = math.dist(piece.straight.location, piece.straight.getEnd())
                    total_length += straight_length
                    edge_lengths[normalize_edge(piece.straight.location, piece.straight.getEnd())] = straight_length
                    edges.append((piece.curve.location, piece.curve.getEnd()))
                    curve_length = math.dist(piece.curve.location, piece.curve.getEnd())
                    total_length += curve_length
                    edge_lengths[normalize_edge(piece.curve.location, piece.curve.getEnd())] = curve_length

            # Convert to a NetworkX graph and compute edge cycle coverage.
            # In an undirected graph, an edge is part of at least one cycle iff it is not a bridge.
            if len(edges) >= 3:
                G = nx.Graph()
                G.add_edges_from(edges)
                bridge_edges = {normalize_edge(a, b) for a, b in nx.bridges(G)}
                loop_lengths = sum(length for edge, length in edge_lengths.items() if edge not in bridge_edges)

        loopPercentage = loop_lengths / max(1, total_length)
        
        if config:
            trackMultiplier, branchMultiplier, loopMultiplier, partiallyUsedJunctionMultiplier = config
        else:
            trackMultiplier = MCTS.track_multiplier
            branchMultiplier = MCTS.branch_multiplier
            loopMultiplier = MCTS.loop_multiplier
            partiallyUsedJunctionMultiplier = MCTS.partial_junction_penalty
        score += trackPercentage * trackMultiplier
        score += branchPercentage * branchMultiplier
        score += loopPercentage * loopMultiplier
        score -= partially_used_junctions * partiallyUsedJunctionMultiplier

        if verbose:
            branch_count = len(branchPoints) if branchPoints is not None else 0
            print()
            print("Metric                    | Score      | Details          ")
            print("--------------------------+------------+------------------")
            print(f"{'Track Score':<25} | {trackPercentage * trackMultiplier:>10.2f} | {f'{len(track)} / {total_pieces}':<16}")
            print(f"{'Branch Score':<25} | {branchPercentage * branchMultiplier:>10.2f} | {f'{branch_count} / {2 + junc_in_track}':<16}")
            print(f"{'Loop Score':<25} | {loopPercentage * loopMultiplier:>10.2f} | {f'{loop_lengths:.2f} / {max(1, total_length):.2f}':<16}")
            if junc_in_track > 0:
                print(f"{'Partial Junction Penalty':<25} | {-partially_used_junctions * partiallyUsedJunctionMultiplier:>10.2f} | {f'{partially_used_junctions} junctions':<16}")
            print("--------------------------+------------+------------------")
            print(f"{'Total Score':<25} | {score:>10.2f} | {'':<16}")

        return score
                
    @staticmethod
    def find_best_track() -> list[MCTSNode]:
        """
        Traverses the MCTS tree to find the best track while prioritizing depth
        (using all available pieces) and then tie-breaking by score.

        :returns: Path of nodes describing the best track found in the search tree.
        :rtype: list[MCTSNode]
        """
        # Prefer complete tracks (uses all pieces). If none exist, prefer deepest tracks.
        # Within a group, prioritize visit count before average value so one lucky rollout
        # does not dominate the final selection.
        best_node: MCTSNode | None = None

        target_depth = len(MCTS.pieces)
        complete_nodes: list[MCTSNode] = []
        incomplete_nodes: list[MCTSNode] = []

        agenda = [MCTS.root]
        while agenda:
            node = agenda.pop()
            agenda.extend(node.children)

            if node is MCTS.root:
                continue

            if target_depth >= 0 and node.level >= target_depth:
                complete_nodes.append(node)
            else:
                incomplete_nodes.append(node)

        if complete_nodes:
            best_node = max(
                complete_nodes,
                key=lambda n: (
                    MCTS.evaluate_track(n.getTrackSoFar(), MCTS.pieces, (MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier, MCTS.partial_junction_penalty)),
                    n.visits,
                ),
            )
        elif incomplete_nodes:
            deepest_level = max(node.level for node in incomplete_nodes)
            deepest_nodes = [node for node in incomplete_nodes if node.level == deepest_level]
            best_node = max(
                deepest_nodes,
                key=lambda n: (
                    MCTS.evaluate_track(n.getTrackSoFar(), MCTS.pieces, (MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier, MCTS.partial_junction_penalty)),
                    n.visits,
                ),
            )

        if best_node is None:
            return []

        path_nodes: list[MCTSNode] = []
        current = best_node
        while current.parent is not None:
            path_nodes.append(current)
            current = current.parent

        path_nodes.reverse()
        return path_nodes