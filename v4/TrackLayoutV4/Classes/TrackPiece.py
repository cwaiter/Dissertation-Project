class TrackPiece:
    """Represent a single track element with geometry and orientation."""

    def __init__(self, type: str, location: tuple[float, float], length: tuple[float, float], rotation: float):
        """Initialize a track piece.

        :param type: Piece type identifier (for example ``straight`` or ``curve``).
        :param location: Start coordinate of the piece.
        :param length: Direction/offset vector from start to end.
        :param rotation: Piece heading in degrees.
        :type type: str
        :type location: tuple[float, float]
        :type length: tuple[float, float]
        :type rotation: float
        :returns: ``None``.
        :rtype: None
        """
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation
        self._cached_bounding_box = None

    def getEnd(self) -> tuple[float, float]:
        """Compute the endpoint of this piece.

        :returns: End coordinate derived from location plus length vector.
        :rtype: tuple[float, float]
        """
        from track_layout_utilities import add
        # quick function to locate the end point of a track piece
        return add(self.location, self.length)
    
    def draw(self):
        """Placeholder draw hook for subclasses.

        :raises NotImplementedError: Always raised until implemented by subclass.
        :returns: Never returns normally.
        :rtype: None
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement draw()"
        )

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Get a cached axis-aligned bounding box for this piece.

        :returns: Bounding box as ``(min_x, min_y, max_x, max_y)``.
        :rtype: tuple[float, float, float, float]
        """
        if self._cached_bounding_box is None:
            p1, p2 = self.location, self.getEnd()
            self._cached_bounding_box = (
                min(p1[0], p2[0]), min(p1[1], p2[1]),
                max(p1[0], p2[0]), max(p1[1], p2[1])
            )
        return self._cached_bounding_box

    def get_piece_signature(self) -> tuple:
        """Build a normalized signature used for move deduplication.

        :returns: Signature tuple for this piece.
        :rtype: tuple
        """
        if self.type == "straight":
            # For straight pieces, normalize opposite rotations (N/S and E/W are equivalent)
            # 0° and 180° (N/S) both mod 180 → 0
            # 90° and 270° (E/W) both mod 180 → 90
            normalized_rotation = self.rotation % 180
            return (self.type, normalized_rotation)
        
        return (self.type, self.rotation)
    
    def __eq__(self, other):
        """Check equality against another object.

        :param other: Object to compare with this piece.
        :type other: object
        :returns: ``True`` when all tracked attributes are equal.
        :rtype: bool
        """
        if not isinstance(other, TrackPiece):
            return False
        return self.type == other.type and self.location == other.location and self.length == other.length and self.rotation == other.rotation
    
    def __lt__(self, other):
        """Compare pieces by distance of their endpoints from origin.

        :param other: Piece to compare against.
        :type other: object
        :returns: ``True`` when this piece endpoint is closer than ``other``.
        :rtype: bool
        """
        from track_layout_utilities import calc_distance
        if not isinstance(other, TrackPiece):
            return False
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        """Compare pieces by non-strict endpoint distance ordering.

        :param other: Piece to compare against.
        :type other: object
        :returns: ``True`` when this piece is closer or equal in endpoint distance.
        :rtype: bool
        """
        from track_layout_utilities import calc_distance
        if not isinstance(other, TrackPiece):
            return False
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
        """Return a human-readable string for this track piece.

        :returns: String containing type, geometry, and heading.
        :rtype: str
        """
        from track_layout_utilities import getAngleAsString
        return f"{self.type}, {self.location}, {self.length}, {getAngleAsString(self.rotation)} ({self.rotation})"
    
    def __repr__(self):
        """Return the official representation used for debugging.

        :returns: Same representation as :meth:`__str__`.
        :rtype: str
        """
        return self.__str__()    