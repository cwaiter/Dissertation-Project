import matplotlib.pyplot as plt
import numpy as np
import math

def f(n):
    return (3**n)

def g(n):
    return 2 * (9**n)

def h(n):
    return (n + 1) * (9**n)

n_values = np.arange(1, 15, 1)  # Discrete values for n
f_values = f(n_values)
g_values = g(n_values)
h_values = h(n_values)

def getBranchingFactor(tree):
    nonLeafs = 1 # include root node
    nonRoot = 0
    for i in range(len(tree)):
        if i == len(tree)-1:
            nonRoot += tree[i]
        else:
            nonRoot += tree[i]
            nonLeafs += tree[i]
    
    return nonRoot / nonLeafs
        


plt.figure(figsize=(8, 5))
plt.plot(n_values, f_values, marker='o', linestyle='-', color='b', label=r'$f(n) = 3^n$ - Minimal Branching Branching (branching factor: ' + str(round(getBranchingFactor(f_values))) + ' )' )
plt.plot(n_values, g_values, marker='s', linestyle='-', color='r', label=r'$g(n) = (n+1) \times 9^n$ - Maximal Branching Points Used (branching factor: ' + str(round(getBranchingFactor(g_values))) + ' )')
plt.plot(n_values, h_values, marker='s', linestyle='-', color='g', label=r'$h(n) = 2 \times 9^n$ - Minimal Branching Points Used (branching factor: ' + str(round(getBranchingFactor(h_values))) + ' )')

# Labels and title
plt.xlabel("n - track pieces")
plt.ylabel("Number of nodes at n")
plt.title("Track Pieces against number of nodes generated")
plt.yscale("log")
plt.grid(True, which="both", linestyle="--", linewidth=0.5)
plt.legend()


plt.show()


# pieces = [
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     STRAIGHT,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     CURVE,
#     JUNCTION,
#     JUNCTION,
#     JUNCTION,
#     JUNCTION,
# ]

# tracks, [(score, time, length, nodes)] = main(pieces, number_of_simulations=1)

# print("score: ", score)

# for track in tracks:
#     show_track(track)

c_values = [1, round(math.sqrt(2), 2), 2, 3, 4, 5, 6, 7, 8, 9, 10]
scores = [
    70.20228885001755, 
    65.22848046234276, 
    58.673430756636016, 
    58.673430756636016, 
    51.11378216641407, 
    51.36221990135272,
    60.75,
    60.75,
    60.75,
    60.75,
    60.75,
]

# plt.figure(figsize=(8, 5))
# plt.plot(c_values, scores, marker='o', linestyle='-', color='b', label=r'scores over c value' )
# # Labels and title
# plt.xlabel("c - exploration value term")
# plt.ylabel("scores of tracks")
# plt.title("Exploration vs Explotation")
# plt.yscale("linear")
# plt.grid(True, which="both", linestyle="--", linewidth=0.5)
# plt.legend()

# # Show the plot
# plt.show()