import matplotlib.pyplot as plt
import numpy as np
import math
import datetime
from track_layout_visualiser import main
from TrackLayoutV4.track_layout_v4 import STRAIGHT, CURVE, JUNCTION, show_track

# run track generator for x amount of times, collect results and output them to a file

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

def appendToFile(filename, label, data):
    # append the label tab the data[i] for the list of data using the file name
    f = open(filename, 'a')

    for data_piece in data: 
        f.write(str(label) + '\t' + str(data_piece) + '\n')

    f.close()

def c_value_test(pieces):

    dt = datetime.datetime.now()
    name_of_test = "C_value"
    filename = "results/" + name_of_test + "Test.txt-" + str(dt.date()) + '--' + str(dt.strftime('%H-%M-%S')) + '.txt'

    epochs = 10
    visualise = False
    C = 0.1
    iters=10000
    iters_array = [5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000, 45000, 50000]
    Tmult = 49
    Bmult = 20
    Lmult = 31

    truth_table=[
        [0,0,1],
        [0,1,0],
        [0,1,1],
        [1,0,0],
        [1,0,1],
        [1,1,0],
        [1,1,1]
    ]

    for row in truth_table:

        tracks, track_info = main(pieces, number_of_generations=epochs, visualise_tracks=visualise, Cval=C, iterations=iters, t=Tmult, b=Bmult, l=Lmult)

        # has to be a string
        label = "T" + str(row[2]) + "_B" + str(row[1]) + "_L" + str(row[0])
        label = "C=" + str(C)

        print(tracks)
        print(track_info)
        print("save track info of " + label)

        appendToFile(filename, label, track_info)



c_value_test(pieces)






