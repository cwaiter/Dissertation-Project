import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re

def parse_metrics_data_from_file(file_path):
    rows = []
    with open(file_path, 'r') as file:
        for line in file:
            if line.strip().startswith('#') or not line.strip():
                continue

            label, values = line.strip().split('\t')
            match = re.match(r'T(\d)_B(\d)_L(\d)', label)
            track, branch, loop = map(int, match.groups())
            score, time, pieces, nodes = eval(values)

            rows.append({
                'Track': bool(track),
                'Branch': bool(branch),
                'Loop': bool(loop),
                'Score': score,
                'Time': time,
                'Pieces': pieces,
                'Nodes': nodes
            })

    return pd.DataFrame(rows)

# Replace 'data.txt' with your file path
df = parse_metrics_data_from_file('results\EvaluationTest.txt-2025-03-31--22-11-33.txt')

max_nodes = df['Nodes'].max()
df['Normalized Nodes'] = (df['Nodes'] / max_nodes) * 100

# DataFrames for individual metrics
track_df = df[df['Track'] & ~df['Branch'] & ~df['Loop']]
branch_df = df[df['Branch'] & ~df['Track'] & ~df['Loop']]
loop_df = df[df['Loop'] & ~df['Track'] & ~df['Branch']]
all_metrics_df = df[df['Track'] & df['Branch'] & df['Loop']]

print(track_df)

# Average values
averages = pd.DataFrame({
    'Metrics': ['Only Track Percentage', 'Only Branch Percentage', ' Only Loop Percentage', 'All Metrics'],
    'Score': [track_df['Score'].mean(), branch_df['Score'].mean(), loop_df['Score'].mean(), all_metrics_df['Score'].mean()],
    'Time': [track_df['Time'].mean(), branch_df['Time'].mean(), loop_df['Time'].mean(), all_metrics_df['Time'].mean()],
    'Pieces': [track_df['Pieces'].mean(), branch_df['Pieces'].mean(), loop_df['Pieces'].mean(), all_metrics_df['Pieces'].mean()],
    'Normalized Nodes': [track_df['Normalized Nodes'].mean(), branch_df['Normalized Nodes'].mean(), loop_df['Normalized Nodes'].mean(), all_metrics_df['Normalized Nodes'].mean()]
})

# Bar plot for comparison
averages.set_index('Metrics').plot(kind='bar', figsize=(12, 6))
plt.title('Average Score, Time, and Pieces by Metric')
plt.ylabel('Average Value (Score, Time, Pieces Used)')
plt.grid(True)
plt.xticks(rotation=0)
plt.legend(title='Metrics')
plt.tight_layout()
plt.show()


# DataFrames for combined metrics
track_branch_df = df[df['Track'] & df['Branch'] & ~df['Loop']]
branch_loop_df = df[df['Branch'] & df['Loop'] & ~df['Track']]
loop_track_df = df[df['Loop'] & df['Track'] & ~df['Branch']]
all_metrics_df = df[df['Track'] & df['Branch'] & df['Loop']]

# Average values for combined metrics
combined_averages = pd.DataFrame({
    'Metric': ['Track & Branch', 'Branch & Loop', 'Loop & Track', 'All Metrics'],
    'Score': [track_branch_df['Score'].mean(), branch_loop_df['Score'].mean(), loop_track_df['Score'].mean(), all_metrics_df['Score'].mean()],
    'Time': [track_branch_df['Time'].mean(), branch_loop_df['Time'].mean(), loop_track_df['Time'].mean(), all_metrics_df['Time'].mean()],
    'Pieces': [track_branch_df['Pieces'].mean(), branch_loop_df['Pieces'].mean(), loop_track_df['Pieces'].mean(), all_metrics_df['Pieces'].mean()],
    'Normalized Nodes': [track_branch_df['Normalized Nodes'].mean(), branch_loop_df['Normalized Nodes'].mean(), loop_track_df['Normalized Nodes'].mean(), all_metrics_df['Normalized Nodes'].mean()]
})

# Bar plot for combined metric comparison
combined_averages.set_index('Metric').plot(kind='bar', figsize=(12, 6))
plt.title('Average Score, Time, Pieces, and Normalized Nodes by Combined Metrics')
plt.ylabel('Average Value')
plt.grid(True)
plt.xticks(rotation=0)
plt.legend(title='Metrics')
plt.tight_layout()
plt.show()
