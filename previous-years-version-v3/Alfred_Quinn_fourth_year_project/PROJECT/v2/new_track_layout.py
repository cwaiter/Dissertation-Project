#Name-Aditya Singh Rana
#202371688
# Note:Update all the file_path according to your path before running the code

import random
import math
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# Define constants for piece types
LONG_STRAIGHT = "LongStraight"
JUNCTION_RIGHT = "JunctionRight"
LONG_RIGHT = "LongRight"
SHORT_LEFT = "ShortLeft"
SHORT_RIGHT = "ShortRight"

# TrackPiece class to store details about each track piece
class TrackPiece:
    def __init__(self, piece_id, piece_type, length, start, radius, angle):
        self.piece_id = piece_id
        self.piece_type = piece_type
        self.length = length
        self.start = start
        self.radius = radius
        self.angle = angle

    def __str__(self):
        return f"{self.piece_type} (ID: {self.piece_id}, Length: {self.length}, Start: {self.start}, Radius: {self.radius}, Angle: {self.angle})"

    def to_dict(self):
        return {
            'piece_id': self.piece_id,
            'piece_type': self.piece_type,
            'length': self.length,
            'start': self.start,
            'radius': self.radius,
            'angle': self.angle
        }

# Function to read input from a text file and create TrackPiece objects
def read_input(file_path):
    pieces = []
    with open(file_path, 'r') as file:
        lines = file.readlines()
        for line in lines:
            data = [item.strip() for item in line.strip().split(',')]
            piece = TrackPiece(data[0], data[1], float(data[2]), data[3], float(data[4]), float(data[5]))
            pieces.append(piece)
    return pieces

def read_output(file_path):
    pieces = []
    with open(file_path, 'r') as file:
        for line in file:
            parts = line.split(',')
            piece_type = parts[0].split(' ')[0]
            piece_id = parts[0].split(': ')[1].strip()
            length = float(parts[1].split(': ')[1].strip())
            start = parts[2].split(': ')[1].strip()
            radius = float(parts[3].split(': ')[1].strip())
            angle = float(parts[4].split(': ')[1].strip().replace(')', ''))
            pieces.append(TrackPiece(piece_id, piece_type, length, start, radius, angle))
    return pieces

# Improved function to validate the pieces read from the input file
def validate_pieces(pieces):
    for piece in pieces:
        if piece.length <= 0:
            print(f"Invalid length for piece {piece}")
            return False
        if piece.piece_type not in [LONG_STRAIGHT, JUNCTION_RIGHT, LONG_RIGHT, SHORT_LEFT, SHORT_RIGHT]:
            print(f"Invalid piece type for piece {piece}")
            return False
        if piece.radius < 0 or piece.angle < 0:
            print(f"Invalid radius or angle for piece {piece}")
            return False
    return True

# MCTSNode class to represent a node in the MCTS tree
class MCTSNode:
    def __init__(self, piece, parent=None):
        self.piece = piece
        self.parent = parent
        self.children = []
        self.visits = 0
        self.wins = 0

    def add_child(self, child_node):
        self.children.append(child_node)

    def update(self, result):
        self.visits += 1
        self.wins += result

# MCTS class to perform the Monte Carlo Tree Search
class MCTS:
    def __init__(self, pieces):
        self.pieces = pieces
        self.root = MCTSNode(None)
        self.best_track = []

    def search(self, iterations=1000):
        for _ in range(iterations):
            node = self.select_node(self.root)
            reward = self.simulate(node)
            self.backpropagate(node, reward)

    def select_node(self, node):
        while node.children:
            node = self.uct_select(node)
        if node.visits == 0:
            return node
        else:
            self.expand(node)
            return random.choice(node.children)

    def expand(self, node):
        piece = random.choice(self.pieces)
        new_node = MCTSNode(piece, parent=node)
        node.add_child(new_node)

    def simulate(self, node):
        track = []
        while node:
            if node.piece:
                track.append(node.piece)
            node = node.parent
        return self.evaluate_track(track)

    def backpropagate(self, node, reward):
        while node:
            node.update(reward)
            node = node.parent

    def uct_select(self, node):
        total_visits = sum(child.visits for child in node.children)
        return max(node.children, key=lambda n: n.wins / n.visits + math.sqrt(2 * math.log(total_visits) / n.visits))

    def evaluate_track(self, track):
        # Implement improved evaluation logic here
        # Example: Evaluate based on length and curve percentages
        track_length = sum(piece.length for piece in track)
        curve_percentage = sum(piece.angle for piece in track) / 360
        area_coverage = track_length * curve_percentage  # Simplified example
        return area_coverage

    def find_best_track(self):
        max_reward = 0
        best_node = None
        for child in self.root.children:
            if child.wins > max_reward:
                max_reward = child.wins
                best_node = child
        best_track = []
        while best_node:
            if best_node.piece:
                best_track.append(best_node.piece)
            best_node = best_node.parent
        self.best_track = best_track
        return best_track

# Function to write the best track layout to an output file
def write_output(track, file_path):
    with open(file_path, 'w') as file:
        for piece in track:
            file.write(str(piece) + '\n')

# Function to check if two line segments intersect
def do_lines_intersect(p1, p2, p3, p4):
    def ccw(A, B, C):
        return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])

    return ccw(p1, p3, p4) != ccw(p2, p3, p4) and ccw(p1, p2, p3) != ccw(p1, p2, p4)

def visualize_output(file_path):
    pieces = read_output(file_path)
    fig, ax = plt.subplots()

    current_x, current_y = 0, 0  # Start position
    current_angle = 0  # Start direction (0 degrees, pointing right)

    for piece in pieces:
        if piece.piece_type == "ShortRight":
            arc_center_x = current_x + piece.radius * math.cos(math.radians(current_angle + 90))
            arc_center_y = current_y + piece.radius * math.sin(math.radians(current_angle + 90))
            arc = patches.Arc((arc_center_x, arc_center_y), 2 * piece.radius, 2 * piece.radius, 
                              angle=current_angle, theta1=0, theta2=piece.angle, edgecolor='orange')
            ax.add_patch(arc)
            current_angle -= piece.angle
            current_x += piece.radius * (math.cos(math.radians(current_angle)) - math.cos(math.radians(current_angle + piece.angle)))
            current_y += piece.radius * (math.sin(math.radians(current_angle)) - math.sin(math.radians(current_angle + piece.angle)))
            # Draw a line to the start of the next arc
            ax.plot([current_y, current_x],[current_x, current_y], 'b-')
            
           

        elif piece.piece_type == SHORT_LEFT:
            arc_center_x = current_x + piece.radius * math.cos(math.radians(current_angle - 45))
            arc_center_y = current_y + piece.radius * math.sin(math.radians(current_angle - 45))
            arc = patches.Arc((arc_center_x, arc_center_y), 2*piece.radius, 2*piece.radius, 
                              angle=current_angle - piece.angle, theta1=0, theta2=piece.angle, edgecolor='orange')
            ax.add_patch(arc)
            current_angle += piece.angle
            current_x += piece.radius * (math.cos(math.radians(current_angle)) - math.cos(math.radians(current_angle - piece.angle)))
            current_y += piece.radius * (math.sin(math.radians(current_angle)) - math.sin(math.radians(current_angle - piece.angle)))

        elif piece.piece_type == LONG_RIGHT:
            arc_center_x = current_x + piece.radius * math.cos(math.radians(current_angle + 90))
            arc_center_y = current_y + piece.radius * math.sin(math.radians(current_angle + 90))
            arc = patches.Arc((arc_center_x, arc_center_y), 2*piece.radius, 2*piece.radius, 
                              angle=current_angle, theta1=0, theta2=piece.angle, edgecolor='orange')
            ax.add_patch(arc)
            current_angle -= piece.angle
            current_x += piece.radius * (math.cos(math.radians(current_angle)) - math.cos(math.radians(current_angle + piece.angle)))
            current_y += piece.radius * (math.sin(math.radians(current_angle)) - math.sin(math.radians(current_angle + piece.angle)))

        elif piece.piece_type == JUNCTION_RIGHT:
            arc_center_x = current_x + piece.radius * math.cos(math.radians(current_angle + 120))
            arc_center_y = current_y + piece.radius * math.sin(math.radians(current_angle + 90))
            arc = patches.Arc((arc_center_x, arc_center_y), 2*piece.radius, 2*piece.radius, 
                              angle=current_angle, theta1=0, theta2=piece.angle, edgecolor='orange')
            ax.add_patch(arc)
            current_angle -= piece.angle
            current_x += piece.radius * (math.cos(math.radians(current_angle)) - math.cos(math.radians(current_angle + piece.angle)))
            current_y += piece.radius * (math.sin(math.radians(current_angle)) - math.sin(math.radians(current_angle + piece.angle)))

        elif piece.piece_type == LONG_STRAIGHT:
            next_x = current_x + piece.length * math.cos(math.radians(current_angle))
            next_y = current_y + piece.length * math.sin(math.radians(current_angle))
            ax.plot([current_x, next_x], [current_y, next_y], 'b')
            current_x, current_y = next_x, next_y

    # Connect the last point to the start point (if circular)
    ax.plot([current_x, 0], [current_y, 0], 'k--')
    plt.axis('equal')
    plt.savefig(file_path + ".png")
    plt.show()

# Main function to execute the program
def main():
    for i in range(1, 11):
        input_file = f'v2/input{i}.txt'  # Specify your input file path
        output_file = f'v2/output{i}.txt'  # Specify your output file path

        pieces = read_input(input_file)
        if validate_pieces(pieces):
            mcts = MCTS(pieces)
            mcts.search()
            best_track = mcts.find_best_track()
            write_output(best_track, output_file)
            visualize_output(output_file)
        else:
            print("Invalid input data")

# Additional functions and classes for completeness and clarity
def check_piece_validity(piece):
    if piece.length <= 0:
        return False
    if piece.piece_type not in [LONG_STRAIGHT, JUNCTION_RIGHT, LONG_RIGHT, SHORT_LEFT, SHORT_RIGHT]:
        return False
    if piece.radius < 0 or piece.angle < 0:
        return False
    return True

def add_track_piece(pieces, piece_id, piece_type, length, start, radius, angle):
    new_piece = TrackPiece(piece_id, piece_type, length, start, radius, angle)
    if check_piece_validity(new_piece):
        pieces.append(new_piece)
    else:
        print(f"Invalid track piece: {new_piece}")

def remove_track_piece(pieces, piece_id):
    pieces = [piece for piece in pieces if piece.piece_id != piece_id]
    return pieces

def display_pieces(pieces):
    for piece in pieces:
        print(piece)

def save_pieces_to_file(pieces, file_path):
    with open(file_path, 'w') as file:
        for piece in pieces:
            file.write(f"{piece.piece_id},{piece.piece_type},{piece.length},{piece.start},{piece.radius},{piece.angle}\n")

def load_pieces_from_file(file_path):
    pieces = read_input(file_path)
    return pieces

def evaluate_track_length(track):
    return sum(piece.length for piece in track)

def evaluate_curve_percentage(track):
    total_angle = sum(piece.angle for piece in track)
    return total_angle / 360

def evaluate_area_coverage(track):
    track_length = evaluate_track_length(track)
    curve_percentage = evaluate_curve_percentage(track)
    return track_length * curve_percentage  # Simplified example

def evaluate_track(track):
    length_score = evaluate_track_length(track)
    curve_score = evaluate_curve_percentage(track)
    area_score = evaluate_area_coverage(track)
    return length_score + curve_score + area_score

def generate_random_track(pieces, length):
    track = []
    for _ in range(length):
        piece = random.choice(pieces)
        track.append(piece)
    return track

def run_simulation(pieces, iterations):
    best_track = None
    max_score = 0
    for _ in range(iterations):
        track = generate_random_track(pieces, len(pieces))
        score = evaluate_track(track)
        if score > max_score:
            max_score = score
            best_track = track
    return best_track

def main_simulation():
    for i in range(1, 11):
        input_file = f'input{i}.txt'  # Specify your input file path
        output_file = f'output{i}.txt'  # Specify your output file path

        pieces = read_input(input_file)
        if validate_pieces(pieces):
            best_track = run_simulation(pieces, 1000)
            write_output(best_track, output_file)
            visualize_output(output_file)
        else:
            print("Invalid input data")

# Visualization of individual track pieces
def visualize_track_piece(piece):
    fig, ax = plt.subplots()
    if piece.piece_type == LONG_STRAIGHT:
        ax.plot([0, piece.length], [0, 0], label=piece.piece_type)
    elif piece.piece_type == LONG_RIGHT:
        arc = patches.Arc((0, 0), 2 * piece.radius, 2 * piece.radius, angle=0,
                          theta1=0, theta2=piece.angle, edgecolor='orange')
        ax.add_patch(arc)
    elif piece.piece_type == SHORT_LEFT:
        arc = patches.Arc((0, 0), 2 * piece.radius, 2 * piece.radius, angle=0,
                          theta1=0, theta2=-piece.angle, edgecolor='orange')
        ax.add_patch(arc)
    elif piece.piece_type == SHORT_RIGHT:
        arc = patches.Arc((0, 0), 2 * piece.radius, 2 * piece.radius, angle=0,
                          theta1=0, theta2=piece.angle, edgecolor='orange')
        ax.add_patch(arc)
    elif piece.piece_type == JUNCTION_RIGHT:
        arc = patches.Arc((0, 0), 2 * piece.radius, 2 * piece.radius, angle=0,
                          theta1=0, theta2=piece.angle, edgecolor='orange')
        ax.add_patch(arc)
    ax.legend()
    plt.show()

# Adding more utility functions
def list_all_pieces(pieces):
    print("Listing all track pieces:")
    for piece in pieces:
        print(piece)

def update_track_piece(pieces, piece_id, **kwargs):
    for piece in pieces:
        if piece.piece_id == piece_id:
            for key, value in kwargs.items():
                if hasattr(piece, key):
                    setattr(piece, key, value)

def calculate_total_length(pieces):
    total_length = sum(piece.length for piece in pieces)
    print(f"Total track length: {total_length}")
    return total_length

def calculate_total_curvature(pieces):
    total_curvature = sum(piece.angle for piece in pieces)
    print(f"Total track curvature: {total_curvature}")
    return total_curvature

def print_track_details(track):
    print("Track details:")
    for piece in track:
        print(piece)

# Functions for handling file operations
def append_piece_to_file(piece, file_path):
    with open(file_path, 'a') as file:
        file.write(f"{piece.piece_id},{piece.piece_type},{piece.length},{piece.start},{piece.radius},{piece.angle}\n")

def clear_file(file_path):
    open(file_path, 'w').close()

# Functions for handling track piece creation
def create_long_straight(piece_id, length, start):
    return TrackPiece(piece_id, LONG_STRAIGHT, length, start, 0, 0)

def create_junction_right(piece_id, length, start, radius, angle):
    return TrackPiece(piece_id, JUNCTION_RIGHT, length, start, radius, angle)

def create_long_right(piece_id, length, start, radius, angle):
    return TrackPiece(piece_id, LONG_RIGHT, length, start, radius, angle)

def create_short_left(piece_id, length, start, radius, angle):
    return TrackPiece(piece_id, SHORT_LEFT, length, start, radius, angle)

def create_short_right(piece_id, length, start, radius, angle):
    return TrackPiece(piece_id, SHORT_RIGHT, length, start, radius, angle)

if __name__ == "__main__":
    main()
    main_simulation()
