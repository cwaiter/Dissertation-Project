import numpy as np
import matplotlib.cm as cm
import matplotlib.pyplot as plt
import matplotlib.cbook as cbook
from matplotlib.path import Path
from matplotlib.patches import Rectangle, Circle, Polygon, Arc, PathPatch
import random
import math
import heapq


# delta = 0.025
# x = y = np.arange(-3.0, 3.0, delta) 
# X, Y = np.meshgrid(x, y) 
# Z1 = np.exp(-X**2 - Y**2) 
# Z2 = np.exp(-(X - 1)**2 - (Y - 1)**2) 
# Z = (Z1 - Z2) * 2
  
# verts = [
#    (0., 0.8),  # left, bottom
#    (0., 1.),  # left, top
#    (1., 1.),  # right top
#    (1., 0.),  # right, bottom
#    (0.8, 0.),
#    (0.8, 0.8),
#    (0., 0.8),
#    (0., 0.),  # ignored
# ]

# codes = [
#     Path.MOVETO,
#     Path.LINETO,
#     Path.CURVE3,
#     Path.CURVE3,
#     Path.LINETO,
#     Path.CURVE3,
#     Path.CURVE3,
#     Path.CLOSEPOLY,
# ]
# path = Path(verts, codes)
# patch = PathPatch(path, facecolor ='none') 
  
# fig, ax = plt.subplots() 
# ax.add_patch(patch) 
  
# im = ax.imshow(Z, interpolation ='bilinear', cmap = cm.gray, 
#                origin ='lower', extent =[-3, 3, -3, 3], 
#                clip_path = patch, clip_on = True) 
# im.set_clip_path(patch) 
  
# #plt.show() 

def translateV(point):
    (x, y) = point
    return math.degrees(math.atan2(x, y))
    
def flip(angle):
    return (angle + 180) % 360

def isHorizontal(rotation):
    return rotation == 90 or rotation == 270

def getAngleAsString(rotation):
    if rotation == 0 or rotation == 360:
        return 'N'
    elif rotation == 90:
        return 'E'
    elif rotation == 180:
        return 'S'
    elif rotation == 270:
        return 'W'
    else:
        return ''

def draw_straight(piece):
    # return draw codes for a straight piece
    # returns the verts and codes for a straight piece
    return [piece.location, piece.getEnd()], [Path.MOVETO, Path.LINETO]

def draw_curve(piece):
    #return draw codes for a curve piece
    verts = [piece.location]
    codes = [Path.MOVETO]

    # curve to midpoint
    verts.append(getCurveMidPoint(piece))
    codes.append(Path.CURVE3)

    #curve to end
    verts.append(piece.getEnd())
    codes.append(Path.CURVE3)
    return verts, codes

def draw_dividers(piece):

    # if it is a junction unpack and rerun function with values
    if isinstance(piece, Junction):
        v1, c1 = draw_dividers(piece.straight)
        v2, c2 = draw_dividers(piece.curve)
        return v1+v2, c1+c2
    
    verts = []
    codes = []
    
    if piece.type == STRAIGHT:
        if isHorizontal(piece.rotation):
            # if horizontal add horizontal (uppy downy) dividers
            (x1, y1), (x2, y2) = piece.location, piece.getEnd()
            verts += [(x1, y1-0.1), (x1, y1+0.1), (x2, y2-0.1), (x2, y2+0.1)]
            codes += [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO]
        else:
            # if vertical add vertical (lefty righty) dividers
            (x1, y1), (x2, y2) = piece.location, piece.getEnd()
            verts += [(x1-0.1, y1), (x1+0.1, y1), (x2-0.1, y2), (x2+0.1, y2)]
            codes += [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO]

    elif piece.type == CURVE:
        if isHorizontal(piece.rotation):
            # if horizontal curve start will be lefty righty and end will be uppy downy
            (x1, y1), (x2, y2) = piece.location, piece.getEnd()
            verts += [(x1-0.1, y1), (x1+0.1, y1), (x2, y2-0.1), (x2, y2+0.1)]
            codes += [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO]
        else:
            # if vertical curve start will be uppy downy and end will be lefty righty
            (x1, y1), (x2, y2) = piece.location, piece.getEnd()
            verts += [(x1, y1-0.1), (x1, y1+0.1), (x2-0.1, y2), (x2+0.1, y2)]
            codes += [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO]

    return verts, codes


def show_track(track):

    if len(track) == 0:
        # no track to show!
        print("unable to print -- no pieces in track")
        return 
    
    verts = [(0,0)]
    codes = [Path.MOVETO]

    for i in range(len(track)):

        if isinstance(track[i], Junction):

            # if its a junction draw the straight then draw the curve
            # draw a straight track piece
            (v, c) = draw_straight(track[i].straight)
            verts += v
            codes += c

            # draw a curve piece
            (v, c) = draw_curve(track[i].curve)
            verts += v
            codes += c

        elif track[i].type == STRAIGHT:

            # add the verts and codes returned to the lists
            (v, c) = draw_straight(track[i])
            verts += v
            codes += c

        elif track[i].type == CURVE:

            # add the verts and codes to the lists
            (v, c) = draw_curve(track[i])
            verts += v
            codes += c
            
        # for each piece draw the dividers
        (v, c) = draw_dividers(track[i])
        verts += v
        codes += c

    verts.append((0,0))
    codes.append(Path.MOVETO)

    verts.append((0.,0.))
    codes.append(Path.CLOSEPOLY)

    path = Path(verts, codes)
    patch = PathPatch(path, facecolor ='none') 
    
    fig, ax = plt.subplots(figsize=(6,5)) 

    ax.add_patch(patch)
    ax.add_patch(Circle((0,0), radius=0.1, facecolor='red'))

    ax.set_xlim(-6 - 0.1, 6 + 0.1)
    ax.set_ylim(-6 - 0.1, 6 + 0.1)
    
    plt.show() 


STRAIGHT = "straight"
CURVE = "curve"
JUNCTION = "junction"
SPLIT = "split"

N = 0
E = 90
S = 180
W = 270

# direction vectors
UP    = (0, +1)
DOWN  = (0, -1)
LEFT  = (-1, 0)
RIGHT = (+1, 0)

# function for adding tuples together
def add(t1, t2):
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1+x2, y1+y2)

# function for subtracting tuples
def sub(t1, t2):
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1-x2, y1-y2)


def calc_distance(t1, t2):
    (x1, y1) = t1
    (x2, y2) = t2
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)

def manhattan_dist(p1, p2):
    (x1, y1) = p1
    (x2, y2) = p2
    return abs(x1 - x2) + abs(y1 - y2)

class TrackPiece:
    def __init__(self, type, location, length, rotation):
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation

    def getEnd(self):
        return add(self.location, self.length)
    
    def __lt__(self, other):
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
            return f"{self.type}, {self.location}, {self.length}, {getAngleAsString(self.rotation)} ({self.rotation})"
        
    def __repr__(self):
        return self.__str__()

def generate_next_piece(prev_piece, type):

    # get where track is facing
    r = prev_piece.rotation
    # get end coords
    end = prev_piece.getEnd()


    if type == STRAIGHT:

        if r == N:
            #only staightN or curveE
            return TrackPiece("straight", end, UP, N)

        elif r == E:
            #only straightE or curveS
            return TrackPiece("straight", end, RIGHT, E)

        elif r == S:
            # only straightS or curveW
            return TrackPiece("staight", end, DOWN, S)

        elif r == W:
            # only straightW or curveN
            return TrackPiece("staight", end, LEFT, W)
        
    elif type == CURVE:

        if r == N:
            #only staightN or curveE
            return TrackPiece("curve", end, add(UP, RIGHT), E)

        elif r == E:
            #only straightE or curveS
            return TrackPiece("curve", end, add(RIGHT, DOWN), S)

        elif r == S:
            # only straightS or curveW
            return TrackPiece("curve", end, add(DOWN, LEFT), W)

        elif r == W:
            # only straightW or curveN
            return TrackPiece("curve", end, add(UP, LEFT), N)


class MCTSNode:
    def __init__(self, pieces_left: list[str], piece: TrackPiece, parent: 'MCTSNode' =None):
        self.piece = piece
        self.pieces_left = pieces_left
        self.parent = parent
        self.children = []
        self.visits = 0
        self.wins = 0

    def add_child(self, child_node: 'MCTSNode'):
        self.children.append(child_node)

    def update(self, result):
        self.visits += 1
        self.wins += result

    def __str__(self):
        return f"{self.piece} \nPieces Left: {self.pieces_left}, \nParent: {id(self.parent)}, \nChildren: {self.children}, \nVisits: {self.visits}, \nWins: {self.wins})\n"

def print_track(track):
    for p in track:
        print(p)

startNorth = TrackPiece("staight", (0,0), UP, N)
startEast = TrackPiece("staight", (0,0), RIGHT, E)
startSouth = TrackPiece("straight", (0,0), DOWN, S)
startWest = TrackPiece("straight", (0,0), LEFT, W)

pieces = [
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
]

root = MCTSNode(pieces, None)
first = MCTSNode(pieces, startNorth, root)

#print(simulate(first))



def next_states(MNode):

    #get list of next possible moves
    next_possible_moves = next_moves2(MNode)

    # for each move create a new state with updated current pieces
    for move in next_possible_moves:

        # update the current pieces
        new_pieces = MNode.pieces_left.copy()
        new_pieces.remove(move.type)

        # create new node with next move and updated game state
        new_state = MCTSNode(new_pieces, move, parent=MNode)

        #update current nodes children
        MNode.children.append(new_state)




def next_moves2(MNode):

    # create a list of all possible pieces which can follow the current piece -> MNode.piece
    new_moves = []
    current_piece = MNode.piece
    c_pieces_left = MNode.pieces_left

    # it will decide this from what is available -> MNode.pieces_left
    # if it is the root node then all moves in any direction will be available
    if current_piece is not None:

        current_end = current_piece.getEnd()

        # if straight piece is available add all possibilities to the list
        if STRAIGHT in c_pieces_left:
            # create a new track piece at the end of the current one 
            new_moves.append(TrackPiece(STRAIGHT, current_end, current_piece.length, current_piece.rotation))

        # if curve piece is available add all possibilities to the list
        if CURVE in c_pieces_left:

            # for all right facing curves - left facing will be implemented later
            if current_piece.rotation == N:
                new_moves.append(TrackPiece(CURVE, current_end, add(UP, RIGHT), E))

            elif current_piece.rotation == E:
                new_moves.append(TrackPiece(CURVE, current_end, add(DOWN, RIGHT), S))

            elif current_piece.rotation == S:
                new_moves.append(TrackPiece(CURVE, current_end, add(DOWN, LEFT), W))

            elif current_piece.rotation == W:
                new_moves.append(TrackPiece(CURVE, current_end, add(UP, LEFT), N))

    else:
        # if expanding the route node get all available pieces and rotations
        new_moves = get_starter_moves(c_pieces_left)

    print("-", len(new_moves), "new moves from", current_piece)
    for move in new_moves:
        print(move)
    print()
    return new_moves


def get_starter_moves(pieces):

    starter_moves = []

    if STRAIGHT in pieces:
        starter_moves.append(TrackPiece(STRAIGHT, (0,0), UP, N))

    if CURVE in pieces:
        starter_moves.append(TrackPiece(CURVE, (0,0), add(UP, RIGHT), E))

    return starter_moves


# test_pieces = [STRAIGHT,STRAIGHT,CURVE,CURVE]
    
# test_node = MCTSNode(test_pieces, None)

# next_states(test_node)
# print(test_node, "\n")

# for child in test_node.children:
#     print(child)



# translate the angle into a direction vector (of length one)
def translate(angle):
    return (round(math.sin(math.radians(angle))), round(math.cos(math.radians(angle))))

# print(N)
# print(translate(angle=N))
# print(E)
# print(translate(angle=E))
# print(S)
# print(translate(angle=S))
# print(W)
# print(translate(angle=W))

# (x1, y1) = (0, 1)
# (x2, y2) = (-1, -1)

#print(math.degrees( math.acos((x1*x2 + y1*y2) / (math.sqrt(x1*x1 + y1*y1)) * (math.sqrt(x2*x2 + y2*y2))) ))


# checks if point q lies on line segment pr
def onSegment(p, q, r): 
    (px, py) = p
    (qx, qy) = q
    (rx, ry) = r
    if ( (qx <= max(px, rx)) and (qx >= min(px, rx)) and 
           (qy <= max(py, ry)) and (qy >= min(py, ry))): 
        return True
    return False

def orientation(p, q, r): 
    # to find the orientation of an ordered triplet (p,q,r) 
    # function returns the following values: 
    # 0 : Collinear points 
    # 1 : Clockwise points 
    # 2 : Counterclockwise 

    (px, py) = p
    (qx, qy) = q
    (rx, ry) = r
        
    val = (float(qy - py) * (rx - qx)) - (float(qx - px) * (ry - qy)) 
    if (val > 0): 
        # Clockwise orientation 
        return 1
    elif (val < 0): 
        # Counterclockwise orientation 
        return 2
    else: 
        # Collinear orientation 
        return 0
    
# The main function that returns true if  
# the line segment 'p1q1' and 'p2q2' intersect. 
def doIntersect(p1,q1,p2,q2): 
      
    o1 = orientation(p1, q1, p2) 
    o2 = orientation(p1, q1, q2) 
    o3 = orientation(p2, q2, p1) 
    o4 = orientation(p2, q2, q1) 
  
    # General case 
    if ((o1 != o2) and (o3 != o4)): 
        return True
  
    # Special Cases 
    # p1 , q1 and p2 are collinear and p2 lies on segment p1q1 
    if ((o1 == 0) and onSegment(p1, p2, q1)): 
        return True
    # p1 , q1 and q2 are collinear and q2 lies on segment p1q1 
    if ((o2 == 0) and onSegment(p1, q2, q1)): 
        return True
    # p2 , q2 and p1 are collinear and p1 lies on segment p2q2 
    if ((o3 == 0) and onSegment(p2, p1, q2)): 
        return True
    # p2 , q2 and q1 are collinear and q1 lies on segment p2q2 
    if ((o4 == 0) and onSegment(p2, q1, q2)): 
        return True
    # If none of the cases 
    return False


def checkOverlap_old(new_piece, current_track):
    # function that will check to see if the new piece overlaps any of the current track
    # returns false if the proposed piece overlaps onto any existing track

    # complete 2 checks, one for normal pieces and one for junctions (they contain 2 pieces)
    if isinstance(new_piece, Junction):

        # collect points for the straight sp1 = square point 1, cp1 = curve point 1
        sp1, sq1 = new_piece.straight.location, new_piece.straight.getEnd()
        cp1, cq1 = new_piece.curve.location, new_piece.curve.getEnd()

        # if the proposed piece is for the origin it is overlapping
        if (sp1 == (0,0)):
            return True
        
        # iterate through each section of track and check for both curve and straight
        for track in current_track:

            # collect the line segment / points
            p2, q2 = track.location, track.getEnd()

            # if it is the first piece clip it a little
            # this is to allow tracks to end on origin
            if p2 == (0,0):
                p2 = (0,0.1)

            # check instersect for straight
            if doIntersect(sp1, sq1, p2, q2):
                return True
            # check intersect for curve
            if doIntersect(cp1, cq1, p2, q2):
                return True

    else: # check for normal pieces
        # get proposed new piece coordinates
        p1, q1 = new_piece.location, new_piece.getEnd()

        # if the proposed piece is for the origin it is overlapping
        if (p1 == (0,0)):
            return True
        
        # iterate through each section of track
        for track in current_track:

            # collect the line segment / points
            p2, q2 = track.location, track.getEnd()

            # if it is the first piece clip it a little
            # this is to allow tracks to end on origin
            if p2 == (0,0):
                p2 = (0,0.1)

            if doIntersect(p1, q1, p2, q2):
                return True
        
    return False

def next_moves(current_piece, pieces_left, current_track):      # TODO -- alter to only take current piece and pieces left to work with simulate() as well

    # create a list of all possible pieces which can follow the current piece -> current_piece
    new_moves = []

    if len(pieces_left) == 0:
        return new_moves

    # it will decide this from what is available -> c_pieces_left
    # if it is the root node then all moves in any direction will be available
    if current_piece is not None:

        current_end = current_piece.getEnd()

        # if straight piece is available add all possibilities to the list
        if STRAIGHT in pieces_left:
            # create a new track piece at the end of the current one 
            proposed_piece = TrackPiece(STRAIGHT, current_end, translate(current_piece.rotation), current_piece.rotation)

            # check there is no overlap with existing track
            if checkOverlap(proposed_piece, current_track[:-1]) is False:
                new_moves.append(proposed_piece)

        # if curve piece is available add all possibilities to the list
        if CURVE in pieces_left:

            # for all right facing curves 
            new_angle = (current_piece.rotation + 45) % 360 
            new_facing = (current_piece.rotation + 90) % 360 
            proposed_piece = TrackPiece(CURVE, current_end, translate(new_angle), new_facing)

            # check there is no overlap with existing track
            if checkOverlap(proposed_piece, current_track[:-1]) is False:
                new_moves.append(proposed_piece)

            # for all left facing curves
            new_angle = abs((current_piece.rotation - 45) % 360)
            new_facing = abs((current_piece.rotation - 90) % 360)
            proposed_piece = TrackPiece(CURVE, current_end, translate(new_angle), new_facing)

            # check there is no overlap with existing track
            if checkOverlap(proposed_piece, current_track[:-1]) is False:
                new_moves.append(proposed_piece)

    else:
        # if expanding the route node get all available pieces and rotations
        new_moves = get_starter_moves(pieces_left)

    # print("-", len(new_moves), "new moves from", current_piece)
    # for move in new_moves:
    #     print(move)
    # print()
    return new_moves

def evaluate_track(track, total_pieces):

    if len(track) == 0:
        return 0

    last = track[len(track)-1]

    # Track area calculation
    low_x, low_y = float('inf'), float('inf')
    high_x, high_y = float('-inf'), float('-inf')

    for piece in track:
        x, y = piece.location
        low_x, high_x = min(low_x, x), max(high_x, x)
        low_y, high_y = min(low_y, y), max(high_y, y)

    area = (high_x - low_x) * (high_y - low_y)

    # base score - reward longer tracks
    score = len(track)

    # Encourage spreading out before looping
    start_dist = calc_distance((0,0), last.getEnd())
    score += start_dist * 0.25  # Encourage distance from start before returning

    # Encourage tracks to return to (0,0)
    if last.getEnd() == (0,0) and last.rotation == N:
        if area > 6:  # Only give full bonus if enough area is covered
            score += 20
        else:
            score -= 7  # Small bonus for looping back too soon
    else:
        score -= 15  # Strong penalty if it doesn't return to start

    # Encourage using all pieces
    unused_pieces = total_pieces - len(track)
    score -= 2 * unused_pieces  # Each unused piece subtracts from score

    score -= int(area * 0.3)  # Discourage unnecessarily large tracks

    # Encourage variety in track types
    straights = sum(1 for p in track if p.type == STRAIGHT)
    curves = sum(1 for p in track if p.type == CURVE)
    #score += curves + straights  # Small reward for diversity

    return score

def simulate2(track, current_piece, pieces_left):
        
        total_length = len(track) + 1 + len(pieces_left)

        #print("simulate!")

        track = track.copy()

        # get the left over pieces at the node we are simulating
        pieces_left = pieces_left.copy()
        # current_piece = node.piece

        # keep randomly creating the track until we run out of pieces
        while current_piece:

            # add the move to the track
            track.append(current_piece)

            # check if we have ran out of pieces to create track with
            if len(pieces_left) > 0:

                # generate all available next moves from position
                possible_moves = next_moves(current_piece, pieces_left, track)

                # check if there are possible moves to make
                if len(possible_moves) > 0:

                    # choose a move randomly from position
                    randomly_chosen_move = random.choice(possible_moves)    # -- TODO will throw if possible_moves is empty

                    # remove the move from pieces left and add it to the track
                    pieces_left.remove(randomly_chosen_move.type)
                    current_piece = randomly_chosen_move
                
                # if there are no possible moves then stop
                else:
                    current_piece = None

            # if we have ran out of track stop
            else:
                current_piece = None

        # evaluate the randomly created track
        return track, evaluate_track(track, total_length)


def simulate(track, current_piece, pieces_left):

    total_length = len(track) + len(pieces_left)

    track = track.copy()
    pieces_left = pieces_left.copy()

    agenda = []

    first_node = (current_piece, pieces_left, track)

    heapq.heappush(agenda, first_node)

    while len(agenda) > 0:

        print("agenda:")
        for x in agenda:
            print(x)
            print(type(x[0]))
            print()
        (piece, pl, t) = heapq.heappop(agenda)

        print("popped")
        print(piece)
        print(pl)
        print(t)
        print()

        if (calc_distance((0,0), piece.getEnd()) == 0):
            print('track finished')
            track = t
            break

        for new_move in next_moves(piece, pl, t):

            new_pl = pl.copy()
            new_pl.remove(new_move.type)
            new_t  = t.copy()
            new_t.append(new_move)
            new_node = (new_move, new_pl, new_t)

            print("pushed")
            print(new_move)
            print(new_pl)
            print(new_t)
            print()

            heapq.heappush(agenda, new_node)

        print("len of agenda after push: ", len(agenda))
        print()

    track = t

    return track, evaluate_track(track, total_length)

# old simulate
    # def simulate(self, node):

    #     # enhance simulation policy
    #     # calculate if there are enough pieces to get to 0


    #     track = self.getTrackSoFar(node)
    #     pieces_left = node.pieces_left.copy()
    #     current_piece = node.piece

    #     if (current_piece == None):
    #         return self.evaluate_track(track)
        
    #     track.append(current_piece)

    #     # check if it is even possible to locate back to the start
    #     dist_to_start = round(calc_distance((0,0), current_piece.getEnd()))

    #     if len(pieces_left) < dist_to_start:
    #         return self.evaluate_track(track)

    #     agenda = []

    #     first_node = (current_piece, pieces_left, track)

    #     heapq.heappush(agenda, first_node)

    #     while len(agenda) > 0:

    #         (piece, pl, t) = heapq.heappop(agenda)

    #         if (calc_distance((0,0), piece.getEnd()) == 0):
    #             track = t
    #             break

    #         for new_move in next_moves(piece, pl, t):

    #             new_pl = pl.copy()
    #             new_pl.remove(new_move.type)
    #             new_t  = t.copy()
    #             new_t.append(new_move)
    #             new_node = (new_move, new_pl, new_t)

    #             heapq.heappush(agenda, new_node)

    #     return self.evaluate_track(track)




def simulate2(track, current_piece, pieces_left):

    total_length = len(track) + len(pieces_left)
    track = track.copy()
    pieces_left = pieces_left.copy()

    while len(pieces_left) > 0:

        # if there are more pieces left than distance to origin take a random move
        if len(pieces_left) > manhattan_dist((0,0), current_piece.getEnd()):

            possible_moves = next_moves(current_piece, pieces_left, track)

            if possible_moves != []:
                current_piece = random.choice(possible_moves)
                pieces_left.remove(current_piece.type)
                track.append(current_piece)

        # if there is less moves than distance left start heading back
        else:

            # take the move that minimises manhatten distance to origin
            possible_moves = next_moves(current_piece, pieces_left, track)

            if possible_moves != []:

                best_move = possible_moves[0]

                for move in possible_moves:
                    if manhattan_dist((0,0), move.getEnd()) < manhattan_dist((0,0), best_move.getEnd()):
                        best_move = move

                # best_move is now the lowest score from possible moves
                current_piece = best_move
                pieces_left.remove(current_piece.type)
                track.append(current_piece)

        # if the current piece lands on origin than return track
        if calc_distance((0,0), current_piece.getEnd()) == 0:
            break

    return track, evaluate_track(track, total_length)

# old simulation policy ------------------------------------------------

#   def simulate(self, node):

#         # enhance simulation policy

#         track = self.getTrackSoFar(node)
#         pieces_left = node.pieces_left.copy()
#         current_piece = node.piece

#         if (current_piece == None):
#             return self.evaluate_track(track)
        
#         track.append(current_piece)

#         while len(pieces_left) > 0:

#             # if there are more pieces left than distance to origin take a random move
#             if len(pieces_left) > manhattan_dist((0,0), current_piece.getEnd()):

#                 possible_moves = next_moves(current_piece, pieces_left, track)

#                 if possible_moves != []:

#                     current_piece = random.choice(possible_moves)
#                     pieces_left.remove(current_piece.type)
#                     track.append(current_piece)

#                 else:
#                     break

#             # if there is less moves than distance left start heading back
#             else:

#                 # take the move that minimises manhatten distance to origin
#                 possible_moves = next_moves(current_piece, pieces_left, track)

#                 if possible_moves != []:

#                     best_move = possible_moves[0]

#                     for move in possible_moves:
#                         if manhattan_dist((0,0), move.getEnd()) < manhattan_dist((0,0), best_move.getEnd()):
#                             best_move = move

#                     # best_move is now the lowest score from possible moves
#                     current_piece = best_move
#                     pieces_left.remove(current_piece.type)
#                     track.append(current_piece)

#                 else:
#                     break

#             # if the current piece lands on origin than return track
#             if calc_distance((0,0), current_piece.getEnd()) == 0:
#                 break

#         return self.evaluate_track(track)
    
    




# track = [
#     TrackPiece(STRAIGHT, (0, 0), (0, 1),  0),
#     TrackPiece(CURVE,    (0, 1), (1, 1),  90),
#     TrackPiece(CURVE,    (1, 2), (1, -1), 180),
#     TrackPiece(STRAIGHT, (2, 1), (0, -1),  180)
# ]

# track2 = [
#     TrackPiece(STRAIGHT, (0, 0), (0, 1),  0),
#     TrackPiece(CURVE,    (0, 1), (1, 1),  90),
#     TrackPiece(CURVE,    (1, 2), (1, -1), 180),
#     TrackPiece(CURVE,    (2, 1), (1, -1),  90)
# ]

# current_piece = TrackPiece(STRAIGHT, (2, 1), (0, -1),  180)
# current_piece2 = TrackPiece(CURVE,    (2, 1), (1, -1),  90)

# pieces_left = [STRAIGHT,
#                STRAIGHT,
#                CURVE,
#                CURVE,
# ]
# sim_track, value = simulate2(track, current_piece, pieces_left)
# print(sim_track)
# print(value)
# show_track(sim_track)


# print(track)
# print("track length: ", len(track))
# print(current_piece)
# print(pieces_left)

# print(simulate(track, current_piece, pieces_left))

# print(track)
# print("track length: ", len(track))
# print(current_piece)
# print(pieces_left)

# total = 0
# highest = float('-inf')
# h_track = None
# lowest = float('inf')
# l_track = None


# for x in range(1000):
#     t, num = simulate(track, current_piece, pieces_left)
#     total += num

#     if num > highest:
#         highest = num
#         h_track = t
#     if num < lowest:
#         lowest = num
#         l_track = t

# avg = total / 1000

# print("total: ", total)
# print("highest: ", highest)
# print(h_track)
# show_track(h_track)
# print("lowest: ", lowest)
# print(l_track)
# show_track(l_track)
# print("avg: ", avg)

#TrackPiece(CURVE,    (2, 0), (-1, -1), 270)


    # def evaluate_track(self, track):

    #     if len(track) == 0:
    #         return 0

    #     total_pieces = len(self.root.pieces_left)
    #     last = track[len(track)-1]

    #     # Track area calculation
    #     low_x, low_y = float('inf'), float('inf')
    #     high_x, high_y = float('-inf'), float('-inf')

    #     for piece in track:
    #         x, y = piece.location
    #         low_x, high_x = min(low_x, x), max(high_x, x)
    #         low_y, high_y = min(low_y, y), max(high_y, y)

    #     area = (high_x - low_x) * (high_y - low_y)

    #     # base score - reward longer tracks
    #     score = len(track)

    #     # Encourage spreading out before looping
    #     start_dist = calc_distance((0,0), last.getEnd())
    #     score += start_dist * 0.25  # Encourage distance from start before returning

    #     # Encourage tracks to return to (0,0)
    #     if last.getEnd() == (0,0) and last.rotation == N:
    #         if area > 4:  # Only give full bonus if enough area is covered
    #             score += len(track) *2
    #         else:
    #             score -= 7  # Small bonus for looping back too soon
    #     else:
    #         score -= 15  # Strong penalty if it doesn't return to start

    #     # Encourage using all pieces
    #     unused_pieces = total_pieces - len(track)
    #     score -= 2 * unused_pieces  # Each unused piece subtracts from score

    #     #score -= int(area * 0.3)  # Discourage unnecessarily large tracks

    #     # Encourage variety in track types
    #     straights = sum(1 for p in track if p.type == STRAIGHT)
    #     curves = sum(1 for p in track if p.type == CURVE)
    #     #score += curves + straights  # Small reward for diversity

    #     return score

def evaluate_track2(track):

    # each track is rated 0-100
    # 0 being a track with no pieces and 100 being the best track ever

    # points 0 - 50 are for completeness
    # if a track uses all its pieces 


    score = 0
    total_pieces = len(self.root.pieces_left)
    last = track[-1]
    

    # empty track has a score of 0
    if len(track) == 0:
        return score
    
    # if track connects back up (0-30)
    if last.getEnd() == (0,0) and last.rotation == N:
        score += 30

        # percentage of pieces used times by 20
        # amount of pieces used to create the loop (30-50)
        score += (len(track) / total_pieces) * 20

    # add pieces used to the general metric (50-70)
    score += (len(track) / total_pieces) * 20

    return score

class TrackPiece2:
    def __init__(self, type, location, length, rotation):
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation

    def getEnd(self):
        return add(self.location, self.length)
    
    def __lt__(self, other):
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
        return f"{self.type} (Location: {self.location}, Length: {self.length}, Rotation: {self.rotation})"
    
    def __repr__(self):
        return self.__str__()
    

class Junction:
    def __init__(self, type, straight, curve, location, rotation):
        self.type = type
        self.straight = straight
        self.curve = curve
        self.location = location
        self.rotation = rotation
    def getEnds(self):
        return [self.straight.getEnd(), self.curve.getEnd()]
    
    def __str__(self):
        return f"{self.type} JUNCTION @ {self.location} rotation: {self.rotation} \n\t{self.straight}\n\t{self.curve}\n"
    
    def __repr__(self):
        return self.__str__()
    

class BranchPoint:
    def __init__(self, location, rotation):
        # create a branch point using a point and rotation
        self.location = location
        self.rotation = rotation

    def __str__(self):
        return f"BranchPoint @ ({self.location} -> {getAngleAsString(self.rotation)} ({self.rotation}))"
  
    
    def __repr__(self):
        return self.__str__()

                
    

def next_moves3(branchPoint, c_pieces_left, current_track):      # TODO -- alter to create new pieces on junctions as well

    # create a list of all possible moves accompanied with branching points (array of tuple (new_move->TrackPiece, branchpoints->[BranchPoints]))

    # if the node is the root (i.e. branchPoint=None & current_track=[])
    if branchPoint is None and current_track == []:
        return get_starter_moves3(c_pieces_left)

    new_moves = []

    # retrieve branching data
    location = branchPoint.location
    rotation = branchPoint.rotation
    print("branching from:")
    print(branchPoint)

    # it will decide this from what is available -> c_pieces_left
    # using the current branch point return all possible moves accompanied with branch points 

    # if straight piece is available add all possibilities to the list
    if STRAIGHT in c_pieces_left:
        # create a new track piece at the end of the current one 
        proposed_piece = TrackPiece(STRAIGHT, location, translate(rotation), rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            # appends (new_move->TrackPiece, branchpoints->[BranchPoints]) to new_moves
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

    # if curve piece is available add all possibilities to the list
    if CURVE in c_pieces_left:

        # for all right facing curves 
        new_angle = abs((rotation + 45) % 360)
        new_facing = abs((rotation + 90) % 360)
        proposed_piece = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_piece = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

    # if junction piece is available add all possibilities to the list
    if JUNCTION in c_pieces_left:

        # junction pieces are classed into three different categories 
        # to referance which part is being branched off
        # these parts are the split, straight and the curve

        # for all 'SPLIT' possibilities
        # collect curve possiblities as normal and add onto straight

        proposed_straight = TrackPiece(STRAIGHT, location, translate(rotation), rotation)

        # for all right facing split curves 
        new_angle = abs((rotation + 45) % 360)
        new_facing = abs((rotation + 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        proposed_piece = Junction(SPLIT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            # when creating branches create one for the straight and curve
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing split curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        proposed_piece = Junction(SPLIT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        
        # for all 'STRAIGHT' possibilities
        # will be using the same proposed straight from above
        # curve will now come in from the side

        # for all right facing curves
        # change start for curve and rotation

        new_angle = abs((rotation - 90) % 360)
        curve_start = sub(location, translate(new_angle))
        curve_length = abs((rotation - 45) % 360)
        proposed_curve = TrackPiece(CURVE, curve_start, translate(curve_length), rotation)

        proposed_piece = Junction(STRAIGHT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing curves
        new_angle = abs((rotation + 90) % 360)
        curve_start = sub(location, translate(new_angle))
        curve_length = abs((rotation + 45) % 360)
        proposed_curve = TrackPiece(CURVE, curve_start, translate(curve_length), rotation)

        proposed_piece = Junction(STRAIGHT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        
        # for all 'CURVE' possibilities
        # will require a new straight but curve should be simple

        # for all right facing curves
        new_angle = abs((rotation + 45) % 360)
        new_facing = abs((rotation + 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        straight_start = add(location, translate(rotation))
        straight_rotation = abs((rotation + 90) % 360)
        proposed_straight = TrackPiece(STRAIGHT, straight_start, translate(straight_rotation), straight_rotation)

        proposed_piece = Junction(CURVE, proposed_straight, proposed_curve, location, new_facing)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        straight_start = add(location, translate(rotation))
        straight_rotation = abs((rotation - 90) % 360)
        proposed_straight = TrackPiece(STRAIGHT, straight_start, translate(straight_rotation), straight_rotation)

        proposed_piece = Junction(CURVE, proposed_straight, proposed_curve, location, new_facing)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track[:-1]) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

    # print("-", len(new_moves), "new moves from", current_piece)
    # for move in new_moves:
    #     print(move)
    # print()

    return new_moves


def createBranches(new_piece, current_track):
    # create an array of branches based off how many ends of are free (no piece there)
    # start by getting all available ends then checking if they are free
    # by checking the point off all existing points

    branchPoints = []

    # collect branch points from junction pieces
    if isinstance(new_piece, Junction):
        # for the split create a new branch point on the end of straight and curve
        if new_piece.type == SPLIT:
            if pointLookUp(new_piece.straight.getEnd(), current_track) is None:
                branchPoints.append(BranchPoint(new_piece.straight.getEnd(), new_piece.straight.rotation))
            if pointLookUp(new_piece.curve.getEnd(), current_track) is None:
                branchPoints.append(BranchPoint(new_piece.curve.getEnd(), new_piece.curve.rotation))
            
        # for the straight junction create one for the straight and the one for the curve that faces away
        # since the curve points in the same direction as the straight we will take the reverse direction and start point
        elif new_piece.type == STRAIGHT:
            if pointLookUp(new_piece.straight.getEnd(), current_track) is None:
                branchPoints.append(BranchPoint(new_piece.straight.getEnd(), new_piece.straight.rotation))
            if pointLookUp(new_piece.curve.location, current_track) is None:
                print("straight junction curve branchpoint")
                print(BranchPoint(new_piece.curve.location, flip(getStartRotation(new_piece.curve))))
                branchPoints.append(BranchPoint(new_piece.curve.location, flip(getStartRotation(new_piece.curve))))

        # for the curve junction create a branch point for the curve part as normal
        # for the straight part we will need to give it the reverse (start) branch point
        elif new_piece.type == CURVE:
            if pointLookUp(new_piece.straight.location, current_track) is None:
                branchPoints.append(BranchPoint(new_piece.straight.location, flip(getStartRotation(new_piece.straight))))
            if pointLookUp(new_piece.curve.getEnd(), current_track) is None:
                branchPoints.append(BranchPoint(new_piece.curve.getEnd(), new_piece.curve.rotation))
    else:
        # collect branch points from straight and curve (should only be 1)
        if pointLookUp(new_piece.getEnd(), current_track) is None:
            branchPoints.append(BranchPoint(new_piece.getEnd(), new_piece.rotation))

    # returns a list of new branching points to be returned to next states
    return branchPoints


def pointLookUp(point, track):
    # search every piece for a certain point
    # if you get a hit return the piece otherwise return none
    for piece in track:
        if piece.location == point:
                return piece
        if isinstance(piece, Junction):
            for end in piece.getEnds:
                if end == point:
                    return piece
        else:
            if piece.getEnd() == point:
                return piece
    
    # if no tracks produce a hit return None
    return None


def checkOverlap(new_piece, current_track):

    # if proposed piece is a junction unpack to check for individual parts
    if isinstance(new_piece, Junction):
        junc_straight = new_piece.straight
        junc_curve = new_piece.curve
        return checkOverlap(junc_straight, current_track) or checkOverlap(junc_curve, current_track)
    
    # check the proposed piece with every part of the track 
    # (excluding the branching piece, usually the last piece)
    for track_piece in current_track:
        if checkClipping(new_piece, track_piece):
            return True
        
    return False


def checkClipping(new_piece, track_piece):

    # if we are checking against a junction un-pack and check each part seperately
    if isinstance(track_piece, Junction):
        return checkClipping(new_piece, track_piece.straight) or checkClipping(new_piece, track_piece.curve)
    
    # some things we want to do here:
    #   - we want to report any tracks that intersect
    #   - if a track intersects we should check if it connects up with that piece i.e. : x--->x---> or x---><---x
    #   - if it does intersect and doesnt connect then return True for clipping
    
    # collect points for the proposed piece (start, end)
    p1, q1 = new_piece.location, new_piece.getEnd()
    # collect the points for the track piece (start, end)
    p2, q2 = track_piece.location, track_piece.getEnd()

    # if the track intersects check for a valid connection
    if doIntersect(p1, q1, p2, q2):

        # if proposed piece end == track piece start
        # and proposed piece end rotation == track piece start rotation
        if q1 == p2 and new_piece.rotation == getStartRotation(track_piece):
            # allow a track to be placed as it connects up
            # (its allowed by saying it doesnt clip)
            return False

        # if proposed piece end == track piece end
        # if proposed piece start != track piece start
        # if proposed piece end rotation == track piece end rotation flipped
        if q1 == q2 and p1 != p2 and new_piece.rotation == flip(track_piece.rotation):
            # allow a track to be placed as it connects up
            # (its allowed by saying it doesnt clip)
            return False
        
        # if the there is no valid connection then report clipping
        return True


    return False


def getStartRotation(track_piece):
    # this function is for calculating the entry direction for a track piece
    if isinstance(track_piece, Junction):
        if track_piece.type == SPLIT or track_piece.type == STRAIGHT:
            return getStartRotation(track_piece.straight)
        else:
            return getStartRotation(track_piece.curve)
        
    # if its straight the start rotation will be the same as the end rotation(known as rotation)
    if track_piece.type == STRAIGHT:
        return track_piece.rotation
    # if the track is a curve the we will need to calculate the rotation using coords
    else:
        midpoint = getCurveMidPoint(track_piece)
        # translating the midpoint - start vector will give us the start rotation of a curve
        return translateV(sub(midpoint, track_piece.location)) 


def getCurveMidPoint(track_piece):
    # must be a curve!
    if track_piece.type != CURVE or isinstance(track_piece, Junction):
        print("track piece is not a curve! - cannot get midpoint")
        return False
    return sub(track_piece.getEnd(), translate(track_piece.rotation))




def checkOverlap2(new_piece, current_track):
    # function that will check to see if the new piece overlaps any of the current track
    # returns false if the proposed piece overlaps onto any existing track

    # complete 2 checks, one for normal pieces and one for junctions (they contain 2 pieces)
    if isinstance(new_piece, Junction):

        # collect points for the straight sp1 = square point 1, cp1 = curve point 1
        sp1, sq1 = new_piece.straight.location, new_piece.straight.getEnd()
        cp1, cq1 = new_piece.curve.location, new_piece.curve.getEnd()

        # if the proposed piece is for the origin it is overlapping
        if (sp1 == (0,0)):
            return True
        
        # iterate through each section of track and check for both curve and straight
        for track in current_track:

            # collect the line segment / points
            p2, q2 = track.location, track.getEnd()

            # if it is the first piece clip it a little
            # this is to allow tracks to end on origin
            if p2 == (0,0):
                p2 = (0,0.1)

            # check instersect for straight
            if doIntersect(sp1, sq1, p2, q2):
                return True
            # check intersect for curve
            if doIntersect(cp1, cq1, p2, q2):
                return True

    else: # check for normal pieces
        # get proposed new piece coordinates
        p1, q1 = new_piece.location, new_piece.getEnd()

        # if the proposed piece is for the origin it is overlapping
        if (p1 == (0,0)):
            return True
        
        # iterate through each section of track
        for track in current_track:

            # collect the line segment / points
            p2, q2 = track.location, track.getEnd()

            # if it is the first piece clip it a little
            # this is to allow tracks to end on origin
            if p2 == (0,0):
                p2 = (0,0.1)

            if doIntersect(p1, q1, p2, q2):
                return True
        
    return False


def get_starter_moves3(pieces):
    # this function is for establishing all the starter moves and branching points possible 
    # for the search algorithm. We will start with just each piece type facing north to save
    # time hard coding everything.

    # create a list for all elligible starting moves
    starter_moves = []

    # for all move types check if available then create starting pieces
    if STRAIGHT in pieces:
        # first straight added will be facing North and branchpoints for it will be manually created
        start_move = TrackPiece(STRAIGHT, (0,0), UP, N)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

    if CURVE in pieces:
        # for right facing curve starting at (0,0)
        start_move = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        # for left facing curve starting at (0,0)
        start_move = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

    if JUNCTION in pieces:
        # create north facing split junction with east facing curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        start_move = Junction(SPLIT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        #create north facing split junction with west facing curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        start_move = Junction(SPLIT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        # create north facing straight junction with right starting curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (1,0), add(UP, LEFT), N)
        start_move = Junction(STRAIGHT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.location, E))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        # create north facing straight junction with left starting curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (-1,0), add(UP, RIGHT), N)
        start_move = Junction(STRAIGHT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.location, W))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        # create east facing curve junction at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,1), RIGHT, E)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        start_move = Junction(CURVE, proposed_straight, proposed_curve, (0,0), E)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.location, W))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))

        # create west facing curve junction at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,1), LEFT, W)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        start_move = Junction(CURVE, proposed_straight, proposed_curve, (0,0), W)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.location, E))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        starter_moves.append((start_move, branchPoints))
        
    return starter_moves





# pieces = [STRAIGHT,
#           STRAIGHT,
#           STRAIGHT,
#           STRAIGHT,
#           CURVE,
#           CURVE,
#           CURVE,
#           CURVE,
#           JUNCTION]

# track = []
# track.append(TrackPiece(STRAIGHT, (0,0), UP, N))
# track.append(TrackPiece(STRAIGHT, (0,1), UP, N))
# track.append(TrackPiece(CURVE, (0,2), add(UP,RIGHT), E))
# track.append(TrackPiece(CURVE, (1,3), add(DOWN,RIGHT), S))

# track2 = []
# track2.append(TrackPiece(STRAIGHT, (0,2), UP, N))
# track2.append(TrackPiece(CURVE, (0,3), add(UP,RIGHT), E))
# track2.append(TrackPiece(CURVE, (1,4), add(DOWN,RIGHT), S))
# track2.append(TrackPiece(CURVE, (2,3), add(DOWN,LEFT), W))
# track2.append(TrackPiece(STRAIGHT, (0,0), UP, N))

# track = track
# bpoint = BranchPoint(track[-1].getEnd(), track[-1].rotation)

# c = TrackPiece(CURVE, (0,3), (1,-1), E)
# print(flip(getStartRotation(c)))
# show_track([c])

# for (move, branchingPoints) in next_moves3(bpoint, pieces, track):
#     print(move)
#     print(branchingPoints)
#     show_track(track + [move])

# straight = TrackPiece(STRAIGHT, (0,0), UP, N)
# curve = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
# junc = Junction(SPLIT, straight, curve, (0,0), N)
# junc2 = Junction(STRAIGHT, straight, TrackPiece(CURVE, (-1,0), add(UP,RIGHT), N), (0,0), N)
# junc3 = Junction(CURVE, TrackPiece(STRAIGHT, (0,1), RIGHT, E), curve, (0,0), E)

# straightInWay = TrackPiece(STRAIGHT, (0,1), UP, N)
# straightInWay2 = TrackPiece(STRAIGHT, (1,1), RIGHT, E)

# piece = junc

#print(piece)

# for branchPoint in createBranches(piece, [straightInWay, straightInWay2]):
#     print(branchPoint)



