from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from TrackLayoutV4.Classes.Junction import Junction
    from TrackLayoutV4.Classes.BranchPoint import BranchPoint
    from TrackLayoutV4.Classes.TrackPiece import TrackPiece

class Action:
    def __init__(self, piece: TrackPiece | Junction, branchPoints: list[BranchPoint] | None):
        self.piece = piece
        self.branchPoints = branchPoints