import json
import os
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd

def process_heatmap_results(filename):
    """
    Processes the JSON data from the heatmap test to generate a heatmap
    of average scores and a summary text file.
    """
    with open(filename, 'r') as f:
        data = json.load(f)

    results = data.get("results", {})
    if not results:
        print("No results found in the data file.")
        return
        
    max_straights = max(d.get('straights', 0) for d in results.values())
    max_curves = max(d.get('curves', 0) for d in results.values())
    
    # Check if junctions are present in any result
    num_junctions = 0
    for value in results.values():
        if "junctions" in value:
            num_junctions = value.get("junctions", 0)
            break

    # Use NaN as the default so untested cells are clearly visible in the heatmap.
    scores = np.full((max_straights, max_curves), np.nan)
    
    summary_lines = []

    for value in results.values():
        s = value["straights"]
        c = value["curves"]
        if "avg_score" in value:
            avg_score = float(value["avg_score"])
        else:
            epochs = value.get("epochs", [])
            if not epochs:
                continue
            avg_score = float(np.mean(epochs))
        scores[s-1, c-1] = avg_score
        summary_lines.append(f"Straights: {s}, Curves: {c}, Average Score: {avg_score:.2f}")

    summary_lines.sort()

    # Create DataFrame for heatmap
    df = pd.DataFrame(scores, index=range(1, max_straights + 1), columns=range(1, max_curves + 1))

    # Generate Heatmap
    plt.figure(figsize=(12, 10))
    sns.heatmap(
        df,
        cmap="RdYlGn",
        annot=True,
        fmt=".1f",
        linewidths=0.5,
        vmin=0,
        vmax=100
    )
    title = "Average Score for Straight and Curve Combinations"
    if num_junctions == 1:
        title += f" ({num_junctions} Junction)"
    elif num_junctions > 1:
        title += f" ({num_junctions} Junctions)"
    plt.title(title)
    plt.xlabel("Number of Curves")
    plt.ylabel("Number of Straights")
    
    base_filename = os.path.splitext(os.path.basename(filename))[0]
    heatmap_filename = f"AvailablePiecesTest/Results/{base_filename}_heatmap.pdf"

    plt.tight_layout()
    plt.savefig(heatmap_filename)
    plt.close()
    print(f"Heatmap saved to {heatmap_filename}")


if __name__ == "__main__":
    # Find the latest results file
    results_dir = "AvailablePiecesTest/Results"
    files = [f for f in os.listdir(results_dir) if f.startswith("heatmap_data-") and f.endswith(".json")]
    if not files:
        print("No heatmap data files found.")
    else:
        latest_file = max(files, key=lambda f: os.path.getmtime(os.path.join(results_dir, f)))
        process_heatmap_results(os.path.join(results_dir, latest_file))
