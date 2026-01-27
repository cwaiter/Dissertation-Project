# MCTS class and MCTS node taken from Aditya Singh Rana project and adapted
import math
from TrackLayoutV4.Classes.Action import Action
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.BranchPoint import BranchPoint
import uuid

class MCTSNode:
    def __init__(self, pieces_left: list[str], piece: TrackPiece | Junction | None, branchPoints: list[BranchPoint] | None = None, parent: "MCTSNode | None"=None):
        self.piece = piece
        self.pieces_left = pieces_left
        self.branchPoints = branchPoints
        self.parent = parent
        self.children: list["MCTSNode"] = []
        self.unobservedVisits = 0
        self.wins = 0
        self.node_id = str(uuid.uuid4())
        self.untried_actions: list[Action] = []

        if piece is None or parent is None:
            self.level = 0
        else:
            self.level = parent.level + 1

    def add_child(self, child_node: "MCTSNode") -> None:
        self.children.append(child_node)

    def update(self, result: float) -> None:
        self.wins += result
        self.unobservedVisits += 1

    def getTrackSoFar(self) -> list[TrackPiece | Junction]:
        # takes the current node and collects all track 
        # pieces up to but NOT including the current node

        track = []
        prev_node = self.parent

        # iterate through parents
        while prev_node:
            if prev_node.piece:
                # if node has a piece add it to the front of the track
                track = [prev_node.piece] + track
            prev_node = prev_node.parent

        return track
    
    def backpropagate(self) -> None:
        reward = self.wins
        current_node = self.parent
        while current_node:
            current_node.update(reward)
            current_node = current_node.parent

    def is_terminal_node(self) -> bool:
        from TrackLayoutV4.track_layout_v4 import next_moves

        #Get list of next possible moves
        current_track = []
        if self.piece:
            current_track = self.getTrackSoFar() + [self.piece]
        
        if self.branchPoints is None:
            return False
        
        if len(self.branchPoints) == 0:
            return True
        
        #Check if any branch point has possible moves
        for bp in self.branchPoints:
            if next_moves(bp, self.pieces_left, current_track):
                return False
        
        return True

    def is_fully_expanded(self) -> bool:
        # if the node is terminal it cannot be expanded
        if self.is_terminal_node():
            return True
        
        #If there are children and no untried actions, it is fully expanded
        if self.children != [] and len(self.untried_actions) == 0:
            return True
        
        return False
        
    def ucb_select(self) -> "MCTSNode":
        return max(self.children, key=lambda c: c.ucb_calc())

    ## this was adapted from the 310 lecture slides
    def ucb_calc(self) -> float:
        from TrackLayoutV4.Classes.MCTS import MCTS
        # get the root visits and define our constant
        N_val = self.parent.unobservedVisits
        C = MCTS.Cval

        # If it has not been visited, set to inf, else, apply formula
        if self.unobservedVisits == 0:
            return math.inf
        
        return (self.wins / self.unobservedVisits) + C * (math.sqrt(math.log(N_val)/int(self.unobservedVisits)))

    def get_root_node(self) -> "MCTSNode":
        current_node = self
        while current_node.parent is not None:
            current_node = current_node.parent
        return current_node

    def __str__(self):
        # ppiece = None
        # if self.parent is not None and self.parent.piece is not None:
        #     ppiece = self.parent.piece
        # elif self.parent is not None:
        #     ppiece = "no piece"

        # child_pieces = "["
        # if self.children:
            
        #     for child in self.children:
        #         child_pieces += str(child.piece) + ",\n"

        #     child_pieces = child_pieces[:-2] + "]"
        # else:
        #     child_pieces += "]"

        # return f"Level {self.level} - {self.piece} \npieces left: {self.pieces_left}, \n{self.branchPoints}, \nParent: {ppiece}, \nChildren: {child_pieces}, \nVisits: {self.unobservedVisits}, \nWins: {self.wins}\n"
        return f"Node ID: {self.node_id}, Level: {self.level}, Piece: {self.piece}, Visits: {self.unobservedVisits}, Wins: {self.wins}"
    
    def __repr__(self):
        return self.__str__()
