# MCTS class and MCTS node taken from Aditya Singh Rana project and adapted
class MCTSNode:
    def __init__(self, pieces_left: list[str], piece, branchPoints=None, parent=None):
        self.piece = piece
        self.pieces_left = pieces_left
        self.branchPoints = branchPoints
        self.parent = parent
        self.children = []
        self.visits = 0
        self.wins = 0

    def add_child(self, child_node):
        self.children.append(child_node)

    def update(self, result):
        self.visits += 1
        self.wins += result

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
