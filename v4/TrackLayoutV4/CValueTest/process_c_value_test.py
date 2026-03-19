import json
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

def main():
    json_results_base_path = f'CValueTest/Results/'

    json_result_files = [f for f in os.listdir(json_results_base_path) if f.endswith('.json')]

    for result_file in json_result_files:
        number_of_pieces, iterations, results = parseFile(json_results_base_path + result_file)
        df = pd.DataFrame(results)

        if df.empty:
            continue

        df["c_min"] = pd.to_numeric(df["c_min"])
        df["c_max"] = pd.to_numeric(df["c_max"])
        df["average_track_score"] = pd.to_numeric(df["average_track_score"])

        heatmap_data = df.pivot(
            index="c_max",
            columns="c_min",
            values="average_track_score"
        )

        heatmap_data = heatmap_data.sort_index().sort_index(axis=1)

        plt.figure(figsize=(8, 6))
        ax = sns.heatmap(
            heatmap_data,
            cmap="RdYlGn",
            annot=True,
            fmt=".1f",
            linewidths=0.5,
            vmin=0,
            vmax=100
        )

        ax.invert_yaxis()

        plt.xlabel("c_min")
        plt.ylabel("c_max")
        plt.title(f"Average Track Score for c_min/c_max ({number_of_pieces} pieces, {iterations} iterations)")
        plt.tight_layout()
        output_name = os.path.splitext(result_file)[0]
        plt.savefig(f"{json_results_base_path}heatmap-{output_name}.pdf", bbox_inches="tight")
        plt.close()

def parseFile(filename) -> tuple[int, int, list[dict]]:
    test_results: list[dict] = []

    with open(filename, 'r') as f:
        data = json.load(f)
        number_of_pieces = data['number_of_pieces']
        iterations = data.get('iterations', 0)
        results = data['results']
        for result_entry in results:
            c_min = result_entry['c_min']
            c_max = result_entry['c_max']
            epochs = result_entry.get('epochs', [])

            if len(epochs) == 0:
                continue

            track_score_sum = 0.0
            for epoch in epochs:
                track_score = epoch['track_score']
                track_score_sum += track_score

            average_track_score = track_score_sum / len(epochs)
            result = {
                'c_min': c_min,
                'c_max': c_max,
                'average_track_score': average_track_score
            }
            test_results.append(result)
    
    return number_of_pieces, iterations, test_results

if __name__ == "__main__":
    main()