import matplotlib.pyplot as plt
import numpy as np
import re

# Read data from file
filename = "results/CvalueTest-2025-03-31--07-17-01.txt"  # Change this to the actual file name

c_data = {}

with open(filename, "r") as file:
    for line in file:
        match = re.match(r"C=(\d+(\.\d+)?)\s+\(([^)]+)\)", line.strip())
        if match:
            C_value = float(match.group(1))
            score, time, pieces, nodes = map(float, match.group(3).split(", "))
            
            if C_value not in c_data:
                c_data[C_value] = {"total_score": 0, "total_time": 0, "total_pieces": 0, "total_nodes": 0, "count": 0}
            
            c_data[C_value]["total_score"] += score
            c_data[C_value]["total_time"] += time
            c_data[C_value]["total_pieces"] += pieces
            c_data[C_value]["total_nodes"] += nodes
            c_data[C_value]["count"] += 1


c_values = sorted(c_data.keys())
avg_scores = [c_data[c]["total_score"] / c_data[c]["count"] for c in c_values]
avg_times = [c_data[c]["total_time"] / c_data[c]["count"] for c in c_values]
avg_pieces = [c_data[c]["total_pieces"] / c_data[c]["count"] for c in c_values]
avg_nodes = [c_data[c]["total_nodes"] / c_data[c]["count"] for c in c_values]

print(avg_scores)


# averaged_scores = [
#     scores_data[score]["score"] / (scores_data[score]["total_pieces"] * scores_data[score]["total_nodes"])
#     for score in scores
# ]

custom_xticks = c_values.copy()

# Define the value for sqrt(2)
sqrt2 = np.sqrt(2)

# Check if sqrt(2) is already in the ticks (using a tolerance)
if not any(np.isclose(x, sqrt2) for x in custom_xticks):
    custom_xticks.append(sqrt2)
    custom_xticks.sort()

# Create custom labels: if a tick is sqrt(2), label it with the LaTeX symbol, otherwise use its string value.
custom_xticklabels = [r"$\sqrt{2}$" if np.isclose(x, sqrt2) else str(x) for x in custom_xticks]


# Plot results
fig, axs = plt.subplots(2, 2, figsize=(12, 8))

axs[0, 0].plot(c_values, avg_scores, marker="o", linestyle="-", color="b")
axs[0, 0].set_title("Average Score / C Value")
axs[0, 0].set_xlabel("C Value")
axs[0, 0].set_ylabel("Average Score")
axs[0, 0].set_xticks(custom_xticks)
axs[0, 0].set_xticklabels(custom_xticklabels)
axs[0, 0].axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")

axs[0, 1].plot(c_values, avg_times, marker="o", linestyle="-", color="orange")
axs[0, 1].set_title("Average Time / C Value")
axs[0, 1].set_xlabel("C Value")
axs[0, 1].set_ylabel("Average Time")
axs[0, 1].set_xticks(custom_xticks)
axs[0, 1].set_xticklabels(custom_xticklabels)
axs[0, 1].axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")

axs[1, 0].plot(c_values, avg_pieces, marker="o", linestyle="-", color="g")
axs[1, 0].set_title("Average Pieces / C Value")
axs[1, 0].set_xlabel("C Value")
axs[1, 0].set_ylabel("Average Pieces")
axs[1, 0].set_xticks(custom_xticks)
axs[1, 0].set_xticklabels(custom_xticklabels)
axs[1, 0].axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")

axs[1, 1].plot(c_values, avg_nodes, marker="o", linestyle="-", color="purple")
axs[1, 1].set_title("Average Nodes / C Value")
axs[1, 1].set_xlabel("C Value")
print(c_values)
axs[1, 1].set_ylabel("Average Number of Nodes Created")
axs[1, 1].set_xticks(custom_xticks)
axs[1, 1].set_xticklabels(custom_xticklabels)
axs[1, 1].axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")

plt.tight_layout()
plt.show()

fig, ax1 = plt.subplots(figsize=(8, 6))
ax1.set_xlabel("C Value")
ax1.set_ylabel("Average Score", color="blue")
ax1.plot(c_values, avg_scores, marker="o", linestyle="-", color="b", label="Avg Score")
ax1.tick_params(axis='y', labelcolor="blue")
ax1.grid()
ax1.set_xticks(custom_xticks)
ax1.set_xticklabels(custom_xticklabels)

ax2 = ax1.twinx()
ax2.set_ylabel("Average Time", color="red")
ax2.plot(c_values, avg_times, marker="s", linestyle="--", color="red", label="Avg Time")
ax2.tick_params(axis='y', labelcolor="red")

plt.title("Average Score and Time / C Value")
plt.axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")
plt.show()

# Create second plot: Average Pieces and Average Nodes over C Value
fig, ax3 = plt.subplots(figsize=(8, 6))
ax3.set_xlabel("C Value")
ax3.set_ylabel("Average Pieces", color="g")
ax3.plot(c_values, avg_pieces, marker="o", linestyle="-", color="g", label="Avg Pieces")
ax3.tick_params(axis='y', labelcolor="g")
ax3.grid()

# Normalize avg_nodes for better visualization
scaled_nodes = np.array(avg_nodes) / max(avg_nodes) * max(avg_pieces)
ax4 = ax3.twinx()
ax4.set_ylabel("Scaled Average Nodes", color="purple")
ax4.plot(c_values, scaled_nodes, marker="s", linestyle="--", color="purple", label="Avg Nodes (scaled)")
ax4.tick_params(axis='y', labelcolor="purple")

plt.title("Average Pieces and Scaled Nodes / C Value")
plt.axvline(x=np.sqrt(2), color="black", linestyle="--", label="C = sqrt(2)")
plt.show()