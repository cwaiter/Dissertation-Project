import numpy as np
import math
from collections import defaultdict
import networkx as nx
import random
import matplotlib.cm as cm
import matplotlib.pyplot as plt
import matplotlib.cbook as cbook
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle
from track_display_utilities import * 


# constants
STRAIGHT = "straight"
CURVE = "curve"

# junction types:
JUNCTION = "junction"
SPLIT = "split"
# STRAIGHT JUNCTION - will use straight constant
# CURVE JUNCTION - will use curve constant

N = 0
E = 90
S = 180
W = 270
# direction vectors
UP    = (0, +1)
DOWN  = (0, -1)
LEFT  = (-1, 0)
RIGHT = (+1, 0)

def removeFromPieces(pieces_left, piece):
    #function for removing the type from pieces left
    while pieces_left != []:
        if isinstance(piece, Junction):
            pieces_left.remove(JUNCTION)
        else:
            pieces_left.remove(piece.type)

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

# rudimentary function for displaying a track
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

    verts.append((0,0))
    codes.append(Path.CLOSEPOLY)

    path = Path(verts, codes)
    patch = PathPatch(path, facecolor ='none') 
    
    fig, ax = plt.subplots(figsize=(6,5)) 

    ax.add_patch(patch)
    ax.add_patch(Circle((0,0), radius=0.1, facecolor='red'))

    ax.set_xlim(-6 - 0.1, 6 + 0.1)
    ax.set_ylim(-6 - 0.1, 6 + 0.1)
    
    plt.show(block=True) 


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
        
        # this is if it clips the track piece it is branching from
        if p1 == q2 and track_piece.rotation == getStartRotation(new_piece):
            return False
        
        if p1 == p2 and flip(getStartRotation(track_piece)) == getStartRotation(new_piece):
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


#### ------------------------------------------- next states ------------------------------------------------------------
def next_moves(branchPoint, c_pieces_left, current_track):      # TODO -- alter to create new pieces on junctions as well

    # create a list of all possible moves accompanied with branching points (array of tuple (new_move->TrackPiece, branchpoints->[BranchPoints]))

    # if the node is the root (i.e. branchPoint=None & current_track=[])
    if branchPoint is None and current_track == []:
        return get_starter_moves(c_pieces_left) 
    
    new_moves = []

    # retrieve branching data
    location = branchPoint.location
    rotation = branchPoint.rotation

    # it will decide this from what is available -> c_pieces_left
    # using the current branch point return all possible moves accompanied with branch points

    # if straight piece is available add all possibilities to the list
    if STRAIGHT in c_pieces_left:
        # create a new track piece at the end of the current one 
        proposed_piece = TrackPiece(STRAIGHT, location, translate(rotation), rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track) is False:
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
        if checkOverlap(proposed_piece, current_track) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_piece = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track) is False:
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
        if checkOverlap(proposed_piece, current_track) is False:
            # when creating branches create one for the straight and curve
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing split curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        proposed_piece = Junction(SPLIT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track) is False:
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
        if checkOverlap(proposed_piece, current_track) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

        # for all left facing curves
        new_angle = abs((rotation + 90) % 360)
        curve_start = sub(location, translate(new_angle))
        curve_length = abs((rotation + 45) % 360)
        proposed_curve = TrackPiece(CURVE, curve_start, translate(curve_length), rotation)

        proposed_piece = Junction(STRAIGHT, proposed_straight, proposed_curve, location, rotation)

        # check there is no overlap with existing track
        if checkOverlap(proposed_piece, current_track) is False:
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
        if checkOverlap(proposed_piece, current_track) is False:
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
        if checkOverlap(proposed_piece, current_track) is False:
            branches = createBranches(proposed_piece, current_track)
            new_moves.append((proposed_piece, branches))

    # print("-", len(new_moves), "new moves from", current_piece)
    # for move in new_moves:
    #     print(move)
    # print()

    return new_moves


def get_starter_moves(pieces):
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
        if isinstance(piece, Junction):
            if piece.straight.location == point:
                return piece
            if piece.straight.getEnd() == point:
                return piece
            if piece.curve.location == point:
                return piece
            if piece.curve.getEnd() == point:
                return piece

        elif piece.location == point:
                return piece

        else:
            if piece.getEnd() == point:
                return piece
    
    # if no tracks produce a hit return None
    return None

#### --------------------------------------------------------------------------------------------------------------


# track piece representation
class TrackPiece:
    def __init__(self, type, location, length, rotation):
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation

    def getEnd(self):
        # quick function to locate the end point of a track piece
        return add(self.location, self.length)
    
    def __eq__(self, other):
        if isinstance(other, TrackPiece):
            return self.type == other.type and self.location == other.location and self.length == self.length and self.rotation == self.rotation
        return False
    
    def __lt__(self, other):
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
        return f"{self.type}, {self.location}, {self.length}, {getAngleAsString(self.rotation)} ({self.rotation})"
    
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
        return f"{self.type} JUNCTION @ {self.location} rotation: {getAngleAsString(self.rotation)} ({self.rotation}) \n\t{self.straight}\n\t{self.curve}"
    
    def __repr__(self):
        return self.__str__()

class BranchPoint:
    def __init__(self, location, rotation):
        # create a branch point using a point and rotation
        self.location = location
        self.rotation = rotation

    def __eq__(self, other):
        if isinstance(other, BranchPoint):
            return self.location == other.location and self.rotation == other.rotation
        else: 
            return False

    def __str__(self):
        return f"BranchPoint @ ({self.location} -> {getAngleAsString(self.rotation)} ({self.rotation}))"
    
    def __repr__(self):
        return self.__str__()

# MCTS class and MCTS node taken from Aditya Singh Rana project and adapted
class MCTSNode:
    def __init__(self, pieces_left, piece, branchPoints=None, parent=None):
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

    def count_states(self, include_root: bool = True) -> int:
        """Count all nodes (states) reachable from this node."""
        count = 0
        stack = [self]
        while stack:
            node = stack.pop()
            count += 1
            stack.extend(node.children)

        if include_root:
            return count
        return max(0, count - 1)
    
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


class MCTS:
    def __init__(self, pieces, Cval=math.sqrt(2), trackMultiplier=49, branchMultiplier=30, loopMultipler=21):
        self.pieces = pieces
        self.Cval = Cval
        self.Tmult = trackMultiplier
        self.Bmult = branchMultiplier
        self.Lmult = loopMultipler
        self.max_length = 0
        self.root = MCTSNode(pieces, None)
        self.best_track = []
        self.finished_tracks = []

    def search(self, iterations=10000):
        for _ in range(iterations):
            node = self.select_node(self.root)
            reward = self.simulate(node)
            self.backpropagate(node, reward)

    def select_node(self, node):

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

    def expand(self, node):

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
                else:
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


    def simulate(self, node, show=None):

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
    

    def evaluate_track(self, track, branchPoints=None, verbose=None):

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


def main(pieces):
    print("Starting MCTS with pieces: ")
    print_track(pieces)
    # simple main program to act as a driver for the MCTS class
    # takes a list of pieces which are defined below
    # empty list will crash bc of the show_track function

    mcts = MCTS(pieces)
    mcts.search(30000)
    best_track = mcts.find_best_track()
    print("best track!")
    just_pieces = []
    print("track:")
    for piece in best_track:
        print(piece)
        just_pieces.append(piece.piece)


    print_track(just_pieces)
    print(mcts.evaluate_track(just_pieces, branchPoints=best_track[-1].branchPoints, verbose=True))
    print(f"{mcts.root.count_states()} total nodes in tree")
    show_track(just_pieces)
    
def print_track(track):
    for p in track:
        print(p)


    ### this is a list of available pieces to choose from 
    ### - so far only STRAIGHT and CURVE have been implemented (as constants)
    ### feel free to change it
    
# pieces = [
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     CURVE,
#     CURVE,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     CURVE,
#     CURVE,
# ]

pieces2 = [
    JUNCTION,
    JUNCTION,
    JUNCTION,
    JUNCTION,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
]

piece_choices = [STRAIGHT, CURVE]

n_no = 20
s_no = random.randint(4, n_no-4)
c_no = n_no - s_no

random_pieces = ([STRAIGHT] * s_no) + ([CURVE] * c_no)

#main(pieces2)

def test_expand(pieces):

    mcts = MCTS(pieces)
    print(mcts.root)
    mcts.expand(mcts.root)

    node = random.choice(mcts.root.children)

    print(node)
    print("created children: ")

    mcts.expand(node)

    for child in node.children:
        print(child)
        show_track(mcts.getTrackSoFar(child) + [child.piece])


def test_simulate(pieces):
    mcts = MCTS(pieces)
    print(mcts.root)
    mcts.expand(mcts.root)

    node = mcts.root.children[0]
    print("score: ", mcts.simulate(node, show=True))


#test_expand(pieces2)

#test_simulate(pieces2)

main(pieces2)

#print(random_pieces.count(STRAIGHT), " STRAIGHT")
#print(random_pieces.count(CURVE), " CURVE")


# run main program
#main(pieces2)

# draw some graphs of evaluation data 
# compare with different c values

# 1) initial analysis of goal scores
# 20 check number of nodes created against theoretical nodes for game tree
