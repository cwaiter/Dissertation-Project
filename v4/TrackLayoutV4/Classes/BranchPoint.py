class BranchPoint:
    """Represent an expandable endpoint in the current track layout."""

    def __init__(self, location: tuple[float, float], rotation: float):
        """Initialize a branch point.

        :param location: Grid coordinate of the branch point.
        :param rotation: Direction the branch extends toward, in degrees.
        :type location: tuple[float, float]
        :type rotation: float
        :returns: ``None``.
        :rtype: None
        """
        # create a branch point using a point and rotation
        self.location = location
        self.rotation = rotation

    def __eq__(self, other):
        """Return whether this branch point equals another object.

        :param other: Object to compare against.
        :type other: object
        :returns: ``True`` when ``other`` is a matching ``BranchPoint``.
        :rtype: bool
        """
        if isinstance(other, BranchPoint):
            return self.location == other.location and self.rotation == other.rotation
        else: 
            return False

    def __str__(self):
        """Return a human-readable branch-point description.

        :returns: String containing location and cardinal/degree direction.
        :rtype: str
        """
        from track_layout_utilities import getAngleAsString
        return f"BranchPoint @ ({self.location} -> {getAngleAsString(self.rotation)} ({self.rotation}))"
    
    def __repr__(self):
        """Return the official string representation for debugging.

        :returns: Same representation as :meth:`__str__`.
        :rtype: str
        """
        return self.__str__()
