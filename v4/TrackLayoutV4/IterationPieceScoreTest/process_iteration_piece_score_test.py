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

def generate_proportion_bar_graph(
    json_file_path: str,
    output_directory: str,
    include_middling: bool = True,
) -> None:
    run_df = parse_run_scores(json_file_path)
    if run_df.empty:
        return

    bad_threshold = 40.0
    good_threshold = 80.0

    run_df = run_df.copy()
    if include_middling:
        run_df["category"] = "Medium"
        run_df.loc[run_df["score"] < bad_threshold, "category"] = "Low"
        run_df.loc[run_df["score"] >= good_threshold, "category"] = "High"
        category_order = ["Low", "Medium", "High"]
        category_colors = {
            "Low": "#c0392b",
            "Medium": "#d4ac0d",
            "High": "#1e8449",
        }
    else:
        # For no-junction runs, use only two buckets in the output graph.
        run_df["category"] = "Low"
        run_df.loc[run_df["score"] >= good_threshold, "category"] = "High"
        category_order = ["Low", "High"]
        category_colors = {
            "Low": "#c0392b",
            "High": "#1e8449",
        }

    grouped = (
        run_df.groupby(["number_of_pieces", "iterations", "category"])
        .size()
        .rename("count")
        .reset_index()
    )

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
        piece_grouped = grouped[grouped["number_of_pieces"] == piece_count]

        if piece_grouped.empty:
            continue

        pivot_df = (
            piece_grouped.pivot_table(
                index="iterations",
                columns="category",
                values="count",
                fill_value=0,
            )
            .sort_index()
        )

        for category in category_order:
            if category not in pivot_df.columns:
                pivot_df[category] = 0
        pivot_df = pivot_df[category_order]

        proportions = pivot_df.div(pivot_df.sum(axis=1), axis=0).fillna(0)

        x = range(len(proportions.index))
        bottoms = pd.Series(0.0, index=proportions.index)

        for category in category_order:
            values = proportions[category]
            ax.bar(
                x,
                values,
                bottom=bottoms,
                label=category,
                color=category_colors[category],
                edgecolor="white",
                linewidth=0.6,
                width=0.75,
            )
            bottoms = bottoms + values

        ax.set_ylim(0, 1)
        ax.set_ylabel(f"Proportion ({int(piece_count)} pieces)")
        ax.set_xticks(list(x))
        ax.set_xticklabels([int(iteration) for iteration in proportions.index])
        ax.grid(axis="y", linestyle=":", alpha=0.3)

        if row_idx < n_rows - 1:
            ax.set_xlabel("")

    handles, labels = axes[0][0].get_legend_handles_labels()
    if handles:
        fig.legend(
            handles,
            labels,
            loc="upper center",
            ncol=len(category_order),
            bbox_to_anchor=(0.5, 1.04),
            frameon=False,
        )

    axes[-1][0].set_xlabel("MCTS Iterations")
    fig.suptitle(
        "Score Category Proportions by Iteration and Piece Count",
        y=1.02,
    )
    plt.tight_layout()

    input_basename = os.path.basename(json_file_path)
    output_name = f"proportions-{os.path.splitext(input_basename)[0]}.pdf"
    output_path = os.path.join(output_directory, output_name)
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()


def generate_violin_plot(json_file_path: str, output_directory: str) -> None:
    run_df = parse_run_scores(json_file_path)
    if run_df.empty:
        return

    bad_threshold = 40.0
    good_threshold = 80.0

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
        if piece_df.empty:
            continue

        sns.violinplot(
            data=piece_df,
            x="iterations",
            y="score",
            inner="quartile",
            cut=0,
            color="#87bdd8",
            linewidth=1.0,
            ax=ax,
        )
        sns.stripplot(
            data=piece_df,
            x="iterations",
            y="score",
            color="#1f2a44",
            alpha=0.55,
            size=2.8,
            jitter=0.15,
            ax=ax,
        )

        ax.axhline(y=bad_threshold, color="#c0392b", linestyle=":", linewidth=1.5)
        ax.axhline(y=good_threshold, color="#1e8449", linestyle=":", linewidth=1.5)
        ax.set_ylim(0, 105)
        ax.set_ylabel(f"Score ({int(piece_count)} pieces)")
        ax.grid(axis="y", linestyle=":", alpha=0.3)
        if row_idx < n_rows - 1:
            ax.set_xlabel("")

    axes[-1][0].set_xlabel("MCTS Iterations")
    fig.suptitle(
        "Violin Score Distribution by Iteration and Piece Count",
        y=1.02,
    )
    plt.tight_layout()

    input_basename = os.path.basename(json_file_path)
    output_name = f"violin-{os.path.splitext(input_basename)[0]}.pdf"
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
        report_file.write(f"Low threshold: score < {bad_threshold:.1f}\n\n")
        report_file.write(f"High threshold: score >= {good_threshold:.1f}\n")
        report_file.write(
            f"Medium range: {bad_threshold:.1f} <= score < {good_threshold:.1f}\n\n"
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
                    q1=("score", lambda s: s.quantile(0.25)),
                    q3=("score", lambda s: s.quantile(0.75)),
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
            grouped["iqr"] = grouped["q3"] - grouped["q1"]

            bad_runs = int(piece_df["is_bad"].sum())
            middling_runs = int(piece_df["is_middling"].sum())
            good_runs = int(piece_df["is_good"].sum())

            bad_rate = piece_df["is_bad"].mean() * 100
            middling_rate = piece_df["is_middling"].mean() * 100
            good_rate = piece_df["is_good"].mean() * 100

            piece_mean = piece_df["score"].mean()
            piece_median = piece_df["score"].median()
            piece_iqr = piece_df["score"].quantile(0.75) - piece_df["score"].quantile(0.25)
            total_runs = len(piece_df)

            report_file.write(f"\n{int(piece_count)} Pieces\n")
            report_file.write("-" * 70 + "\n")
            report_file.write(f"Mean score: {piece_mean:.2f}\n")
            report_file.write(f"Median score (IQR): {piece_median:.2f} ({piece_iqr:.2f})\n")
            report_file.write(f"Low rate: {bad_rate:.2f}% ({bad_runs} out of {total_runs} runs)\n")
            report_file.write(
                f"Medium rate: {middling_rate:.2f}% ({middling_runs} out of {total_runs} runs)\n"
            )
            report_file.write(f"High rate: {good_rate:.2f}% ({good_runs} out of {total_runs} runs)\n\n")

            report_file.write("Per-Iteration Details:\n")
            for _, row in grouped.iterrows():
                iterations = int(row["iterations"])
                runs = int(row["runs"])
                mean = row["mean"]
                iqr = row["iqr"]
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
                    f"Median: {median:6.2f} | "
                    f"IQR: {iqr:6.2f} | "
                    f"Min: {min_val:6.2f} | "
                    f"Max: {max_val:6.2f} | "
                    f"Low: {bad_count} | "
                    f"Medium: {middling_count} | "
                    f"High: {good_count}\n"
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
        root_name = os.path.splitext(os.path.basename(result_file))[0].strip().lower()
        if root_name == "no-junctions":
            generate_proportion_bar_graph(result_file, results_dir, include_middling=False)
        elif root_name in {"with-junctions", "with-junctiuons"}:
            generate_violin_plot(result_file, results_dir)
        else:
            generate_proportion_bar_graph(result_file, results_dir, include_middling=True)
        generate_summary_report(result_file, results_dir)


if __name__ == "__main__":
    main()
