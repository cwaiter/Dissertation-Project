import json
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

def main():
    json_results_base_path = f'TrackLayoutV4/CValueTest/Results/'

    json_result_files = [f for f in os.listdir(json_results_base_path) if f.endswith('.json')]

    for result_file in json_result_files:
        number_of_pieces, results = parseFile(json_results_base_path + result_file)
        df = pd.DataFrame(results)

        df["c_val"] = pd.to_numeric(df["c_val"])
        df["iteration_num"] = pd.to_numeric(df["iteration_num"])

        heatmap_data = df.pivot(
            index="c_val",
            columns="iteration_num",
            values="average_percentage_used"
        )

        plt.figure(figsize=(8, 6))
        ax = sns.heatmap(
            heatmap_data,
            cmap="RdYlGn",
            annot=True,
            fmt=".1f",
            vmin=0,
            vmax=100
        )

        ax.invert_yaxis()

        plt.xlabel("MCTS Iterations")
        plt.ylabel("Exploration Constant (c)")
        plt.title(f"Percentage of Available Pieces Used at Termination For {number_of_pieces} Track Pieces")
        plt.tight_layout()
        plt.savefig(f"{json_results_base_path}heatmap-{number_of_pieces}-pieces.pdf", bbox_inches="tight")

def parseFile(filename) -> tuple[int, list[dict]]:
    test_results: list[dict] = []

    with open(filename, 'r') as f:
        data = json.load(f)
        number_of_pieces = data['number_of_pieces']
        results = data['results']
        for c_val, iterations in results.items():
            for iteration in iterations:
                iteration_num = iteration['iterations']
                epochs = iteration['epochs']

                track_length_sum = 0
                for epoch in epochs:
                    track_length = epoch['track_length']
                    track_length_sum += track_length

                average_track_length = track_length_sum / len(epochs)

                average_percentage_used = (average_track_length / number_of_pieces) * 100
                result = {
                    'c_val': c_val,
                    'iteration_num': iteration_num,
                    'average_percentage_used': average_percentage_used
                }
                test_results.append(result)
    
    return number_of_pieces, test_results

if __name__ == "__main__":
    main()