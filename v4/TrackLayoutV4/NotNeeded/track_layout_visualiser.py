from TrackLayoutV4.track_layout_v4 import MCTS, JUNCTION, CURVE, STRAIGHT, SPLIT, draw_curve, draw_dividers, draw_straight, TrackPiece, Junction
from track_display_utilities import translate, add, calc_distance, doIntersect, manhattan_dist
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Circle
import numpy as np
import math



# TODO LIST --------------------
# 1. Fix evaluation function
# 1.1 need justifications for each metric used
# 1.2 give every piece a rating out of 100 no matter the size

# 2. implement junctions
# 2.1 fix next piece generation to choose a piece off any end
# 2.2 then implement junction as a piece than can be generated





FILE_PATH = "results/output1.txt"

# constants
N = 0
E = 90
S = 180
W = 270
# direction vectors
UP    = (0, +1)
DOWN  = (0, -1)
LEFT  = (-1, 0)
RIGHT = (+1, 0)

def main(pieces, number_of_generations=None, visualise_tracks=False, Cval=math.sqrt(2), iterations=10000, t=49, b=20, l=31):

    # create a new mcts object and clear the output file
    mcts = MCTS(pieces, Cval=Cval, trackMultiplier=t, branchMultiplier=b, loopMultipler=l)
    with open(FILE_PATH, 'w') as file:
        file.write('')#

    start = datetime.now()
    if number_of_generations is None:
        number_of_generations = 9
    times = []

    tracks = []
    track_info = []

    for i in range(number_of_generations):
        start_time = datetime.now()
        track, nodelist, score, nodes = run_simulation(mcts, pieces, iterations=iterations)
        time = (datetime.now() - start_time).total_seconds()
        times.append(time)
        print("simulation finished in {} seconds!".format(round(time, 4)))
        tracks.append(track)
        track_info.append((score, time, len(track), nodes))
        update_output(nodelist, score, time, nodes, FILE_PATH)
        

    end = (datetime.now() - start).total_seconds()
    avg = sum(times) / len(times)
    print("{} simulations ran in {} seconds!".format(number_of_generations, round(end, 4))) 
    print("average time:", round(avg, 4), "seconds")

    #tracks, track_info = read_track_data(FILE_PATH)
    if visualise_tracks:
        show_tracks(tracks, track_info)
    return tracks, track_info
    

def run_simulation(mcts, pieces, iterations):

    mcts.reset_tree(pieces)
    mcts.search(iterations=iterations)
    nodes = mcts.get_number_of_nodes()
    best_track = mcts.find_best_track()

    just_pieces = []
    for piece in best_track:
        just_pieces.append(piece.piece)

    score = mcts.evaluate_track(just_pieces, branchPoints=best_track[-1].branchPoints, verbose=True)
    return just_pieces, best_track, score, nodes


def show_tracks(tracks, info):

    length = len(tracks)
    row_length = math.ceil(length / 3)
    fig, axs = plt.subplots(ncols=3, nrows=row_length, figsize=(10,8))

    col = 0
    row = 0
    track_counter = 0

    for track in tracks:

        (score, time, pieces, nodes) = info[track_counter]
        
        if row > 0 and row % 3 == 0:
            row = 0
            col += 1
        
        # Plot track on each subplot
        patch = create_patch(track)
        print("added track at", col, row)
        axs[col, row].add_patch(Circle((0,0), radius=0.15, facecolor='red'))
        axs[col, row].add_patch(patch)
        axs[col, row].set_title('Track {} ({} p {} n)\nscore: {} time: {}s'.format(track_counter, pieces, nodes, round(score, 4), round(time, 4)))

        low_x, low_y = float('inf'), float('inf')
        high_x, high_y = float('-inf'), float('-inf')

        for piece in track:
            tx, ty = piece.location
            low_x, high_x = min(low_x, tx), max(high_x, tx)
            low_y, high_y = min(low_y, ty), max(high_y, ty)

        axs[col, row].set_xlim(low_x - 2.1, high_x + 2.1)
        axs[col, row].set_ylim(low_y - 2.1, high_y + 2.1)

        row += 1
        track_counter += 1

    # Adjust layout to prevent overlap
    plt.tight_layout()

    # Show the plot
    plt.show()


def create_patch(track):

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
    return PathPatch(path, facecolor ='none')


def update_output(track, score, time, nodes, file_path):
    with open(file_path, 'a') as file:
        for piece in track:
            file.write(str(piece) + '\n')
        file.write('{s} {t} {p} {n} \n'.format(s=score, t=time, p=len(track), n=nodes))

def read_track_data(file_path):

    # 2d arrays for holding a list of tracks and a list of (score, time, pieces, nodes)
    tracks = []
    track_info = []
    # temporary list for adding to the 2d arrays
    track_list = []

    with open(file_path, 'r') as file:
        for line in file.read().split('\n'):

            # for every line in the file remove ,() and return a list split on all spaces
            piece_data = line.translate(str.maketrans('', '', ',()')).split(' ')

            print(piece_data)

            if len(piece_data) >= 7:
                t_type = piece_data[0]
                location = (float(piece_data[1]), float(piece_data[2]))
                length = (float(piece_data[3]), float(piece_data[4]))
                rotation = int(piece_data[6])
                track_list.append(TrackPiece(t_type, location, length, rotation))

            elif len(piece_data) >= 4:
                # tuple to hold track info score(float) time(float - millisec) pieces(int) number of nodes(int)
                info = (float(piece_data[0]), float(piece_data[1]), int(piece_data[2]), int(piece_data[3]))
                track_info.append(info)
                tracks.append(track_list.copy())
                track_list = []

    print(len(tracks), "tracks")
    print(track_info)

    return tracks, track_info

pieces = [
    CURVE,
    CURVE,
    CURVE,
    CURVE,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    STRAIGHT,
    # CURVE,
    # CURVE,
    # CURVE,
    # CURVE,
    # STRAIGHT,
    # STRAIGHT,
    # STRAIGHT,
    # STRAIGHT,
    # JUNCTION,
    # JUNCTION,
    # JUNCTION,
    # JUNCTION,
]

main(pieces, visualise_tracks=True)
