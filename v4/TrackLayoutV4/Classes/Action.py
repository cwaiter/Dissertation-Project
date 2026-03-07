from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Classes.Junction import Junction
    from Classes.BranchPoint import BranchPoint
    from Classes.TrackPiece import TrackPiece

class Action:
    def __init__(self, piece: TrackPiece | Junction, branchPoints: list[BranchPoint] | None):
        self.piece = piece
        self.branchPoints = branchPoints