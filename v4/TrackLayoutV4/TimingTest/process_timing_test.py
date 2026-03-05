import json
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

def main():
    json_results_base_path = "TrackLayoutV4/TimingTest/Results/"

    json_result_files = [f for f in os.listdir(json_results_base_path) if f.endswith('.json')]

    for result_file in json_result_files:
        number_of_pieces, results = parseFile(os.path.join(json_results_base_path, result_file))
        df = pd.DataFrame(results)

        if df.empty:
            continue

        df["num_workers"] = pd.to_numeric(df["num_workers"])
        df["iteration_num"] = pd.to_numeric(df["iteration_num"])
        df["average_elapsed_time"] = pd.to_numeric(df["average_elapsed_time"])

        heatmap_data = df.pivot(
            index="num_workers",
            columns="iteration_num",
            values="average_elapsed_time"
        )

        heatmap_data = heatmap_data.sort_index().sort_index(axis=1)

        plt.figure(figsize=(8, 6))
        sns.heatmap(
            heatmap_data,
            cmap="YlOrRd",
            annot=True,
            fmt=".2f"
        )

        plt.xlabel("MCTS Iterations")
        plt.ylabel("Number Of Workers")
        plt.title(f"Average Search Time (Seconds) For {number_of_pieces} Track Pieces")
        plt.tight_layout()
        plt.savefig(os.path.join(json_results_base_path, f"heatmap-{number_of_pieces}-pieces.pdf"), bbox_inches="tight")
        plt.close()

def parseFile(filename) -> tuple[int, list[dict]]:
    test_results: list[dict] = []

    with open(filename, 'r') as f:
        data = json.load(f)
        number_of_pieces = data['number_of_pieces']
        results = data['results']
        for num_workers, iterations in results.items():
            for iteration in iterations:
                iteration_num = iteration['iterations']
                epochs = iteration['epochs']

                if not epochs:
                    continue

                elapsed_time_sum = 0
                for epoch in epochs:
                    elapsed_time_sum += epoch['elapsed_time']

                average_elapsed_time = elapsed_time_sum / len(epochs)

                result = {
                    'num_workers': num_workers,
                    'iteration_num': iteration_num,
                    'average_elapsed_time': average_elapsed_time
                }
                test_results.append(result)
    
    return number_of_pieces, test_results

if __name__ == "__main__":
    main()