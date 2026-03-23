from Classes.TrackPiece import TrackPiece

class Junction:
    """Represent a composite track junction made of straight and curve pieces."""

    def __init__(self, type: str, straight: TrackPiece, curve: TrackPiece, location: tuple[float, float], rotation: float):
        """Initialize a junction instance.

        :param type: Junction mode (for example ``split``, ``straight``, or ``curve``).
        :param straight: Straight constituent piece.
        :param curve: Curved constituent piece.
        :param location: Anchor coordinate for the junction.
        :param rotation: Junction facing direction in degrees.
        :type type: str
        :type straight: TrackPiece
        :type curve: TrackPiece
        :type location: tuple[float, float]
        :type rotation: float
        :returns: ``None``.
        :rtype: None
        """
        self.type = type
        self.straight = straight
        self.curve = curve
        self.location = location
        self.rotation = rotation
        self._cached_bounding_box = None

    def getEnds(self) -> list[tuple[float, float]]:
        """Return both outgoing endpoint coordinates for the junction.

        :returns: Endpoints from the straight and curved branches.
        :rtype: list[tuple[float, float]]
        """
        return [self.straight.getEnd(), self.curve.getEnd()]
    
    def getEnd(self) -> tuple[float, float]:
        """Return the straight branch endpoint for compatibility.

        :returns: Endpoint of the straight constituent piece.
        :rtype: tuple[float, float]
        """
        # return the end of the straight piece for compatibility
        return self.straight.getEnd()

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Get a cached AABB that covers both constituent pieces.

        :returns: Combined bounding box as ``(min_x, min_y, max_x, max_y)``.
        :rtype: tuple[float, float, float, float]
        """
        if self._cached_bounding_box is None:
            # Get bounding boxes from both constituent pieces
            straight_bbox = self.straight.get_bounding_box()
            curve_bbox = self.curve.get_bounding_box()
            
            # Combine them: take min/max of both
            self._cached_bounding_box = (
                min(straight_bbox[0], curve_bbox[0]),  # min_x
                min(straight_bbox[1], curve_bbox[1]),  # min_y
                max(straight_bbox[2], curve_bbox[2]),  # max_x
                max(straight_bbox[3], curve_bbox[3])   # max_y
            )
        return self._cached_bounding_box

    def get_piece_signature(self) -> tuple:
        """Build a deterministic signature for deduplication.

        :returns: Tuple combining junction type and child piece signatures.
        :rtype: tuple
        """
        return (
            self.type,
            self.straight.get_piece_signature(),
            self.curve.get_piece_signature()
        )

    def __str__(self):
        """Return a human-readable representation of this junction.

        :returns: String including type, location, rotation, and child pieces.
        :rtype: str
        """
        from track_layout_utilities import getAngleAsString
        return f"{self.type} JUNCTION @ {self.location} rotation: {getAngleAsString(self.rotation)} ({self.rotation}) \n\t{self.straight}\n\t{self.curve}"
    
    def __repr__(self):
        """Return the official representation used for debugging.

        :returns: Same representation as :meth:`__str__`.
        :rtype: str
        """
        return self.__str__()