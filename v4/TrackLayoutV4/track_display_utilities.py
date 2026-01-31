import math

# translate the angle into a direction vector (of length one)
def translate(angle: float) -> tuple[int, int]:
    return (round(math.sin(math.radians(angle))), round(math.cos(math.radians(angle))))

def translateV(point: tuple[float, float]) -> float:
    (x, y) = point
    return math.degrees(math.atan2(x, y)) % 360
    
def flip(angle: float) -> float:
    return (angle + 180) % 360

def isHorizontal(rotation: float) -> bool:
    return rotation == 90 or rotation == 270

def getAngleAsString(rotation: float) -> str:
    if rotation == 0 or rotation == 360:
        return 'N'
    elif rotation == 90:
        return 'E'
    elif rotation == 180:
        return 'S'
    elif rotation == 270:
        return 'W'
    else:
        return ''

# function for adding tuples together
def add(t1: tuple[float, float], t2: tuple[float, float]) -> tuple[float, float]:
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1+x2, y1+y2)

# function for subtracting tuples
def sub(t1: tuple[float, float], t2: tuple[float, float]) -> tuple[float, float]:
    (x1, y1) = t1
    (x2, y2) = t2
    return (x1-x2, y1-y2)

# function for calculating the distance between two points
def calc_distance(t1: tuple[float, float], t2: tuple[float, float]) -> float:
    (x1, y1) = t1
    (x2, y2) = t2
    return math.sqrt((x2-x1)**2 + (y2-y1)**2)

# function for calculating manhattan distance between points
def manhattan_dist(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    (x1, y1) = p1
    (x2, y2) = p2
    return abs(x1 - x2) + abs(y1 - y2)

# checks if point q lies on line segment pr
def onSegment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool: 
    (px, py) = p
    (qx, qy) = q
    (rx, ry) = r
    if ( (qx <= max(px, rx)) and (qx >= min(px, rx)) and 
           (qy <= max(py, ry)) and (qy >= min(py, ry))): 
        return True
    return False

def orientation(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> int: 
    # to find the orientation of an ordered triplet (p,q,r) 
    # function returns the following values: 
    # 0 : Collinear points 
    # 1 : Clockwise points 
    # 2 : Counterclockwise 

    (px, py) = p
    (qx, qy) = q
    (rx, ry) = r
        
    val = (float(qy - py) * (rx - qx)) - (float(qx - px) * (ry - qy)) 
    if (val > 0): 
        # Clockwise orientation 
        return 1
    elif (val < 0): 
        # Counterclockwise orientation 
        return 2
    else: 
        # Collinear orientation 
        return 0

# The main function that returns true if  
# the line segment 'p1q1' and 'p2q2' intersect. 
def doIntersect(p1: tuple[float, float], q1: tuple[float, float], p2: tuple[float, float], q2: tuple[float, float]) -> bool: 
      
    o1 = orientation(p1, q1, p2) 
    o2 = orientation(p1, q1, q2) 
    o3 = orientation(p2, q2, p1) 
    o4 = orientation(p2, q2, q1) 
  
    # General case 
    if ((o1 != o2) and (o3 != o4)): 
        return True
  
    # Special Cases 
    # p1 , q1 and p2 are collinear and p2 lies on segment p1q1 
    if ((o1 == 0) and onSegment(p1, p2, q1)): 
        return True
    # p1 , q1 and q2 are collinear and q2 lies on segment p1q1 
    if ((o2 == 0) and onSegment(p1, q2, q1)): 
        return True
    # p2 , q2 and p1 are collinear and p1 lies on segment p2q2 
    if ((o3 == 0) and onSegment(p2, p1, q2)): 
        return True
    # p2 , q2 and q1 are collinear and q1 lies on segment p2q2 
    if ((o4 == 0) and onSegment(p2, q1, q2)): 
        return True
    # If none of the cases 
    return False

def do_bounding_boxes_intersect(bounding_box1, bounding_box2) -> bool:
    """Fast AABB intersection check"""
    return not (bounding_box1[2] < bounding_box2[0] or bounding_box1[0] > bounding_box2[2] or bounding_box1[3] < bounding_box2[1] or bounding_box1[1] > bounding_box2[3])