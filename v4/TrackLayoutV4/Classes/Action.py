from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from Classes.Junction import Junction
    from Classes.BranchPoint import BranchPoint
    from Classes.TrackPiece import TrackPiece

class Action:
    """Represent a candidate move and its resulting branch points."""

    def __init__(self, piece: TrackPiece | Junction, branchPoints: list[BranchPoint] | None):
        """Initialize an action object.

        :param piece: Track element to place for this action.
        :param branchPoints: Branch points opened or maintained by this action.
        :type piece: TrackPiece | Junction
        :type branchPoints: list[BranchPoint] | None
        :returns: ``None``.
        :rtype: None
        """
        self.piece = piece
        self.branchPoints = branchPoints