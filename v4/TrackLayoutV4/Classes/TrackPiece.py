# track piece representation
from TrackLayoutV4.track_display_utilities import calc_distance
from TrackLayoutV4.track_display_utilities import getAngleAsString, add


class TrackPiece:
    def __init__(self, type, location, length, rotation):
        self.type = type
        self.location = location
        self.length = length
        self.rotation = rotation

    def getEnd(self):
        # quick function to locate the end point of a track piece
        return add(self.location, self.length)
    
    def __eq__(self, other):
        if isinstance(other, TrackPiece):
            return self.type == other.type and self.location == other.location and self.length == self.length and self.rotation == self.rotation
        return False
    
    def __lt__(self, other):
        return calc_distance((0,0), self.getEnd()) < calc_distance((0,0), other.getEnd())
    
    def __le__(self, other):
        return calc_distance((0,0), self.getEnd()) <= calc_distance((0,0), other.getEnd())

    def __str__(self):
        return f"{self.type}, {self.location}, {self.length}, {getAngleAsString(self.rotation)} ({self.rotation})"
    
    def __repr__(self):
        return self.__str__()