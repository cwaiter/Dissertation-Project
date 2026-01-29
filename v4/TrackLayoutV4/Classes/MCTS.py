from collections import defaultdict
import math
from platform import node
import random
from typing import Sequence
import networkx as nx
from multiprocessing import Queue
import time

from TrackLayoutV4.Classes.BranchPoint import BranchPoint
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.SimulationWorker import SimulationWorker
from TrackLayoutV4.Classes.Workers.ExpansionWorker import ExpansionWorker
from TrackLayoutV4.Classes.Workers.WorkerPool import WorkerPool

class MCTS:
    PROCESS_COUNT = 2
    Cval=math.sqrt(2)
    track_multiplier=49
    branch_multiplier=30
    loop_multiplier=21
    root: MCTSNode
    pieces: list[str]
    max_length: float = 0
    best_track: list[MCTSNode] = []
    finished_tracks: list[list[TrackPiece | Junction]] = []
    in_flight_simulations: dict[str, MCTSNode] = {}

    @staticmethod
    def build_values(pieces: list[str], Cval=2, track_multiplier=39, branch_multiplier=31, loop_multiplier=30) -> None:
        MCTS.Cval = Cval
        MCTS.track_multiplier = track_multiplier
        MCTS.branch_multiplier = branch_multiplier
        MCTS.loop_multiplier = loop_multiplier
        MCTS.root = MCTSNode(pieces, None)        
        MCTS.pieces = pieces
        MCTS.root.pieces_left = pieces.copy()

    @staticmethod
    def search(iterations=2000) -> None:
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
        """
        # Create worker pools with multiple workers
        num_expansion_workers = 2
        num_simulation_workers = 5
        
        expansion_worker = WorkerPool(ExpansionWorker, num_expansion_workers, MCTS.expansion, None)
        simulation_worker = WorkerPool(SimulationWorker, num_simulation_workers, MCTS.simulation, [MCTS.pieces, (MCTS.Cval, MCTS.track_multiplier, MCTS.branch_multiplier, MCTS.loop_multiplier), False])

        completed_simulations = 0
        pending_simulations = 0
        expansion_nodes_map = {}

        start_time = time.time()

        for iteration in range(iterations):
            # Selection Step
            node = MCTS.selection(MCTS.root)

            if node is None:
                continue

            # Expansion/Simulation Step
            if not node.is_fully_expanded():
                expansion_nodes_map[str(iteration)] = node.path
                expansion_worker.add_task(node, str(iteration))
            else:
                if not node.is_terminal_node():
                    simulation_worker.add_task(node, str(iteration))
                    node.incomplete_update()
                    pending_simulations += 1
                else:
                    node.complete_update(0.0)
                    completed_simulations += 1

            if expansion_worker.occupied:
                result = expansion_worker.get_result()
                expansion_result = result["result"]
                returned_task_id = result["task_id"]

                new_child_node: MCTSNode = expansion_result["child"]
                if new_child_node is None:
                    continue

                expanded_parent: MCTSNode = expansion_result["parent"]

                # Find the real parent using the stored path
                real_parent = MCTS.root
                parent_path = expansion_nodes_map.pop(returned_task_id)
                for index in parent_path:
                    real_parent = real_parent.children[index]

                # Sync the parent's state
                real_parent.untried_actions = expanded_parent.untried_actions
                real_parent.children.append(new_child_node)
                new_child_node.parent = real_parent
                new_child_node.path = real_parent.path + [len(real_parent.children) - 1]

                # Add simulation task for the newly expanded node
                simulation_worker.add_task(new_child_node, returned_task_id)
                new_child_node.incomplete_update()
                pending_simulations += 1

            # Process completed simulations without blocking
            while True:
                result = simulation_worker.try_get_result()
                if result is None:
                    break
                simulated_node: MCTSNode = result["result"]
                real_node = MCTS.root
                for index in simulated_node.path:
                    real_node = real_node.children[index]
                real_node.complete_update(simulated_node.reward)
                completed_simulations += 1
                pending_simulations -= 1

            if iteration % (iterations // 10) == 0:
                current_time = time.time()
                elapsed_time = current_time - start_time
                fraction_complete = (iteration / iterations)
                time_left = (elapsed_time / fraction_complete) - elapsed_time if fraction_complete > 0 else 0
                print(f"Iteration {iteration}/{iterations} ({fraction_complete * 100}%) complete. Est time remaining: {time_left:.0f}s. Completed simulations: {completed_simulations}")

        #Process any remaining simulation results
        print(f"Processing remaining simulations. Pending: {pending_simulations}")
        while pending_simulations > 0:
            result = simulation_worker.get_result()
            simulated_node: MCTSNode = result["result"]
            real_node = MCTS.root
            for index in simulated_node.path:
                real_node = real_node.children[index]
            real_node.complete_update(simulated_node.reward)
            completed_simulations += 1
            pending_simulations -= 1
            if pending_simulations % (iterations // 10) == 0 or pending_simulations < 10:
                print(f"Processing remaining simulations: {completed_simulations}/{completed_simulations + pending_simulations}")

        print("Search complete. Root rewards and visits:")
        print(f"Rewards: {MCTS.root.reward}, Visits: {MCTS.root.visits}")
        MCTS.root.write_tree_to_json()
        expansion_worker.shutdown()
        simulation_worker.shutdown()

    # The last implementation of this was wrong. Having children does not mean fully expanded. 
    # The selection must stop only at terminal or not fully expanded nodes, not just when children exist.
    @staticmethod
    def selection(node: MCTSNode) -> MCTSNode:
        while not node.is_terminal_node() and node.is_fully_expanded():
            next_node = node.ucb_select()
            node = next_node
        return node

    @staticmethod
    def expansion(node: MCTSNode) -> dict:
        from TrackLayoutV4.track_layout_v4 import next_moves, JUNCTION
        
        if node.is_terminal_node():
            return {"parent": node, "child": None}

        current_track = []
        if node.piece is not None:
            current_track = node.getTrackSoFar() + [node.piece]

        if not node.untried_actions:
            if node.branchPoints is None:
                node.untried_actions = next_moves(None, node.pieces_left, current_track)
            else:
                for bps in node.branchPoints:
                    node.untried_actions += next_moves(bps, node.pieces_left, current_track)

        action = node.untried_actions.pop()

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
    def simulation(node: MCTSNode, root_pieces: list[str] =None, config: tuple[float, float, float, float] =None, show: bool = False) -> MCTSNode:
        from TrackLayoutV4.track_layout_v4 import show_track, next_moves, print_track, JUNCTION

        #Update the unobserved visits, as in the WU-UCT paper
        node.unobservedVisits += 1

        #print("simulate")

        # enhance simulation policy
        track: list[TrackPiece | Junction] = node.getTrackSoFar()

        if (node.piece is None or node.branchPoints is None):
            node.reward += MCTS.evaluate_track(track, root_pieces, config)
            return node

        pieces_left = node.pieces_left.copy()
        branchPoints = node.branchPoints.copy()
        current_piece = node.piece
        
        track.append(current_piece)

        # print("start sim")
        # print(pieces_left)

        while len(pieces_left) > 0:

            # if there are no branching points break (its a leaf node)
            if branchPoints == []:
                # print("no more branching points!")
                break
            # possible_moves = [(branching_point, new_move, new_branchPoints)]
            possible_moves: list[tuple[BranchPoint, TrackPiece | Junction, list[BranchPoint]]] = []
            # print("start piece generation using bp ------------------------------------------------")
            for bp in branchPoints:
                # print("for branching point: ", bp)
                for action in next_moves(bp, pieces_left, track):
                    # print(move)
                    # print(bps)
                    possible_moves.append((bp, action.piece, action.branchPoints))
                # print()

            # print("end of piece generation ----------------------------------------------\n")

            # if there are no more possible moves then return
            if possible_moves == []:
                # print("no more possible moves!")
                break

            # choose a random move from set of created moves
            (branchingPoint, chosen_move, new_branchPoints) = random.choice(possible_moves)

            # some calculations 
            # for i in range(len(possible_moves)):
            #     print("move: ")
            #     print(possible_moves[i])
            #     print("every other move")
            #     for bp, move, newbp in possible_moves[0:i] + possible_moves[i+1:len(possible_moves)]:
            #         print(move)
            #     print()

            # if more than half the moves are used start taking the move that minimises the distance between branch points
            if len(pieces_left) <= (len(node.parent.pieces_left)/2):

                moves_with_scores: list[tuple[BranchPoint, float, tuple[BranchPoint, TrackPiece | Junction, list[BranchPoint]]]] = []

                for bp in branchPoints:
                    # print("branchpoint: ")
                    # print(bp)
                    # print("possible moves: ")
                    for moveBp, move, moveNewBps in possible_moves:
                        # if the move isn't branching off current branch point
                        if moveBp != bp:

                            # calculate the manhatten distance from the ends created
                            for end in moveNewBps:
                                score = math.dist(bp.location, end.location)

                                if len(moves_with_scores) == 0:
                                    moves_with_scores.append((bp, score, (moveBp, move, moveNewBps)))
                                else:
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

                
                

            # print("chosen: ")
            # print("branchPoint: ", branchingPoint)
            # print(chosen_move)
            # print("new branchpoints: ", new_branchPoints)

            # remove the chosen move type from the list of pieces and add it to the track
            if isinstance(chosen_move, Junction):
                pieces_left.remove(JUNCTION)
            else:
                pieces_left.remove(chosen_move.type)

            track.append(chosen_move)

            # remove the used branch point and add the newly created ones
            branchPoints.remove(branchingPoint)
            branchPoints += new_branchPoints
            # print("new number of branchpoints: ", len(branchPoints))
            # print("pieces left: ", pieces_left, "\n")

        if show:
            print_track(track)
            print()
            print("total pieces: ", len(root_pieces) if root_pieces else 0)
            print("pieces in track: ", len(track))
            print("tracks score: ", MCTS.evaluate_track(track, root_pieces, config, branchPoints))
            show_track(track)
        
        node.reward += MCTS.evaluate_track(track, root_pieces, config, branchPoints)
        return node
    

    @staticmethod
    def evaluate_track(track: Sequence[TrackPiece | Junction], root_pieces: list[str] =None, config: tuple[float, float, float, float] =None, branchPoints=None, verbose: bool = False) -> float:
        from TrackLayoutV4.track_layout_v4 import JUNCTION

        # each track is rated 0-100
        # 0 being a track with no pieces and 100 being the best track ever

        # points 0 - 50 are used for lack of branches (more connected tracks rank higher)
        # points 50 - 100 are for how many pieces a track uses

        score = 0

        total_pieces = len(root_pieces) if root_pieces else 0

        # empty track has a score of 0
        if len(track) == 0:
            return score
        
        junc_counter = 0
        #print(root_pieces)
        if root_pieces:
            for piece in root_pieces:
                if piece == JUNCTION:
                    junc_counter += 1

        if total_pieces == 0:
            return score
        
        trackPercentage = (len(track) / total_pieces)

        branchPercentage = 0
        if branchPoints is not None:
            total_branches = 2 + junc_counter
            # (inverse, less branches == higher score)
            branchPercentage = 1 - (len(branchPoints) / total_branches)

        loop_lengths = 0
        total_length = 0
        junc_in_track = 0
        for piece in track:
            if isinstance(piece, Junction):
                junc_in_track += 1

        # if the number of branchpoints is less than the amount of branchpoints in the track there must be a cycle
        if branchPoints is not None and len(branchPoints) < 2 + junc_in_track:

            graph = defaultdict(set)
            edges = []

            # build a graph of coordinates
            for piece in track:
                if isinstance(piece, TrackPiece):
                    graph[piece.location].add(piece.getEnd())
                    graph[piece.getEnd()].add(piece.location)
                    edges.append((piece.location, piece.getEnd()))
                    total_length += math.dist(piece.location, piece.getEnd())
                else:
                    graph[piece.straight.location].add(piece.straight.getEnd())
                    graph[piece.straight.getEnd()].add(piece.straight.location)
                    edges.append((piece.straight.location, piece.straight.getEnd()))
                    total_length += math.dist(piece.straight.location, piece.straight.getEnd())
                    graph[piece.curve.location].add(piece.curve.getEnd())
                    graph[piece.curve.getEnd()].add(piece.curve.location)
                    edges.append((piece.curve.location, piece.curve.getEnd()))
                    total_length += math.dist(piece.curve.location, piece.curve.getEnd())

            # Convert to a NetworkX graph to find cycles
            G = nx.Graph()
            G.add_edges_from(edges)
            loops = list(nx.cycle_basis(G))

            # loop rewards and conditions
            loop_threshold = 4
            loop_scores = []

            #calculate the length of these loops and add them to the metric
            for loop in loops:
                if len(loop) >= loop_threshold:
                    perimeter = 0
                    for i in range(1, len(loop)):
                        perimeter += math.dist(loop[i-1], loop[i])
                    loop_scores.append(perimeter)
                # include the distance from end to start to complete loop

            if len(loop_scores) == 0:
                loop_lengths = 0
            else:
                # calculate the average loop length
                loop_lengths = sum(loop_scores) / len(loop_scores)

        loopPercentage = loop_lengths / max(1, total_length)

        # score manipulations (all add up to 100)
        # Use config if provided, otherwise use class defaults
        if config:
            _, trackMultiplier, branchMultiplier, loopMultiplier = config
        else:
            trackMultiplier = MCTS.track_multiplier
            branchMultiplier = MCTS.branch_multiplier
            loopMultiplier = MCTS.loop_multiplier
        score += trackPercentage * trackMultiplier
        score += branchPercentage * branchMultiplier
        score += loopPercentage * loopMultiplier

        if verbose:
            print("Track %: ", trackPercentage * trackMultiplier)
            print("Branch%: ", branchPercentage * branchMultiplier)
            print("loop % : ", loopPercentage * loopMultiplier, " | ", loop_lengths, " / ", max(1, total_length))
            print("score : ", score)

        return score
      
    def reset_tree(self, pieces: list[str]) -> None:
        # function that resets the current mcts tree to do another search
        self.root = MCTSNode(pieces, None)
        self.best_track = []
        self.finished_tracks = []

    def get_max_length(self) -> float:
        from TrackLayoutV4.track_layout_v4 import JUNCTION, STRAIGHT, CURVE
        
        if self.max_length == 0:
            for piece in self.pieces:
                if piece == JUNCTION:
                    self.max_length += 1
                    self.max_length += math.dist((0,0), (1,1))
                if piece == STRAIGHT:
                    self.max_length += 1
                if piece == CURVE: 
                    self.max_length += math.dist((0,0), (1,1))
            return self.max_length
        else:
            return self.max_length
                
    @staticmethod
    def find_best_track() -> list[MCTSNode]:

        # all this does is find the most visited node at each level
        # returns all nodes in a list from root -> leaf (root is excluded since it has no piece)

        max_reward = 0
        best_node = None
        node = MCTS.root
        best_track: list[MCTSNode] = []

        while node:

            for child in node.children:
                if child.visits > max_reward:
                    max_reward = child.visits
                    best_node = child

            if best_node: 
                best_track.append(best_node)

            node = best_node
            max_reward = 0
            best_node = None
                
        return best_track
    
    def get_number_of_nodes(self) -> int:

        number_of_nodes = 0

        agenda = [self.root]

        while len(agenda) != 0:

            node = agenda.pop()
            number_of_nodes += 1
            for child in node.children:
                agenda.append(child)

        print("number of nodes: ", number_of_nodes)
        return number_of_nodes
