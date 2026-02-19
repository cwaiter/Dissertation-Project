class BranchPoint:
    def __init__(self, location: tuple[float, float], rotation: float):
        # create a branch point using a point and rotation
        self.location = location
        self.rotation = rotation

    def __eq__(self, other):
        if isinstance(other, BranchPoint):
            return self.location == other.location and self.rotation == other.rotation
        else: 
            return False

    def __str__(self):
        from TrackLayoutV4.track_layout_utilities import getAngleAsString
        return f"BranchPoint @ ({self.location} -> {getAngleAsString(self.rotation)} ({self.rotation}))"
    
    def __repr__(self):
        return self.__str__()
