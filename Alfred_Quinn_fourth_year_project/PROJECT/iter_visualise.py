import matplotlib.pyplot as plt
import numpy as np
import re

# Read data from file
filename = "results\ItersTest-2025-03-31--19-25-49.txt"  # Change this to the actual file name

iters_data = {}

with open(filename, "r") as file:
    for line in file:
        match = re.match(r"iters=(\d+)\s+\(([^)]+)\)", line.strip())
        if match:
            iters_value = int(match.group(1))
            score, time, pieces, nodes = map(float, match.group(2).split(", "))
            
            if iters_value not in iters_data:
                iters_data[iters_value] = {"total_score": 0, "total_time": 0, "total_pieces": 0, "total_nodes": 0, "count": 0}
            
            iters_data[iters_value]["total_score"] += score
            iters_data[iters_value]["total_time"] += time
            iters_data[iters_value]["total_pieces"] += pieces
            iters_data[iters_value]["total_nodes"] += nodes
            iters_data[iters_value]["count"] += 1

# Compute averages
iters_values = sorted(iters_data.keys())
avg_scores = [iters_data[i]["total_score"] / iters_data[i]["count"] for i in iters_values]
avg_times = [iters_data[i]["total_time"] / iters_data[i]["count"] for i in iters_values]
avg_pieces = [iters_data[i]["total_pieces"] / iters_data[i]["count"] for i in iters_values]
avg_nodes = [iters_data[i]["total_nodes"] / iters_data[i]["count"] for i in iters_values]

fig, axs = plt.subplots(2, 2, figsize=(12, 8))

axs[0, 0].plot(iters_values, avg_scores, marker="o", linestyle="-", color="b")
axs[0, 0].set_title("Average Score / C Value")
axs[0, 0].set_xlabel("C Value")
axs[0, 0].set_ylabel("Average Score")
axs[0, 0].grid()

axs[0, 1].plot(iters_values, avg_times, marker="o", linestyle="-", color="r")
axs[0, 1].set_title("Average Time / C Value")
axs[0, 1].set_xlabel("C Value")
axs[0, 1].set_ylabel("Average Time")
axs[0, 1].grid()

axs[1, 0].plot(iters_values, avg_pieces, marker="o", linestyle="-", color="g")
axs[1, 0].set_title("Average Pieces / C Value")
axs[1, 0].set_xlabel("C Value")
axs[1, 0].set_ylabel("Average Pieces")
axs[1, 0].grid()

axs[1, 1].plot(iters_values, avg_nodes, marker="o", linestyle="-", color="purple")
axs[1, 1].set_title("Average Nodes / C Value")
axs[1, 1].set_xlabel("C Value")
axs[1, 1].set_ylabel("Average Number of Nodes Created")
axs[1, 1].grid()

plt.tight_layout()
plt.show()

# Create first plot: Average Score and Average Time over Iterations
fig, ax1 = plt.subplots(figsize=(8, 6))
ax1.set_xlabel("Iterations")
ax1.set_ylabel("Average Score", color="b")
ax1.plot(iters_values, avg_scores, marker="o", linestyle="-", color="b", label="Avg Score")
ax1.tick_params(axis='y', labelcolor="b")
ax1.grid()

ax2 = ax1.twinx()
ax2.set_ylabel("Average Time", color="r")
ax2.plot(iters_values, avg_times, marker="s", linestyle="--", color="r", label="Avg Time")
ax2.tick_params(axis='y', labelcolor="r")

plt.title("Average Score and Time / Iterations")
plt.show()

# Create second plot: Average Pieces and Average Nodes over Iterations
fig, ax3 = plt.subplots(figsize=(8, 6))
ax3.set_xlabel("Iterations")
ax3.set_ylabel("Average Pieces", color="g")
ax3.plot(iters_values, avg_pieces, marker="o", linestyle="-", color="g", label="Avg Pieces")
ax3.tick_params(axis='y', labelcolor="g")
ax3.grid()

# Normalize avg_nodes for better visualization
scaled_nodes = np.array(avg_nodes) / max(avg_nodes) * max(avg_pieces)
ax4 = ax3.twinx()
ax4.set_ylabel("Scaled Average Nodes", color="purple")
ax4.plot(iters_values, scaled_nodes, marker="s", linestyle="--", color="purple", label="Avg Nodes (scaled)")
ax4.tick_params(axis='y', labelcolor="purple")

plt.title("Average Pieces and Scaled Nodes / Iterations")
plt.show()
