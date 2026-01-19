from TrackLayoutV4.Classes.TrackPiece import TrackPiece
from TrackLayoutV4.track_display_utilities import getAngleAsString

class Junction:
    def __init__(self, type: str, straight: TrackPiece, curve: TrackPiece, location, rotation):
        self.type = type
        self.straight = straight
        self.curve = curve
        self.location = location
        self.rotation = rotation

    def getEnds(self):
        return [self.straight.getEnd(), self.curve.getEnd()]
    
    def getEnd(self):
        # return the end of the straight piece for compatibility
        return self.straight.getEnd()

    def __str__(self):
        return f"{self.type} JUNCTION @ {self.location} rotation: {getAngleAsString(self.rotation)} ({self.rotation}) \n\t{self.straight}\n\t{self.curve}"
    
    def __repr__(self):
        return self.__str__()