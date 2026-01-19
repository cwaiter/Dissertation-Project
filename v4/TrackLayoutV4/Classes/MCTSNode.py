# MCTS class and MCTS node taken from Aditya Singh Rana project and adapted
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.BranchPoint import BranchPoint


class MCTSNode:
    def __init__(self, pieces_left: list[str], piece: TrackPiece | Junction | None, branchPoints: list[BranchPoint] | None = None, parent: "MCTSNode | None"=None):
        self.piece = piece
        self.pieces_left = pieces_left
        self.branchPoints = branchPoints
        self.parent = parent
        self.children: list["MCTSNode"] = []
        self.visits = 0
        self.wins = 0

    def add_child(self, child_node: "MCTSNode") -> None:
        self.children.append(child_node)

    def update(self, result: float) -> None:
        self.visits += 1
        self.wins += result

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
    
    def backpropagate(self, reward: float) -> None:
        current_node = self
        while current_node:
            current_node.update(reward)
            current_node = current_node.parent

    def __str__(self):
        ppiece = None
        if self.parent is not None and self.parent.piece is not None:
            ppiece = self.parent.piece
        elif self.parent is not None:
            ppiece = "no piece"

        child_pieces = "["
        if self.children:
            
            for child in self.children:
                child_pieces += str(child.piece) + ",\n"

            child_pieces = child_pieces[:-2] + "]"
        else:
            child_pieces += "]"

        return f"{self.piece} \npieces left: {self.pieces_left}, \n{self.branchPoints}, \nParent: {ppiece}, \nChildren: {child_pieces}, \nVisits: {self.visits}, \nWins: {self.wins}\n"
    
    def __repr__(self):
        return self.__str__()
