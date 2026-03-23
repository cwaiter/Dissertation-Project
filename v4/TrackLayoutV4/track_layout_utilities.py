import math
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle

from Classes.Action import Action
from Classes.Junction import Junction
from Classes.TrackPiece import TrackPiece
from Classes.BranchPoint import BranchPoint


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
    """Remove all occurrences of a piece type from the remaining-piece pool.

    :param pieces_left: Mutable list of piece-type names still available.
    :param piece: Piece instance whose type should be removed.
    :type pieces_left: list[str]
    :type piece: TrackPiece | Junction
    :returns: ``None``. The input list is modified in place.
    :rtype: None
    """
    #function for removing the type from pieces left
    while pieces_left != []:
        if isinstance(piece, Junction):
            pieces_left.remove(JUNCTION)
        else:
            pieces_left.remove(piece.type)

def draw_straight(piece: TrackPiece) -> tuple[list[tuple[float, float]], list[int]]:
    """Build Matplotlib path data for a straight track segment.

    :param piece: Straight track piece to convert into drawing primitives.
    :type piece: TrackPiece
    :returns: Tuple ``(verts, codes)`` for a ``matplotlib.path.Path``.
    :rtype: tuple[list[tuple[float, float]], list[int]]
    """
    # return draw codes for a straight piece
    # returns the verts and codes for a straight piece
    return [piece.location, piece.getEnd()], [Path.MOVETO, Path.LINETO]

def draw_curve(piece: TrackPiece) -> tuple[list[tuple[float, float]], list[int]]:
    """Build Matplotlib path data for a curved track segment.

    :param piece: Curved track piece to convert into drawing primitives.
    :type piece: TrackPiece
    :returns: Tuple ``(verts, codes)`` containing quadratic curve control data.
    :rtype: tuple[list[tuple[float, float]], list[int]]
    """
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
    """Create lane-divider line segments for a piece.

    Junctions are unpacked and processed piece-by-piece.

    :param piece: Track piece or junction to generate divider strokes for.
    :type piece: TrackPiece | Junction
    :returns: Tuple ``(verts, codes)`` for divider drawing commands.
    :rtype: tuple[list[tuple[float, float]], list[int]]
    """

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
    """Render a full track layout in a Matplotlib window.

    :param track: Ordered list of track elements to draw.
    :type track: list[TrackPiece | Junction]
    :returns: ``None``.
    :rtype: None
    """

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

    # Calculate track bounds from vertices and auto-zoom
    if verts:
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        # Add padding
        padding = 0.5
        ax.set_xlim(min_x - padding, max_x + padding)
        ax.set_ylim(min_y - padding, max_y + padding)
    
    # Set equal aspect ratio to prevent distortion and scaling
    ax.set_aspect('equal', adjustable='box')
    
    plt.show(block=True) 


def checkOverlap(new_piece: TrackPiece | Junction, current_track: list[TrackPiece | Junction]) -> bool:
    """Check whether a proposed piece overlaps any piece in the track.

    :param new_piece: Candidate piece to place.
    :param current_track: Existing placed track pieces.
    :type new_piece: TrackPiece | Junction
    :type current_track: list[TrackPiece | Junction]
    :returns: ``True`` if an invalid overlap/clipping is found, else ``False``.
    :rtype: bool
    """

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
    """Validate pairwise geometric compatibility of two pieces.

    Intersections that represent legal end-to-end connections are allowed;
    all other intersections are treated as clipping.

    :param new_piece: Candidate piece being placed.
    :param track_piece: Existing piece already on the track.
    :type new_piece: TrackPiece | Junction
    :type track_piece: TrackPiece | Junction
    :returns: ``True`` if pieces clip illegally, else ``False``.
    :rtype: bool
    """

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
    """Compute the entry direction of a track piece.

    :param track_piece: Piece or junction whose start-facing rotation is needed.
    :type track_piece: TrackPiece | Junction
    :returns: Entry rotation in degrees in ``[0, 360]``.
    :rtype: float
    """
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
    """Return the quadratic-curve midpoint/control point for a curve piece.

    :param track_piece: Curved track piece.
    :type track_piece: TrackPiece
    :returns: Midpoint/control-point coordinate used when drawing the curve.
    :rtype: tuple[float, float]
    """
    # must be a curve!
    if track_piece.type != CURVE or isinstance(track_piece, Junction):
        print("track piece is not a curve! - cannot get midpoint")
        pass
    return sub(track_piece.getEnd(), translate(track_piece.rotation))


#### ------------------------------------------- next states ------------------------------------------------------------
def next_moves(branchPoint: BranchPoint | None, c_pieces_left: list[str], current_track: list[TrackPiece | Junction]) -> list[Action]:
    """Enumerate valid next actions from a branch point.

    :param branchPoint: Branch location and orientation to expand from.
    :param c_pieces_left: Piece-type inventory still available.
    :param current_track: Track built so far.
    :type branchPoint: BranchPoint | None
    :type c_pieces_left: list[str]
    :type current_track: list[TrackPiece | Junction]
    :returns: List of valid actions (piece placement plus resulting branches).
    :rtype: list[Action]
    """

    # create a list of all possible moves accompanied with branching points (array of tuple (new_move->TrackPiece, branchpoints->[BranchPoints]))

    # if the node is the root (i.e. branchPoint=None & current_track=[])
    if branchPoint is None or current_track == []:
        return get_starter_moves(c_pieces_left) 
    
    new_moves: list[Action] = []
    seen_signatures: set[tuple] = set()

    # retrieve branching data
    location = branchPoint.location
    rotation = branchPoint.rotation

    def add_move_if_no_overlap(proposed_piece: TrackPiece | Junction, current_track: list[TrackPiece | Junction]) -> None:
        """Append a move if it is valid and not a duplicate signature.

        :param proposed_piece: Candidate piece to evaluate.
        :param current_track: Existing track state for collision checks.
        :type proposed_piece: TrackPiece | Junction
        :type current_track: list[TrackPiece | Junction]
        :returns: ``None``. Appends to ``new_moves`` when valid.
        :rtype: None
        """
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
        #if second_last_piece_type != STRAIGHT: # ensure we don't add three consecutive straights
        proposed_piece = TrackPiece(STRAIGHT, location, translate(rotation), rotation)
        add_move_if_no_overlap(proposed_piece, current_track)

    # if curve piece is available add all possibilities to the list
    if CURVE in c_pieces_left:
        #Ensure we don't add three consecutive curves
        #if second_last_piece_type != CURVE:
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
    """Build the initial action set for the root of the search tree.

    :param pieces: Available piece-type names.
    :type pieces: list[str]
    :returns: Starter actions that seed MCTS expansion.
    :rtype: list[Action]
    """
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
        """Add a starter action when its piece signature is unique.

        :param action: Starter action candidate.
        :type action: Action
        :returns: ``None``. Mutates ``starter_moves`` and ``seen_signatures``.
        :rtype: None
        """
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
    """Compute newly exposed branch points after placing a piece.

    :param new_piece: Recently placed piece.
    :param current_track: Track state before adding follow-up expansions.
    :type new_piece: TrackPiece | Junction
    :type current_track: list[TrackPiece | Junction]
    :returns: Branch points that remain open for future placements.
    :rtype: list[BranchPoint]
    """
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
    """Find the first piece in the track that touches a point.

    :param point: Coordinate to search for.
    :param track: Track pieces to inspect.
    :type point: tuple[float, float]
    :type track: list[TrackPiece | Junction]
    :returns: Matching piece/junction if found, otherwise ``None``.
    :rtype: TrackPiece | Junction | None
    """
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
    """Print each element of the track in order.

    :param track: Sequence of pieces/junctions to print.
    :type track: list
    :returns: ``None``.
    :rtype: None
    """
    for p in track:
        print(p)


    ### this is a list of available pieces to choose from 
    ### - so far only STRAIGHT and CURVE have been implemented (as constants)

# translate the angle into a direction vector (of length one)
def translate(angle: float) -> tuple[int, int]:
    """Convert an angle in degrees to a unit grid direction vector.

    :param angle: Rotation in degrees.
    :type angle: float
    :returns: Integer vector ``(dx, dy)`` with components in ``{-1, 0, 1}``.
    :rtype: tuple[int, int]
    """
    return (round(math.sin(math.radians(angle))), round(math.cos(math.radians(angle))))

def translateV(point: tuple[float, float]) -> float:
    """Convert a vector into a heading angle in degrees.

    :param point: Vector represented as ``(x, y)``.
    :type point: tuple[float, float]
    :returns: Rotation in degrees normalized to ``[0, 360]``.
    :rtype: float
    """
    (x, y) = point
    return math.degrees(math.atan2(x, y)) % 360
    
def flip(angle: float) -> float:
    """Return the opposite direction of an angle.

    :param angle: Rotation in degrees.
    :type angle: float
    :returns: Angle rotated by 180 degrees, normalized to ``[0, 360]``.
    :rtype: float
    """
    return (angle + 180) % 360

def isHorizontal(rotation: float) -> bool:
    """Check whether a rotation points horizontally.

    :param rotation: Rotation in degrees.
    :type rotation: float
    :returns: ``True`` for east/west headings (90 or 270), else ``False``.
    :rtype: bool
    """
    return rotation == 90 or rotation == 270

def getAngleAsString(rotation: float) -> str:
    """Map a cardinal rotation to a direction label.

    :param rotation: Rotation in degrees.
    :type rotation: float
    :returns: One of ``'N'``, ``'E'``, ``'S'``, ``'W'``, or ``''`` when non-cardinal.
    :rtype: str
    """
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

# function for adding tuples together
def add(t1: tuple[float, float], t2: tuple[float, float]) -> tuple[float, float]:
    """Add two 2D vectors component-wise.

    :param t1: First vector.
    :param t2: Second vector.
    :type t1: tuple[float, float]
    :type t2: tuple[float, float]
    :returns: Component-wise sum ``(x1 + x2, y1 + y2)``.
    :rtype: tuple[float, float]
    """
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1+x2, y1+y2)

# function for subtracting tuples
def sub(t1: tuple[float, float], t2: tuple[float, float]) -> tuple[float, float]:
    """Subtract one 2D vector from another component-wise.

    :param t1: Minuend vector.
    :param t2: Subtrahend vector.
    :type t1: tuple[float, float]
    :type t2: tuple[float, float]
    :returns: Component-wise difference ``(x1 - x2, y1 - y2)``.
    :rtype: tuple[float, float]
    """
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1-x2, y1-y2)

# function for calculating the distance between two points
def calc_distance(t1: tuple[float, float], t2: tuple[float, float]) -> float:
    """Compute Euclidean distance between two points.

    :param t1: First point.
    :param t2: Second point.
    :type t1: tuple[float, float]
    :type t2: tuple[float, float]
    :returns: Euclidean distance.
    :rtype: float
    """
    (x1, y1) = t1
    (x2, y2) = t2
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)

# function for calculating manhattan distance between points
def manhattan_dist(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    """Compute Manhattan (L1) distance between two points.

    :param p1: First point.
    :param p2: Second point.
    :type p1: tuple[float, float]
    :type p2: tuple[float, float]
    :returns: ``|x1 - x2| + |y1 - y2|``.
    :rtype: float
    """
    (x1, y1) = p1
    (x2, y2) = p2
    return abs(x1 - x2) + abs(y1 - y2)

# checks if point q lies on line segment pr
def onSegment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool: 
    """Check whether point ``q`` lies on segment ``pr``.

    :param p: Segment start point.
    :param q: Candidate point.
    :param r: Segment end point.
    :type p: tuple[float, float]
    :type q: tuple[float, float]
    :type r: tuple[float, float]
    :returns: ``True`` if ``q`` is on the closed segment, else ``False``.
    :rtype: bool
    """
    (px, py) = p
    (qx, qy) = q
    (rx, ry) = r
    if ( (qx <= max(px, rx)) and (qx >= min(px, rx)) and 
           (qy <= max(py, ry)) and (qy >= min(py, ry))): 
        return True
    return False

def orientation(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> int: 
    """Determine orientation of the ordered triplet ``(p, q, r)``.

    :param p: First point.
    :param q: Second point.
    :param r: Third point.
    :type p: tuple[float, float]
    :type q: tuple[float, float]
    :type r: tuple[float, float]
    :returns: ``0`` for collinear, ``1`` for clockwise, ``2`` for counterclockwise.
    :rtype: int
    """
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
def doIntersect(p1: tuple[float, float], q1: tuple[float, float], p2: tuple[float, float], q2: tuple[float, float]) -> bool: 
    """Check whether two line segments intersect.

    :param p1: Segment 1 start point.
    :param q1: Segment 1 end point.
    :param p2: Segment 2 start point.
    :param q2: Segment 2 end point.
    :type p1: tuple[float, float]
    :type q1: tuple[float, float]
    :type p2: tuple[float, float]
    :type q2: tuple[float, float]
    :returns: ``True`` when segments intersect under general or collinear cases.
    :rtype: bool
    """
      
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

def do_bounding_boxes_intersect(bounding_box1, bounding_box2) -> bool:
    """Perform a fast axis-aligned bounding-box intersection test.

    :param bounding_box1: First AABB as ``(min_x, min_y, max_x, max_y)``.
    :param bounding_box2: Second AABB as ``(min_x, min_y, max_x, max_y)``.
    :type bounding_box1: tuple[float, float, float, float]
    :type bounding_box2: tuple[float, float, float, float]
    :returns: ``True`` when boxes overlap, else ``False``.
    :rtype: bool
    """
    return not (bounding_box1[2] < bounding_box2[0] or bounding_box1[0] > bounding_box2[2] or bounding_box1[3] < bounding_box2[1] or bounding_box1[1] > bounding_box2[3])