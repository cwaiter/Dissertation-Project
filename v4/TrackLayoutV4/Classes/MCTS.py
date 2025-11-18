from collections import defaultdict
import math
import multiprocessing
import random
import networkx as nx

import math
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.MCTSNode import MCTSNode

class MCTS:
    def __init__(self, pieces: list[str], Cval=math.sqrt(2), trackMultiplier=49, branchMultiplier=30, loopMultiplier=21):
        self.pieces = pieces
        self.Cval = Cval
        self.Tmult = trackMultiplier
        self.Bmult = branchMultiplier
        self.Lmult = loopMultiplier
        self.max_length = 0
        self.root = MCTSNode(pieces, None)
        self.best_track = []
        self.finished_tracks = []

    def search(self, iterations=10000):
        for _ in range(iterations):
            # result = multiprocessing.Array('f', 2)
            # p1 = multiprocessing.Process(target=self.simulate, args=(node, result))
            # p2 = multiprocessing.Process(target=self.simulate, args=(node, result))
            # p1.start()
            # p2.start()
            # p1.join()
            # p2.join()
            # print(result[:])
            node = self.select_node(self.root)
            reward = self.simulate(node)
            self.backpropagate(node, reward)

    def select_node(self, node: MCTSNode) -> MCTSNode:

        # apply UCB to locate the best child/node
        while node.children:
            node = self.ucb_select(node)
        
        # if node has not been visited, playout
        if node.visits == 0:
            return node
        
        # if node is a leaf return utility 
        # (this happens anyway in self.simulate() so we just return node)
        elif self.terminal_test(node):
            return node
        
        # if there is no children and it has been simulated then 
        # we expand it and return a random child to be played out.
        else:
            self.expand(node)
            return random.choice(node.children)

    def expand(self, node: MCTSNode):
        from TrackLayoutV4.track_layout_v4 import next_moves, JUNCTION, STRAIGHT, CURVE, SPLIT
        #print("expand!")

        # grab the current track leading upto the node
        current_track = []
        if node.piece:
            current_track = self.getTrackSoFar(node) + [node.piece]

        # for the root node
        if node.branchPoints is None:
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

        else:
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


    def simulate(self, node: MCTSNode, show: bool = False):
        from TrackLayoutV4.track_layout_v4 import show_track, next_moves, print_track, JUNCTION

        #print("simulate")

        # enhance simulation policy
        track = self.getTrackSoFar(node)

        if (node.piece == None or node.branchPoints == None):
            return self.evaluate_track(track)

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
            possible_moves = []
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
            if len(pieces_left) <= (len(self.root.pieces_left)/2):

                moves_with_scores = []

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
                    lowest_scores = []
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
            print("total pieces: ", len(self.root.pieces_left))
            print("pieces in track: ", len(track))
            print("tracks score: ", self.evaluate_track(track, branchPoints=branchPoints))
            show_track(track)
        
        return self.evaluate_track(track, branchPoints=branchPoints)
    

    def evaluate_track(self, track, branchPoints=None, verbose: bool = False):
        from TrackLayoutV4.track_layout_v4 import JUNCTION

        # each track is rated 0-100
        # 0 being a track with no pieces and 100 being the best track ever

        # points 0 - 50 are used for lack of branches (more connected tracks rank higher)
        # points 50 - 100 are for how many pieces a track uses

        score = 0

        total_pieces = len(self.root.pieces_left)

        # empty track has a score of 0
        if len(track) == 0:
            return score
        
        junc_counter = 0
        #print(self.root.pieces_left)
        for piece in self.root.pieces_left:
            if piece == JUNCTION:
                junc_counter += 1

        trackPercentage = (len(track) / total_pieces)

        branchPercentage = 0
        if branchPoints != None:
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
            loop_penalty_threshold = 1
            loop_exponent = 1.2
            small_loop_count = 0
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
        trackMultiplier = self.Tmult
        branchMultiplier = self.Bmult
        loopMultiplier = self.Lmult
        score += trackPercentage * trackMultiplier
        score += branchPercentage * branchMultiplier
        score += loopPercentage * loopMultiplier

        if verbose:
            print("Track %: ", trackPercentage * trackMultiplier)
            print("Branch%: ", branchPercentage * branchMultiplier)
            print("loop % : ", loopPercentage * loopMultiplier, " | ", loop_lengths, " / ", max(1, total_length))
            print("score : ", score)

        return score
    

    def backpropagate(self, node, reward):
        while node:
            node.update(reward)
            node = node.parent

    def ucb_select(self, node):
        return max(node.children, key=lambda c: self.ucb_calc(c))

    ## this was adapted from the 310 lecture slides
    def ucb_calc(self, node):

        # get the root visits and define our constant
        N_val = self.root.visits
        C = self.Cval

        # If it has not been visited, set to inf, else, apply formula
        if node.visits == 0:
            return math.inf
        else:
            # Apply formula
            UCB = (node.wins / node.visits) + C * (math.sqrt(math.log(N_val)/int(node.visits)))
        return UCB
    
    def getTrackSoFar(self, node):
        # takes the current node and collects all track 
        # pieces up to but NOT including the current node

        track = []
        prev_node = node.parent

        # iterate through parents
        while prev_node:
            if prev_node.piece:
                # if node has a piece add it to the front of the track
                track = [prev_node.piece] + track
            prev_node = prev_node.parent

        return track

    def terminal_test(self, node):
        from TrackLayoutV4.track_layout_v4 import next_moves

        # if the node is terminal it is not the root node (unless there are no pieces)
        if node == self.root and len(node.pieces_left) > 0:
            return False
        elif node == self.root:
            return True
        # if there are no more branching points then node is terminal
        if node.branchPoints == []:
            return True
        # if all pieces are used then it is terminal
        if node.pieces_left == []:
            return True

        #get list of next possible moves
        current_track = []
        if node.piece:
            current_track = self.getTrackSoFar(node) + [node.piece]

        next_possible_moves = []
        for bp in node.branchPoints:
            next_possible_moves += next_moves(bp, node.pieces_left, current_track)

        # terminal if we run out of moves or there are no possible next moves
        if len(next_possible_moves) > 0:
            return False
        else:
            return True
        
    def reset_tree(self, pieces):
        # function that resets the current mcts tree to do another search
        self.root = MCTSNode(pieces, None)
        self.best_track = []
        self.finished_tracks = []

    def get_max_length(self):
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
                

    def find_best_track(self):

        # all this does is find the most visited node at each level
        # returns all nodes in a list from root -> leaf (root is excluded since it has no piece)

        max_reward = 0
        best_node = None
        node = self.root
        best_track = []

        while node:

            for child in node.children:
                if child.visits > max_reward:
                    max_reward = child.visits
                    best_node = child

            if best_node: best_track.append(best_node)
            node = best_node
            max_reward = 0
            best_node = None
                
        return best_track
    
    def get_number_of_nodes(self):

        number_of_nodes = 0

        agenda = [self.root]

        while len(agenda) != 0:

            node = agenda.pop()
            number_of_nodes += 1
            for child in node.children:
                agenda.append(child)

        print("number of nodes: ", number_of_nodes)
        return number_of_nodes
