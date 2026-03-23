from Classes.TrackPiece import TrackPiece

class Junction:
    def __init__(self, type: str, straight: TrackPiece, curve: TrackPiece, location: tuple[float, float], rotation: float):
        self.type = type
        self.straight = straight
        self.curve = curve
        self.location = location
        self.rotation = rotation
        self._cached_bounding_box = None

    def getEnds(self) -> list[tuple[float, float]]:
        return [self.straight.getEnd(), self.curve.getEnd()]
    
    def getEnd(self) -> tuple[float, float]:
        # return the end of the straight piece for compatibility
        return self.straight.getEnd()

    def get_bounding_box(self) -> tuple[float, float, float, float]:
        """Cache bounding box encompassing both straight and curve pieces"""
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
        """Generate a unique signature for a piece based on type and orientation"""
        return (
            self.type,
            self.straight.get_piece_signature(),
            self.curve.get_piece_signature()
        )

    def __str__(self):
        from track_layout_utilities import getAngleAsString
        return f"{self.type} JUNCTION @ {self.location} rotation: {getAngleAsString(self.rotation)} ({self.rotation}) \n\t{self.straight}\n\t{self.curve}"
    
    def __repr__(self):
        return self.__str__()