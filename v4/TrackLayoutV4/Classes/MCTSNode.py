# MCTS class and MCTS node taken from Aditya Singh Rana project and adapted
import math
import json
import os
import random
import shutil
import subprocess
from Classes.Action import Action
from Classes.Junction import Junction
from Classes.TrackPiece import TrackPiece
from Classes.BranchPoint import BranchPoint
import uuid

class MCTSNode:
    """Represent a node in the Monte Carlo Tree Search tree."""

    def __init__(self, pieces_left: list[str], piece: TrackPiece | Junction | None, branchPoints: list[BranchPoint] | None = None, parent: "MCTSNode | None"=None):
        """Initialize an MCTS node.

        :param pieces_left: Remaining piece types available from this state.
        :param piece: Piece placed at this node, or ``None`` for root.
        :param branchPoints: Open branch points for future expansion.
        :param parent: Parent node in the search tree.
        :type pieces_left: list[str]
        :type piece: TrackPiece | Junction | None
        :type branchPoints: list[BranchPoint] | None
        :type parent: MCTSNode | None
        :returns: ``None``.
        :rtype: None
        """
        self.piece = piece
        self.pieces_left = pieces_left
        self.branchPoints = branchPoints
        self.parent = parent
        self.children: list["MCTSNode"] = []
        self.visits = 0
        self.unobservedVisits = 0
        self.reward = 0.0
        self.untried_actions: list[Action] = []
        self._is_terminal = None

        if piece is None or parent is None:
            self.level = 0
            self.path = []
        else:
            self.level = parent.level + 1

    def add_child(self, child_node: "MCTSNode") -> None:
        """Append a child node to this node.

        :param child_node: Child node to attach.
        :type child_node: MCTSNode
        :returns: ``None``.
        :rtype: None
        """
        self.children.append(child_node)

    def getTrackSoFar(self) -> list[TrackPiece | Junction]:
        """Collect the track pieces from root to this node's parent.

        :returns: Ordered list of pieces up to but excluding this node's piece.
        :rtype: list[TrackPiece | Junction]
        """
        # takes the current node and collects all track 
        # pieces up to but NOT including the current node

        track = []
        prev_node = self.parent

        # iterate through parents
        while prev_node:
            if prev_node.piece:
                # if node has a piece add it to the front of the track
                track = [prev_node.piece] + track
            prev_node = prev_node.parent

        return track

    def is_terminal_node(self) -> bool:
        """Determine whether this node has no valid future moves.

        :returns: ``True`` when no branch point can produce a next move.
        :rtype: bool
        """
        from track_layout_utilities import next_moves

        if self._is_terminal is not None:
            return self._is_terminal

        # #Get list of next possible moves
        current_track = []
        if self.piece:
            current_track = self.getTrackSoFar() + [self.piece]
        
        if self.branchPoints is None:
            self._is_terminal = False
            return False
        
        if len(self.branchPoints) == 0:
            self._is_terminal = True
            return True
        
        #Check if any branch point has possible moves
        for bp in self.branchPoints:
            if next_moves(bp, self.pieces_left, current_track):
                self._is_terminal = False
                return False
        # if self.pieces_left is None or len(self.pieces_left) == 0:
        #     self._is_terminal = True
        # else:
        #     self._is_terminal = False
        self._is_terminal = True
        return self._is_terminal

    def is_fully_expanded(self) -> bool:
        """Check whether this node has exhausted all expansion actions.

        :returns: ``True`` when terminal or all generated actions are consumed.
        :rtype: bool
        """
        # if the node is terminal it cannot be expanded
        if self.is_terminal_node():
            #print("Node is terminal, cannot be expanded")
            return True
        #print("Before check: ", len(self.children))
        # A node is fully expanded if it has children AND all actions have been tried
        # (untried_actions is empty AND we've generated actions before)
        if len(self.children) > 0 and len(self.untried_actions) == 0:
            #print(len(self.children))
            return True
        #print("Node is not fully expanded")
        return False
        
    def ucb_select(self) -> "MCTSNode | None":
        """Select a child with maximal UCB score, breaking ties randomly.

        :returns: Selected child node, or ``None`` if no children exist.
        :rtype: MCTSNode | None
        """
        best_children: list["MCTSNode"] = []
        best_ucb = -float('inf')
        for child in self.children:
            ucb = child.ucb_calc()
            if ucb > best_ucb:
                best_ucb = ucb
                best_children = [child]
            elif math.isclose(ucb, best_ucb, rel_tol=1e-12, abs_tol=1e-12):
                best_children.append(child)

        if not best_children:
            return None

        return random.choice(best_children)

    ## this was adapted from the 310 lecture slides
    def ucb_calc(self) -> float:
        """Compute this node's UCB score from current tree statistics.

        :returns: UCB value, or ``math.inf`` when unvisited.
        :rtype: float
        """
        from Classes.MCTS import MCTS
        # get the root visits and define our constant
        parent_total = self.parent.visits + self.parent.unobservedVisits
        node_total = self.visits + self.unobservedVisits

        C = MCTS.get_c_for_level(self.level)

        # Observed and unobserved visits are both considered for the exploration term, but only observed visits contribute to exploitation and determining when a node is effectively unvisited.
        if node_total == 0:
            return math.inf

        parent_total = max(1, parent_total)
        node_total = max(1, node_total)
        observed_visits = max(1, self.visits)
        exploitation = self.reward / observed_visits
        exploration = C * (math.sqrt(math.log(parent_total) / node_total))
        return exploitation + exploration

    def get_root_node(self) -> "MCTSNode":
        """Return the root ancestor for this node.

        :returns: Root node of the current search tree.
        :rtype: MCTSNode
        """
        current_node = self
        while current_node.parent is not None:
            current_node = current_node.parent
        return current_node

    def node_to_dict(self) -> dict:
        """Convert this node and descendants into a serializable dict.

        :returns: Nested dictionary representation of the subtree.
        :rtype: dict
        """
        return {
            "level": self.level,
            "piece": str(self.piece) if self.piece else None,
            "visits": self.visits,
            "unobserved": self.unobservedVisits,
            "reward": self.reward,
            #"pieces_left": self.pieces_left,
            "branch_points": str(self.branchPoints) if self.branchPoints else None,
            "num_untried_actions": len(self.untried_actions),
            "num_children": len(self.children),
            "path": self.path,
            "children": [child.node_to_dict() for child in self.children]
        }

    def write_tree_to_json(self) -> None:
        """Write the full tree rooted at this node to ``tree.json``.

        :returns: ``None``.
        :rtype: None
        """
        root = self.get_root_node()
        tree_data = root.node_to_dict()
        
        with open("tree.json", "w") as f:
            json.dump(tree_data, f, indent=2)

    def write_tree_to_dot(self, output_path: str = "tree.dot", max_depth: int | None = None, min_visits: int = 0, highlight_path: list[int] | None = None) -> None:
        """Write the tree to a Graphviz DOT file and optional SVG.

        :param output_path: DOT file path to write.
        :param max_depth: Optional maximum depth to include (root is depth 0).
        :param min_visits: Skip nodes with visits less than or equal to this value.
        :param highlight_path: Optional root-relative child-index path to highlight.
        :type output_path: str
        :type max_depth: int | None
        :type min_visits: int
        :type highlight_path: list[int] | None
        :returns: ``None``.
        :rtype: None
        """
        root = self.get_root_node()
        lines = ["digraph MCTS {", "  rankdir=TB;", "  node [shape=box, fontsize=9];"]

        def iter_nodes(node: "MCTSNode"):
            """Iterate depth-first over all nodes in a subtree.

            :param node: Subtree root node.
            :type node: MCTSNode
            :returns: Iterator over nodes in depth-first order.
            :rtype: Iterator[MCTSNode]
            """
            stack = [node]
            while stack:
                current = stack.pop()
                yield current
                for child in reversed(current.children):
                    stack.append(child)

        def node_id(node: "MCTSNode") -> str:
            """Build a DOT-safe node identifier from a node path.

            :param node: Node to identify.
            :type node: MCTSNode
            :returns: Identifier string suitable for Graphviz nodes.
            :rtype: str
            """
            if node.path is None or len(node.path) == 0:
                return "root"
            return "n_" + "_".join(str(p) for p in node.path)

        def build_label(node: "MCTSNode") -> str:
            """Build an escaped DOT label for a node.

            :param node: Node whose label is generated.
            :type node: MCTSNode
            :returns: Escaped label string.
            :rtype: str
            """
            label = f"w={node.reward:.0f}\nn={node.visits}"
            return label.replace("\"", "\\\"")

        def compute_highlight_node_paths() -> set[tuple[int, ...]]:
            """Compute node paths to highlight in the DOT visualization.

            :returns: Set of tuple paths from root to highlighted nodes.
            :rtype: set[tuple[int, ...]]
            """
            if highlight_path is not None:
                paths: set[tuple[int, ...]] = {()}
                current: list[int] = []
                for index in highlight_path:
                    current.append(index)
                    paths.add(tuple(current))
                return paths

            paths: set[tuple[int, ...]] = {()}
            current = root
            while current.children:
                next_child = max(current.children, key=lambda child: child.visits)
                paths.add(tuple(next_child.path))
                current = next_child
            return paths

        highlight_node_paths = compute_highlight_node_paths()

        for node in iter_nodes(root):
            if max_depth is not None and node.level > max_depth:
                continue
            if node.visits <= min_visits:
                continue
            nid = node_id(node)
            label = build_label(node)
            node_path_tuple = tuple(node.path) if node.path else ()
            if node_path_tuple in highlight_node_paths:
                lines.append(f"  {nid} [label=\"{label}\", color=\"red\", penwidth=2.5]; ")
            else:
                lines.append(f"  {nid} [label=\"{label}\"]; ")

            for child in node.children:
                if max_depth is not None and child.level > max_depth:
                    continue
                if child.visits <= min_visits:
                    continue
                cid = node_id(child)
                child_path_tuple = tuple(child.path) if child.path else ()
                parent_path_tuple = tuple(node.path) if node.path else ()
                if parent_path_tuple in highlight_node_paths and child_path_tuple in highlight_node_paths:
                    lines.append(f"  {nid} -> {cid} [color=\"red\", penwidth=2.5];")
                else:
                    lines.append(f"  {nid} -> {cid};")

        lines.append("}")

        with open(output_path, "w") as f:
            f.write("\n".join(lines))

        dot_path = shutil.which("dot")

        if not dot_path:
            print("Graphviz 'dot' not found on PATH; SVG not created.")
            return
        
        base, _ = os.path.splitext(output_path)
        svg_path = base + ".svg"
        result = subprocess.run(
            [dot_path, "-Tsvg", output_path, "-o", svg_path],
            check=False,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            stderr_text = result.stderr.strip() if result.stderr else "unknown error"
            print(f"Graphviz SVG export failed ({result.returncode}): {stderr_text}")
            return

        print(f"Graphviz SVG export complete: {svg_path}")

    def incomplete_update(self):
        """Apply an incomplete update for in-flight simulations.

        :returns: ``None``.
        :rtype: None
        """
        self.unobservedVisits += 1
        
        if self.parent is not None:
            self.parent.incomplete_update()

    def complete_update(self, reward: float):
        """Apply a complete update for a finished simulation result.

        :param reward: Reward propagated from a completed rollout.
        :type reward: float
        :returns: ``None``.
        :rtype: None
        """
        if self.unobservedVisits > 0:
            self.unobservedVisits -= 1
        self.visits += 1
        self.reward += reward

        if self.parent is not None:
            self.parent.complete_update(reward)

    def count_states(self, include_root: bool = True) -> int:
        """Count nodes reachable from this node.

        :param include_root: Whether to include this node in the count.
        :type include_root: bool
        :returns: Number of reachable states.
        :rtype: int
        """
        count = 0
        stack = [self]
        while stack:
            node = stack.pop()
            count += 1
            stack.extend(node.children)

        if include_root:
            return count
        return max(0, count - 1)

    def __str__(self):
        """Return a formatted JSON string for this node subtree.

        :returns: Pretty-printed JSON representation.
        :rtype: str
        """
        return json.dumps(self.node_to_dict(), indent=2)
    
    def __repr__(self):
        """Return the official string representation.

        :returns: Same as :meth:`__str__`.
        :rtype: str
        """
        return self.__str__()
    
    def __getstate__(self):
        """Return a reduced state dictionary for pickling.

        :returns: Serializable state without expensive transient fields.
        :rtype: dict
        """
        # Return only what should be pickled
        state = self.__dict__.copy()
        # Exclude expensive attributes
        state.pop('children', None)
        return state

    def __setstate__(self, state):
        """Restore pickled state and rebuild excluded attributes.

        :param state: Unpickled instance state.
        :type state: dict
        :returns: ``None``.
        :rtype: None
        """
        # Restore state when unpickling
        self.__dict__.update(state)
        # Rebuild any excluded attributes with defaults
        self.children = []