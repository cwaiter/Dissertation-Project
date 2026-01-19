# track piece representation
from TrackLayoutV4.track_display_utilities import calc_distance
from TrackLayoutV4.track_display_utilities import getAngleAsString, add


class TrackPiece:
    def __init__(self, type: str, location: tuple[float, float], length: tuple[float, float], rotation: float):
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation

    def getEnd(self) -> tuple[float, float]:
        # quick function to locate the end point of a track piece
        return add(self.location, self.length)
    
    def draw(self):
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement draw()"
        )

    def __eq__(self, other):
        if not isinstance(other, TrackPiece):
            return False
        return self.type == other.type and self.location == other.location and self.length == other.length and self.rotation == other.rotation
    
    def __lt__(self, other):
        if not isinstance(other, TrackPiece):
            return False
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        if not isinstance(other, TrackPiece):
            return False
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
        return f"{self.type}, {self.location}, {self.length}, {getAngleAsString(self.rotation)} ({self.rotation})"
    
    def __repr__(self):
        return self.__str__()    