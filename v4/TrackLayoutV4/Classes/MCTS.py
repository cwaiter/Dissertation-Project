from collections import defaultdict
import math
import random
from typing import Sequence
import networkx as nx
from multiprocessing import Queue

from TrackLayoutV4.Classes.BranchPoint import BranchPoint
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.MCTSNode import MCTSNode
from TrackLayoutV4.Classes.Workers.SimulationWorker import SimulationWorker
from TrackLayoutV4.Classes.Workers.ExpansionWorker import ExpansionWorker

class MCTS:
    PROCESS_COUNT = 2
    Cval=math.sqrt(2)
    Tmult=49
    Bmult=30
    Lmult=21
    root: MCTSNode
    pieces: list[str]
    max_length: float = 0
    best_track: list[MCTSNode] = []
    finished_tracks: list[list[TrackPiece | Junction]] = []

    @staticmethod
    def build_values(pieces: list[str], Cval=math.sqrt(2), trackMultiplier=49, branchMultiplier=30, loopMultiplier=21):
        MCTS.Cval = Cval
        MCTS.Tmult = trackMultiplier
        MCTS.Bmult = branchMultiplier
        MCTS.Lmult = loopMultiplier
        MCTS.root = MCTSNode(pieces, None)        
        MCTS.pieces = pieces

    @staticmethod
    def search(iterations=10000) -> None:
        expansion_worker = ExpansionWorker(MCTS.expansion)
        simulation_worker = SimulationWorker(MCTS.simulation, [MCTS.pieces, (MCTS.Cval, MCTS.Tmult, MCTS.Bmult, MCTS.Lmult), False])

        print(f"Before expansion: MCTS.root has {len(MCTS.root.children)} children")
        expansion_worker.add_task(MCTS.root)

        MCTS.root = expansion_worker.get_result(MCTS.root.node_id)
        print(f"After expansion: MCTS.root has {len(MCTS.root.children)} children")

        for _ in range(iterations):
            node = MCTS.selection(MCTS.root)

            if node is None:
                continue

            expansion_worker.add_task(node)
            expanded_node = expansion_worker.get_result(node.node_id)

            new_child_node = MCTS.selection(expanded_node)

            simulation_worker.add_task(new_child_node)
            simulated_child_node = simulation_worker.get_result(new_child_node.node_id)
            simulated_child_node.backpropagate()
            MCTS.root = simulated_child_node.get_root_node()
            print(f"Completed iteration {_+1}/{iterations}")

        print(MCTS.root.wins, MCTS.root.unobservedVisits)
        # iterations_per_process = int(iterations / MCTS.PROCESS_COUNT)

        # manager = multiprocessing.Manager()
        # lock = manager.Lock()
        
        # shared_data = manager.dict()
        # shared_data['total_reward'] = 0
        # shared_data['simulations'] = 0
        
        # MCTS.expansion(MCTS.root)
        # node = MCTS.selection(MCTS.root)
        
        # if node is None:
        #     return

        # # Pass necessary data for child processes
        # root_pieces = MCTS.root.pieces_left
        # config = (MCTS.Cval, MCTS.Tmult, MCTS.Bmult, MCTS.Lmult)

        # p1 = multiprocessing.Process(target=MCTS.search_single, args=(node, iterations_per_process, root_pieces, config, shared_data, lock))
        # p2 = multiprocessing.Process(target=MCTS.search_single, args=(node, iterations_per_process, root_pieces, config, shared_data, lock))
        # p1.start()
        # p2.start()
        # p1.join()
        # p2.join()
        
        # print(f"Total simulations: {shared_data['simulations']}, Total reward: {shared_data['total_reward']}")
        # if shared_data['total_reward'] > 0:
        #     print("found a track with score: ", shared_data['total_reward'])

        # for _ in range(int(iterations / 2)):
        #     node = self.select_node(self.root)
        #     result = multiprocessing.Array('f', 2)
        #     p1 = multiprocessing.Process(target=self.search_single, args=(node, result))
        #     p2 = multiprocessing.Process(target=self.search_single, args=(node, result))
        #     p1.start()
        #     p2.start()
        #     p1.join()
        #     p2.join()
        #     print(result[:])
        #     if result[0] + result[1] > 0:
        #         print("found a track with score: ", result[0] + result[1])
            #reward = self.simulate(node)
            #node.backpropagate(result[0] + result[1])

    @staticmethod
    def search_single(node: MCTSNode, iterations=1000, root_pieces=None, config=None, shared_data=None, lock=None) -> MCTSNode:
        for _ in range(iterations):
            reward = MCTS.simulation(node, root_pieces, config)
            node.backpropagate(reward)
            
            # Update shared data if provided
            if shared_data is not None and lock is not None:
                with lock:
                    shared_data['total_reward'] += reward
                    shared_data['simulations'] += 1
        
        return node

    # The last implementation of this was wrong. Having children does not mean fully expanded. 
    # The selection must stop only at terminal or not fully expanded nodes, not just when children exist.
    @staticmethod
    def selection(node: MCTSNode) -> MCTSNode:
        while not node.is_terminal_node() and node.is_fully_expanded():
            next_node = node.ucb_select()
            node = next_node
        return node

    @staticmethod
    def expansion(node: MCTSNode) -> MCTSNode:
        from TrackLayoutV4.track_layout_v4 import next_moves, JUNCTION, STRAIGHT, CURVE, SPLIT
        #print("expand!")

        # grab the current track leading upto the node
        current_track = []
        if node.piece:
            current_track = node.getTrackSoFar() + [node.piece]

        # for the root node
        if node.branchPoints is None or len(node.branchPoints) == 0:
            for new_move, new_branchPoints in next_moves(node.branchPoints, node.pieces_left, current_track):

                # update the current pieces
                new_pieces = node.pieces_left.copy()
                if isinstance(new_move, Junction):
                    new_pieces.remove(JUNCTION)
                elif new_move.type in new_pieces:
                    new_pieces.remove(new_move.type)

                # update the branch points list to remove the one we just used and add the new ones
                updated_branchPoints = []
                for bp in new_branchPoints:
                    if bp not in updated_branchPoints:
                        updated_branchPoints.append(bp)

                # create a new state with updated information and append to nodes children
                new_state = MCTSNode(new_pieces, new_move, updated_branchPoints, parent=node)
                node.children.append(new_state)
            return node
        
        # for each branching point generate possible moves along with new branch points
        for branchingPoint in node.branchPoints:
            # for each new move create a node with updated pieces and branchpoints
            for new_move, new_branchPoints in next_moves(branchingPoint, node.pieces_left, current_track):

                # update the current pieces
                new_pieces = node.pieces_left.copy()
                if isinstance(new_move, Junction):
                    new_pieces.remove(JUNCTION)
                else:
                    new_pieces.remove(new_move.type)

                # update the branch points list to add the new ones (if they arent already there) and remove the one we just used
                updated_branchPoints = node.branchPoints.copy()

                # if new piece lands on any existing branch points remove them
                for bp in updated_branchPoints:
                    if isinstance(new_move, Junction):
                        if new_move.type == SPLIT:
                            if bp.location == new_move.straight.getEnd():
                                updated_branchPoints.remove(bp)
                            elif bp.location == new_move.curve.getEnd():
                                updated_branchPoints.remove(bp)
                        elif new_move.type == STRAIGHT:
                            if bp.location == new_move.straight.getEnd():
                                updated_branchPoints.remove(bp)
                            elif bp.location == new_move.curve.location:
                                updated_branchPoints.remove(bp)
                        elif new_move.type == CURVE:
                            if bp.location == new_move.straight.location:
                                updated_branchPoints.remove(bp)
                            elif bp.location == new_move.curve.getEnd():
                                updated_branchPoints.remove(bp)
                    else:
                        if bp.location == new_move.getEnd():
                            # if newpiece end lands on a bp remove it
                            updated_branchPoints.remove(bp)

                for bp in new_branchPoints:
                    if bp not in updated_branchPoints:
                        updated_branchPoints.append(bp)
                updated_branchPoints.remove(branchingPoint)

                # create a new state with updated information and append to nodes children
                new_state = MCTSNode(new_pieces, new_move, updated_branchPoints, parent=node)
                node.children.append(new_state)
        
        return node


    @staticmethod
    def simulation(node: MCTSNode, root_pieces: list[str] =None, config: tuple[float, float, float, float] =None, show: bool = False) -> MCTSNode:
        from TrackLayoutV4.track_layout_v4 import show_track, next_moves, print_track, JUNCTION

        #Update the unobserved visits, as in the WU-UCT paper
        node.unobservedVisits += 1

        #print("simulate")

        # enhance simulation policy
        track: list[TrackPiece | Junction] = node.getTrackSoFar()

        if (node.piece is None or node.branchPoints is None):
            node.wins += MCTS.evaluate_track(track, root_pieces, config)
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
                for (move, bps) in next_moves(bp, pieces_left, track):
                    # print(move)
                    # print(bps)
                    possible_moves.append((bp, move, bps))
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
        
        node.wins += MCTS.evaluate_track(track, root_pieces, config, branchPoints)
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

            # calculate the average loop length
            loop_lengths = sum(loop_scores) / len(loop_scores)

        loopPercentage = loop_lengths / max(1, total_length)

        # score manipulations (all add up to 100)
        # Use config if provided, otherwise use class defaults
        if config:
            _, trackMultiplier, branchMultiplier, loopMultiplier = config
        else:
            trackMultiplier = MCTS.Tmult
            branchMultiplier = MCTS.Bmult
            loopMultiplier = MCTS.Lmult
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
                if child.unobservedVisits > max_reward:
                    max_reward = child.unobservedVisits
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
