import cProfile
import math
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle
from collections import Counter
import os

from TrackLayoutV4.Classes.Action import Action
from TrackLayoutV4.Classes.Junction import Junction
from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.Classes.BranchPoint import BranchPoint
from TrackLayoutV4.Classes.MCTS import MCTS
from TrackLayoutV4.track_display_utilities import add, do_bounding_boxes_intersect, doIntersect, flip, isHorizontal, sub, translate, translateV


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

def removeFromPieces(pieces_left: list[str], piece: TrackPiece | Junction) -> None:
    #function for removing the type from pieces left
    while pieces_left != []:
        if isinstance(piece, Junction):
            pieces_left.remove(JUNCTION)
        else:
            pieces_left.remove(piece.type)

def draw_straight(piece: TrackPiece) -> tuple[list[tuple[float, float]], list[int]]:
    # return draw codes for a straight piece
    # returns the verts and codes for a straight piece
    return [piece.location, piece.getEnd()], [Path.MOVETO, Path.LINETO]

def draw_curve(piece: TrackPiece) -> tuple[list[tuple[float, float]], list[int]]:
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

def draw_dividers(piece: TrackPiece) -> tuple[list[tuple[float, float]], list[int]]:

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
def show_track(track: list[TrackPiece | Junction]) -> None:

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


def checkOverlap(new_piece: TrackPiece | Junction, current_track: list[TrackPiece | Junction]) -> bool:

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


def checkClipping(new_piece: TrackPiece | Junction, track_piece: TrackPiece | Junction) -> bool:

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

    if not do_bounding_boxes_intersect(new_piece.get_bounding_box(), track_piece.get_bounding_box()):
        return False  # Can't intersect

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


def getStartRotation(track_piece: TrackPiece | Junction) -> float:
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


def getCurveMidPoint(track_piece: TrackPiece) -> tuple[float, float]:
    # must be a curve!
    if track_piece.type != CURVE or isinstance(track_piece, Junction):
        print("track piece is not a curve! - cannot get midpoint")
        pass
    return sub(track_piece.getEnd(), translate(track_piece.rotation))


#### ------------------------------------------- next states ------------------------------------------------------------
def next_moves(branchPoint: BranchPoint | None, c_pieces_left: list[str], current_track: list[TrackPiece | Junction]) -> list[Action]:

    # create a list of all possible moves accompanied with branching points (array of tuple (new_move->TrackPiece, branchpoints->[BranchPoints]))

    # if the node is the root (i.e. branchPoint=None & current_track=[])
    if branchPoint is None or current_track == []:
        return get_starter_moves(c_pieces_left) 
    
    new_moves: list[Action] = []
    seen_signatures: set[tuple] = set()

    # retrieve branching data
    location = branchPoint.location
    rotation = branchPoint.rotation

    last_piece_type = current_track[-1].type
    second_last_piece_type = current_track[-2].type if len(current_track) > 1 else None

    def score_action(action: Action) -> float:
        # Favor fewer new branches and endpoints closer to existing track points.
        score = -len(action.branchPoints)
        track_points: list[tuple[float, float]] = []
        for piece in current_track:
            if isinstance(piece, Junction):
                track_points.append(piece.straight.location)
                track_points.append(piece.straight.getEnd())
                track_points.append(piece.curve.location)
                track_points.append(piece.curve.getEnd())
            else:
                track_points.append(piece.location)
                track_points.append(piece.getEnd())
        if track_points and action.branchPoints:
            distances = []
            for bp in action.branchPoints:
                distances.append(min(math.dist(bp.location, p) for p in track_points))
            score -= sum(distances) / len(distances)
        return score

    def add_move_if_no_overlap(proposed_piece: TrackPiece | Junction, current_track: list[TrackPiece | Junction]) -> None:
        if checkOverlap(proposed_piece, current_track) is False:
            branches = createBranches(proposed_piece, current_track)
            action = Action(proposed_piece, branches)
            sig = proposed_piece.get_piece_signature()
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                new_moves.append(action)

    # it will decide this from what is available -> c_pieces_left
    # using the current branch point return all possible moves accompanied with branch points

    # if straight piece is available add all possibilities to the list
    if STRAIGHT in c_pieces_left:
        # create a new track piece at the end of the current one 
        if second_last_piece_type != STRAIGHT: # ensure we don't add three consecutive straights
            proposed_piece = TrackPiece(STRAIGHT, location, translate(rotation), rotation)
            add_move_if_no_overlap(proposed_piece, current_track)

    # if curve piece is available add all possibilities to the list
    if CURVE in c_pieces_left:
        #Ensure we don't add three consecutive curves
        if second_last_piece_type != CURVE:
            # for all right facing curves 
            new_angle = abs((rotation + 45) % 360)
            new_facing = abs((rotation + 90) % 360)
            proposed_piece = TrackPiece(CURVE, location, translate(new_angle), new_facing)
            add_move_if_no_overlap(proposed_piece, current_track)

            # for all left facing curves
            new_angle = abs((rotation - 45) % 360)
            new_facing = abs((rotation - 90) % 360)
            proposed_piece = TrackPiece(CURVE, location, translate(new_angle), new_facing)
            add_move_if_no_overlap(proposed_piece, current_track)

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
        add_move_if_no_overlap(proposed_piece, current_track)

        # for all left facing split curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        proposed_piece = Junction(SPLIT, proposed_straight, proposed_curve, location, rotation)
        add_move_if_no_overlap(proposed_piece, current_track)

        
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
        add_move_if_no_overlap(proposed_piece, current_track)

        # for all left facing curves
        new_angle = abs((rotation + 90) % 360)
        curve_start = sub(location, translate(new_angle))
        curve_length = abs((rotation + 45) % 360)
        proposed_curve = TrackPiece(CURVE, curve_start, translate(curve_length), rotation)

        proposed_piece = Junction(STRAIGHT, proposed_straight, proposed_curve, location, rotation)
        add_move_if_no_overlap(proposed_piece, current_track)

        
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
        add_move_if_no_overlap(proposed_piece, current_track)

        # for all left facing curves
        new_angle = abs((rotation - 45) % 360)
        new_facing = abs((rotation - 90) % 360)
        proposed_curve = TrackPiece(CURVE, location, translate(new_angle), new_facing)

        straight_start = add(location, translate(rotation))
        straight_rotation = abs((rotation - 90) % 360)
        proposed_straight = TrackPiece(STRAIGHT, straight_start, translate(straight_rotation), straight_rotation)

        proposed_piece = Junction(CURVE, proposed_straight, proposed_curve, location, new_facing)
        add_move_if_no_overlap(proposed_piece, current_track)

    return new_moves


def get_starter_moves(pieces: list[str]) -> list[Action]:
    # this function is for establishing all the starter moves and branching points possible 
    # for the search algorithm. We will start with just each piece type facing north to save
    # time hard coding everything.

    # create a list for all elligible starting moves
    starter_moves: list[Action] = []
    seen_signatures: set = set()
    available_piece_types = set(pieces)

    if len(available_piece_types) == 0:
        print("no pieces to start with!")
        return starter_moves

    def add_starter_if_unique(action: Action) -> None:
        """Add starter move if its signature hasn't been seen before"""
        sig = action.piece.get_piece_signature()
        if sig not in seen_signatures:
            seen_signatures.add(sig)
            starter_moves.append(action)

    # for all move types check if available then create starting pieces
    if STRAIGHT in available_piece_types:
        # first straight added will be facing North and branchpoints for it will be manually created
        start_move = TrackPiece(STRAIGHT, (0,0), UP, N)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))
    
    if CURVE in available_piece_types:
        # for right facing curve starting at (0,0)
        start_move = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        # for left facing curve starting at (0,0)
        start_move = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        branchPoints = []
        branchPoints.append(BranchPoint(start_move.getEnd(), start_move.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

    # We don't want to add a junction as the first piece if it can be avoided since it will create a lot of branches and increase the search space significantly, 
    # so we will only add junctions as starter moves if they are the only piece type available.
    if available_piece_types != {JUNCTION}:
        return starter_moves

    if JUNCTION in available_piece_types:
        # create north facing split junction with east facing curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        start_move = Junction(SPLIT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        #create north facing split junction with west facing curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        start_move = Junction(SPLIT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        # create north facing straight junction with right starting curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (1,0), add(UP, LEFT), N)
        start_move = Junction(STRAIGHT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.location, E))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        # create north facing straight junction with left starting curve at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,0), UP, N)
        proposed_curve = TrackPiece(CURVE, (-1,0), add(UP, RIGHT), N)
        start_move = Junction(STRAIGHT, proposed_straight, proposed_curve, (0,0), N)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.getEnd(), proposed_straight.rotation))
        branchPoints.append(BranchPoint(proposed_curve.location, W))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        # create east facing curve junction at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,1), RIGHT, E)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, RIGHT), E)
        start_move = Junction(CURVE, proposed_straight, proposed_curve, (0,0), E)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.location, W))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))

        # create west facing curve junction at (0,0)
        proposed_straight = TrackPiece(STRAIGHT, (0,1), LEFT, W)
        proposed_curve = TrackPiece(CURVE, (0,0), add(UP, LEFT), W)
        start_move = Junction(CURVE, proposed_straight, proposed_curve, (0,0), W)
        branchPoints = []
        branchPoints.append(BranchPoint(proposed_straight.location, E))
        branchPoints.append(BranchPoint(proposed_curve.getEnd(), proposed_curve.rotation))
        branchPoints.append(BranchPoint((0,0), S))
        add_starter_if_unique(Action(start_move, branchPoints))
        
    return starter_moves


def createBranches(new_piece: TrackPiece | Junction, current_track: list[TrackPiece | Junction]) -> list[BranchPoint]:
    # create an array of branches based off how many ends of are free (no piece there)
    # start by getting all available ends then checking if they are free
    # by checking the point off all existing points

    branchPoints: list[BranchPoint] = []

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


def pointLookUp(point: tuple[float, float], track: list[TrackPiece | Junction]) -> TrackPiece | Junction | None:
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
    
def print_track(track: list):
    for p in track:
        print(p)


    ### this is a list of available pieces to choose from 
    ### - so far only STRAIGHT and CURVE have been implemented (as constants)

def main(iterations: int, profiler_file_name: str | None = None, dot_file_name: str | None = None) -> None:
    if profiler_file_name:
        profiler = cProfile.Profile()
        profiler.enable()
        
    pieces = [
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        STRAIGHT,
        CURVE,
        CURVE,
        CURVE,
        CURVE,       
        CURVE,
        CURVE,
        CURVE,
        CURVE,
        JUNCTION,
        JUNCTION,
        JUNCTION,
        JUNCTION,
    ]

    count = Counter(pieces)

    print("Starting MCTS with pieces: ")
    
    for piece_type, qty in count.items():
        print(f"{piece_type}: {qty}")

    # simple main program to act as a driver for the MCTS class
    # takes a list of pieces which are defined below
    # empty list will crash bc of the show_track function

    MCTS.build_values(pieces)
    MCTS.search(iterations)
    best_track_node_path = MCTS.find_best_track()

    if len(best_track_node_path) == 0:
        print("no track found!")
        return

    print("best track!")

    best_track = [node.piece for node in best_track_node_path if node.piece is not None]
    MCTS.evaluate_track(best_track, root_pieces=pieces, branchPoints=best_track_node_path[-1].branchPoints if best_track_node_path else [], verbose=True)

    just_pieces = []
    # print("track:")
    for piece in best_track:
        #print(piece)
        just_pieces.append(piece)

    print(f"Percentage of pieces used: {(len(just_pieces) / len(pieces)) * 100}%")

    print(f"Root node has {len(MCTS.root.children)} children")

    if profiler_file_name:
        profiler.disable()
        prof_base_path = f'TrackLayoutV4/ProfilerResults/Modified/'
        
        # Count existing .prof files and create numbered filename, so we don't overwrite
        prof_files = [f for f in os.listdir(prof_base_path) if f.endswith('.prof')]
        count = len(prof_files)
        prof_filename = f'{count+1}-{profiler_file_name}-{iterations}Iterations.prof'
        prof_path = os.path.join(prof_base_path, prof_filename)
        
        profiler.dump_stats(prof_path)

    if dot_file_name:
        chosen_path = best_track_node_path[-1].path if best_track_node_path else None
        MCTS.root.write_tree_to_dot(output_path=os.path.join("TrackLayoutV4/GraphViz/", dot_file_name), highlight_path=chosen_path)
    # print_track(just_pieces)
    # print(MCTS.evaluate_track(just_pieces, branchPoints=best_track[-1].branchPoints, verbose=True))
    show_track(just_pieces)

if __name__ == "__main__":
    main(20000, dot_file_name="NoStartJunctionsTop10Moves.dot")