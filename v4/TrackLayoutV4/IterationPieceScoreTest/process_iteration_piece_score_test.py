import json
import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def parse_file(filename: str) -> pd.DataFrame:
    with open(filename, "r") as file:
        data = json.load(file)

    rows: list[dict] = []
    for entry in data.get("results", []):
        rows.append(
            {
                "number_of_pieces": entry.get("number_of_pieces"),
                "iterations": entry.get("iterations"),
                "average_score": entry.get("average_score"),
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["number_of_pieces"] = pd.to_numeric(df["number_of_pieces"])
    df["iterations"] = pd.to_numeric(df["iterations"])
    df["average_score"] = pd.to_numeric(df["average_score"])
    return df


def parse_run_scores(filename: str) -> pd.DataFrame:
    with open(filename, "r") as file:
        data = json.load(file)

    rows: list[dict] = []
    for entry in data.get("results", []):
        number_of_pieces = entry.get("number_of_pieces")
        iterations = entry.get("iterations")
        scores = entry.get("scores", [])
        for run_index, score in enumerate(scores, start=1):
            rows.append(
                {
                    "number_of_pieces": number_of_pieces,
                    "iterations": iterations,
                    "run_index": run_index,
                    "score": score,
                }
            )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["number_of_pieces"] = pd.to_numeric(df["number_of_pieces"])
    df["iterations"] = pd.to_numeric(df["iterations"])
    df["run_index"] = pd.to_numeric(df["run_index"])
    df["score"] = pd.to_numeric(df["score"])
    return df

def generate_box_plots(json_file_path: str, output_directory: str) -> None:
    run_df = parse_run_scores(json_file_path)
    if run_df.empty:
        return

    piece_counts = sorted(run_df["number_of_pieces"].dropna().unique())
    n_rows = len(piece_counts)
    fig, axes = plt.subplots(
        n_rows,
        1,
        figsize=(12, max(4, 3.8 * n_rows)),
        sharex=True,
        squeeze=False,
    )

    for row_idx, piece_count in enumerate(piece_counts):
        ax = axes[row_idx][0]
        piece_df = run_df[run_df["number_of_pieces"] == piece_count].sort_values("iterations")
        sns.boxplot(
            data=piece_df,
            x="iterations",
            y="score",
            color="#87bdd8",
            fliersize=0,
            whis=[0, 100],
            ax=ax,
        )
        sns.stripplot(
            data=piece_df,
            x="iterations",
            y="score",
            color="#1f2a44",
            alpha=0.8,
            size=3.5,
            jitter=0.15,
            ax=ax,
        )
        ax.axhline(y=40, color="#c0392b", linestyle=":", linewidth=1.5)
        ax.axhline(y=80, color="#1e8449", linestyle=":", linewidth=1.5)
        ax.set_ylim(0, 105)
        ax.set_ylabel(f"Score ({int(piece_count)} pieces)")
        if row_idx < n_rows - 1:
            ax.set_xlabel("")

    axes[-1][0].set_xlabel("MCTS Iterations")
    fig.suptitle(
        "Score Distribution Per Iteration by Piece Count",
        y=1.02,
    )
    plt.tight_layout()

    input_basename = os.path.basename(json_file_path)
    output_name = f"distribution-{os.path.splitext(input_basename)[0]}.pdf"
    output_path = os.path.join(output_directory, output_name)
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()


def generate_summary_report(json_file_path: str, output_directory: str) -> None:
    run_df = parse_run_scores(json_file_path)
    if run_df.empty:
        return

    input_basename = os.path.basename(json_file_path)
    root_name = os.path.splitext(input_basename)[0]
    bad_threshold = 40.0
    good_threshold = 80.0

    piece_counts = sorted(run_df["number_of_pieces"].dropna().unique())

    txt_output = os.path.join(output_directory, f"summary-{root_name}.txt")
    with open(txt_output, "w") as report_file:
        report_file.write("Score Summary Report\n")
        report_file.write("=" * 70 + "\n")
        report_file.write(f"Bad-track threshold: score < {bad_threshold:.1f}\n\n")
        report_file.write(f"Good-run threshold: score >= {good_threshold:.1f}\n")
        report_file.write(
            f"Middling range: {bad_threshold:.1f} <= score < {good_threshold:.1f}\n\n"
        )
        for piece_count in piece_counts:
            piece_df: pd.DataFrame = run_df[run_df["number_of_pieces"] == piece_count].copy()
            piece_df["is_bad"] = piece_df["score"] < bad_threshold
            piece_df["is_good"] = piece_df["score"] >= good_threshold
            piece_df["is_middling"] = (~piece_df["is_bad"]) & (~piece_df["is_good"])

            grouped = (
                piece_df.groupby("iterations")
                .agg(
                    runs=("score", "count"),
                    mean=("score", "mean"),
                    std_dev=("score", "std"),
                    min=("score", "min"),
                    max=("score", "max"),
                    median=("score", "median"),
                    bad_count=("is_bad", "sum"),
                    middling_count=("is_middling", "sum"),
                    good_count=("is_good", "sum"),
                )
                .reset_index()
                .sort_values("iterations")
            )
            grouped["std_dev"] = grouped["std_dev"].fillna(0)

            bad_runs = int(piece_df["is_bad"].sum())
            middling_runs = int(piece_df["is_middling"].sum())
            good_runs = int(piece_df["is_good"].sum())

            bad_rate = piece_df["is_bad"].mean() * 100
            middling_rate = piece_df["is_middling"].mean() * 100
            good_rate = piece_df["is_good"].mean() * 100

            piece_mean = piece_df["score"].mean()
            piece_std = piece_df["score"].std()
            total_runs = len(piece_df)

            report_file.write(f"\n{int(piece_count)} Pieces\n")
            report_file.write("-" * 70 + "\n")
            report_file.write(f"Mean score: {piece_mean:.2f}\n")
            report_file.write(f"Standard deviation: {piece_std:.2f}\n")
            report_file.write(f"Bad-track rate: {bad_rate:.2f}% ({bad_runs} out of {total_runs} runs)\n")
            report_file.write(
                f"Middling rate: {middling_rate:.2f}% ({middling_runs} out of {total_runs} runs)\n"
            )
            report_file.write(f"Good-run rate: {good_rate:.2f}% ({good_runs} out of {total_runs} runs)\n\n")

            report_file.write("Per-Iteration Details:\n")
            for _, row in grouped.iterrows():
                iterations = int(row["iterations"])
                runs = int(row["runs"])
                mean = row["mean"]
                std = row["std_dev"]
                min_val = row["min"]
                max_val = row["max"]
                median = row["median"]
                bad_count = int(row["bad_count"])
                middling_count = int(row["middling_count"])
                good_count = int(row["good_count"])
                report_file.write(
                    f"  Iterations: {iterations:5d} | "
                    f"Runs: {runs} | "
                    f"Mean: {mean:6.2f} | "
                    f"Std: {std:6.2f} | "
                    f"Min: {min_val:6.2f} | "
                    f"Max: {max_val:6.2f} | "
                    f"Median: {median:6.2f} | "
                    f"Bad: {bad_count} | "
                    f"Middling: {middling_count} | "
                    f"Good: {good_count}\n"
                )


def main() -> None:
    results_dir = "IterationPieceScoreTest/Results"
    if not os.path.isdir(results_dir):
        print(f"Results directory not found: {results_dir}")
        return

    result_files = [
        os.path.join(results_dir, file_name)
        for file_name in os.listdir(results_dir)
        if file_name.endswith(".json")
    ]

    if not result_files:
        print(f"No JSON files found in: {results_dir}")
        return

    for result_file in result_files:
        generate_box_plots(result_file, results_dir)
        generate_summary_report(result_file, results_dir)


if __name__ == "__main__":
    main()
