# -*- coding: utf-8 -*-
"""
Created on Sat Mar 23 20:53:09 2024

@author: hamth
"""
import time
start_time = time.time()

import math
import random
tree = {}
stateKey = {}
stateKeyShort = {}
pieceID = {}

def piece_getter():
    # global pieces
    # global pieceID

    #instantiates id variable so we can have a specific id for every piece given
    id = 0
   
    #opening file and reads each line until theres none left then breaks loop
    #file = open("C:/Users/hamis/OneDrive/Desktop/ProjectPython/pieceInfo.txt", "r")
    file = open('C:/Users/hamth/Desktop/Project/pieceInfo.txt', 'r')
   
    while True:
        content = file.readline()
       
        if not content:
            break
        
        #start, end, length, angle, radius, number of pieces, name
        x = content.split();
        y = []
       
        #converts strings of x into floating point numbers
        #if unable to turn in to floating point number it keeps it as string
        for i in x:
            try:
                y.append(float(i))
            except:
                y.append(i)
               
        #id added to identify piece type
        id = id + 1
        y.append(id)
        y = tuple(y)
        #pieces.append(y)
       
        #pieceID is a global dictionary that gives us information of a piece with giving it's ID
        if id not in pieceID:
            pieceID[id] = y
        #print(pieces)
    file.close
    
def calcCoordsOld(startCoords, piece, angle):
    
    # checking if curve goes to right or left
    right = True
    if angle == 315 or angle == 225:
        right = False
        
    # checking if piece is junction
    junc = False
    if piece[4] != 0 and piece[3] != 0:
        junc = True
        
        
    radius = piece[5]
    trueCoords = []
    # first check if piece has angle
    if piece[4] != 0:
        if angle == 45:
            tcoords = modifiedCurvedCalc(piece, 0)
            for i in tcoords:
                t1 = i[1] + startCoords[0]
                t2 = i[0] + startCoords[1]
               
                trueCoords.append([t1, t2])
        elif angle == 135:
            tcoords = modifiedCurvedCalc(piece, 90)
            for i in tcoords:
                t1 = i[1]*-1
                t2 = i[0]*-1
                t1 = t1 + startCoords[0]
                t2 = t2 + startCoords[1]
                trueCoords.append([t1, t2])
        elif angle == 225:
            tcoords = modifiedCurvedCalc(piece, 180)
            for i in tcoords:
                t1 = i[1]
                t2 = i[0]
                t1 = t1 + startCoords[0]
                t2 = t2 + startCoords[1]
                trueCoords.append([t1, t2])
        elif angle == 315:
            tcoords = modifiedCurvedCalc(piece, 270)
            for i in tcoords:
                t1 = i[1]*-1
                t2 = i[0]*-1
                t1 = t1 + startCoords[0]
                t2 = t2 + startCoords[1]
                trueCoords.append([t1, t2])
        else:
            tcoords = modifiedCurvedCalc(piece, angle)
            for i in tcoords:
                t1 = i[0] + startCoords[0]
                t2 = i[1] + startCoords[1]
                trueCoords.append([t1, t2])
    if piece[3] != 0:
        tcoords = straightSpaceCalc(piece, angle)
        for i in tcoords:
            t1 = i[0] + startCoords[0]
            t2 = i[1] + startCoords[1]
            trueCoords.append([t1, t2])      
           
    newCoords = []
    newCoords.append(startCoords)
    for i in trueCoords:
        temp = []
        for j in i:
            j = ('%.3f' % j)
            j = float(j)
            temp.append(j)
        newCoords.append(temp)
    return newCoords


def calcCoords(startCoords, piece, angle):
    trueCoords = []
    tempCoordsStr = []
    tempCoordsCur = []
    
    # first check if piece is a junction
    if piece[4] != 0 and piece[3] != 0:
        # first get coords for straight part
        tcoords = straightSpaceCalc(piece, angle)
        for i in tcoords:
            t1 = i[0] + startCoords[0]
            t2 = i[1] + startCoords[1]
            tempCoordsStr.append([t1, t2])
        
        # check if junction is 135 or 225 as curve part is going backwards
        if piece[4] == 135 or piece[4] == 225:
            tempAng  = angleCheck(angle + 180)
            tcoords = modifiedCurvedCalc(piece, tempAng)
            for i in tcoords:
                t1 = i[0] + tempCoordsStr[-1][0]
                t2 = i[1] + tempCoordsStr[-1][1]
                tempCoordsCur.append([t1, t2])
        else:
            tcoords = modifiedCurvedCalc(piece, angle)
            for i in tcoords:
                t1 = i[0] + startCoords[0]
                t2 = i[1] + startCoords[0]
                tempCoordsCur.append([t1, t2])
        trueCoords = tempCoordsCur + tempCoordsStr
    
    elif piece[4] != 0:
        tcoords = modifiedCurvedCalc(piece, angle)
        for i in tcoords:
            t1 = i[0] + startCoords[0]
            t2 = i[1] + startCoords[1]
            trueCoords.append([t1, t2])
    
    elif piece[3] != 0:
        tcoords = straightSpaceCalc(piece, angle)
        for i in tcoords:
            t1 = i[0] + startCoords[0]
            t2 = i[1] + startCoords[1]
            trueCoords.append([t1, t2])
            
    newCoords = []
    newCoords.append(startCoords)
    for i in trueCoords:
        temp = []
        for j in i:
            j = ('%.3f' % j)
            j = float(j)
            temp.append(j)
        newCoords.append(temp)
    return newCoords
        
def straightSpaceCalc(inputPiece, prevAngle):
    finalCoordsList = []
    startX = 0.0
    startY = 0.0
    length = inputPiece[3]
    # checks whether we are working on a straight line through one axis
    if prevAngle % 90 == 0:
        if prevAngle == 0:
            endX = startX
            endY = startY + length
        elif prevAngle == 90:
            endX = startX + length
            endY = startY
        elif prevAngle == 180:
            endX = startX
            endY = startY - length
        else:
            endX = startX - length
            endY = startY
    else:
        # use of pythagoras
        # since always have positive length
        lenSquaredOverTwo = (length**2)/2
        temp = math.sqrt(lenSquaredOverTwo)
       
        if prevAngle == 45:
            endX = startX + temp
            endY = startY + temp
        elif prevAngle == 135:
            endX = startX + temp
            endY = startY - temp
        elif prevAngle == 225:
            endX = startX - temp
            endY = startY - temp
        else:
            endX = startX - temp
            endY = startY + temp
    # now with endX and endY now having numbers we generate equally spaced points between start and finish
    diffX = (endX - startX)/4
    diffY = (endY - startY)/4
    i = 1
    while i < 4:
        tempX = startX + diffX*i
        tempX = round(tempX, 3)
        tempY = startY + diffY*i
        tempY = round(tempY, 3)

        finalCoordsList.append([tempX, tempY])
        i = i + 1
    endX = round(endX, 3)
    endY = round(endY, 3)
    finalCoordsList.append([endX, endY])
    return finalCoordsList




def modifiedCurvedCalc(inputPiece, prevAngle):
    
    finalCoordsList = []
    tempCoordList = []
    radius = inputPiece[5]
    centreX = radius
    centreY = 0
    angle = inputPiece[4]
    isRight = True
    if angle == 315 or angle == 135:
        isRight = False
    tempY = radius*math.sin(math.radians(45)) # y = 7
    tempX = radius - tempY # x = 3
    
    # first we get coords of a curved piece at 45 degrees and them modify coords from there
    endX = tempX
    diffX = endX/4
    i = 1
    while i < 5:
        tempX = diffX*i
        temp = (radius ** 2) - ((tempX - centreX) ** 2)
        tempY = math.sqrt(temp)
        tempX = round(tempX, 3)
        tempY = round(tempY, 3)
        tempCoordList.append([tempX, tempY])
        i = i + 1
    #tempCoordList.append()
        
    # now for changes
    swap = False
    negativeX = False
    negativeY = False
    negativeAll = False
    if prevAngle == 0:
        if isRight:
            negativeX = False
        else:
            negativeX = True
            
            
    elif prevAngle == 45:
        if isRight:
            swap = True
        else:
            swap = False
            
            
    elif prevAngle == 90:
        if isRight:
            swap = True
            negativeY = True
        else:
            swap = True
            
            
    elif prevAngle == 135:
        if isRight:
            negativeY = True
        else:
            swap = True
            negativeY = True
            
            
    elif prevAngle == 180:
        if isRight:
            negativeAll = True
        else:
            negativeY = True
            
            
    elif prevAngle == 225:
        if isRight:
            swap = True
            negativeAll = True
        else:
            negativeAll = True
            
            
    elif prevAngle == 270:
        if isRight:
            swap = True
            negativeX = True
        else:
            swap = True
            negativeAll = True
    
    elif prevAngle == 315:
        if isRight:
            negativeX = True
        else:
            swap = True
            negativeX = True
            
    # now to make these adjustments
    if swap:
        temp = []
        for i in tempCoordList:
            tX = i[1]
            tY = i[0]
            temp.append([tX, tY])
        tempCoordList = temp
        
    if negativeX:
        temp = []
        for i in tempCoordList:
            tX = -i[0]
            tY = i[1]
            temp.append([tX, tY])
        tempCoordList = temp
        
    if negativeY:
        temp = []
        for i in tempCoordList:
            tX = i[0]
            tY = -i[1]
            temp.append([tX, tY])
        tempCoordList = temp
    
    if negativeAll:
        temp = []
        for i in tempCoordList:
            tX = -i[0]
            tY = -i[1]
            temp.append([tX, tY])
        tempCoordList = temp
    
    return tempCoordList
    
    

def connections(partKeys, otherKeys, tempKeyCoords):
    connectList = []
    diffVar = 0.1
    # first get coords of current piece
    for i in partKeys:
        join = getJoin(i)
        currX = partKeys[i][0]
        currY = partKeys[i][1]
        currAng = partKeys[i][2]
        for j in otherKeys:
            tempKey = j[0]
            tempAngle =j[1]
            tempJoin = getJoin(tempKey)
            if angleCheck(tempAngle + 180) == currAng or angleCheck(tempAngle - 180) == currAng:
                if join != tempJoin:
                    
                    # since angles match up now check coords match up
                    tempX = tempKeyCoords[tempKey][0]
                    tempY = tempKeyCoords[tempKey][1]
                
                    # now check if coords are similar
                    if math.isclose(currX, tempX, abs_tol = diffVar):
                        if math.isclose(currY, tempY, abs_tol = diffVar):
                            part1 = [i, currAng]
                            part2 = [tempKey, tempAngle]
                            connectList.append([part1, part2])
                    else:
                        continue
            else:
                continue
        # now we have a list of connections so we return that
        # connectList looks like:
    return connectList
    
def collideTest(newCoords, currCoords, keysToJoin, joinedPart):
    diffVar = 0.1
    # first go through each coordinate of the piece we are attempting to add
    for i in newCoords:
        newX = i[0]
        newY = i[1]
        for currKey in currCoords:
            if currKey == joinedPart:
                continue
            elif currKey in keysToJoin:
                continue
            else:
                for oldCoords in currCoords[currKey]:
                    oldX = oldCoords[0]
                    oldY = oldCoords[1]
                    if math.isclose(newX, oldX, abs_tol = diffVar):
                        if math.isclose(newY, oldY, abs_tol = diffVar):
                            return False
        return True
        



    
def getConnection(state, checkID):
    # checkID looks like '1.1.2' for example
    joinedID = ''
    found = False
    for i in state:
        if not found:
            if isJoin(i):
                if i[0][0] == checkID:
                    joinedID = i[3][0]
                    found = True
                elif i[3][0] == checkID:
                    joinedID = i[0][0]
                    found = True
    return joinedID
    
    
   
   
# helper function to check what the connector is (if in/out)
def getJoin(input):
    global pieceID
    input = input.split('.')
    t1 = int(input[0])
    #print(t1)
    # input looks like
    # '1.1.1'
    # first get if start or not
    if input[2] == '1': # start
        return pieceID[t1][0]
    elif input[2] == '2': # end
        return pieceID[t1][1]
    elif input[2] == '3': # junctionCurvedEnd
        return pieceID[t1][2]
    
def isntJoin(piece):
    for i in piece:
        if i[0] == 'j':
            return False
    return True

def isJoin(piece):
    for i in piece:
        if i[0] == 'j':
            return True
    return False
   
def angleCheck(input):
    if input > 360:
        return input - 360
    elif input < 0:
        input = input + 360
    elif input == 360:
        input = 0
    else:
        input = input
    return input

def reversePiece(piece):
    temp = []
    temp.append(piece[3])
    temp.append(piece[2])
    temp.append(piece[1])
    temp.append(piece[0])
    return temp

# helper function to create track
def createTrack(point, junc, start, end):
    if not junc:
        junc = ['n', 0]
    if point == 0:
        return [end, junc, ['n', 0], start]
    elif point == 1:
        return [end, junc, ['n', 0], start]
    else:
        return [start, ['n', 0], junc, end]
   

    
# helper function to convert a list into a dictionary
def keyDConverter(keyList):
    i = 0
    keyDict = {}
    # length of list will always be multiple of 2
    while i < len(keyList):
        key = keyList[i]
        coords = keyList[i+1]
        keyDict[key] = coords
        i = i + 2
    return keyDict

# helper function to convert a dictionary into a list
def keyLConverter(keyDict):
    keyList = []
    for i in keyDict:
        keyList.append(i)
        tempList = []
        for j in keyDict[i]:
            tempList.append(j)
        keyList.append(tempList)
    return keyList


# helper function for checking if theres a n or a j as I used this check a lot
def invalidCheck(input):
    if input == 'n':
        return True
    elif input == 'j':
        return True
    else:
        return False
    
def firstPiece():
    coordsCreated = {}
    keyCoords = {}
    temp = []
    for i in pieceID:
        temp.append(i)
    temp2 = random.randrange(0, len(temp))
    firstP = temp[temp2]
    firstP = temp[0]
    # creation of piece
    p1 = str(firstP) + '.1.1'
    p2 = str(firstP) + '.1.2'
   
    endAngle = int(pieceID[firstP][4])
   
    # means its a junction
    if pieceID[firstP][2] != 9:
        p3 = [str(firstP) + '.1.3', pieceID[firstP][4]]
        p3str = str(firstP) + '.1.3'
        endAngle = 0
    else:
        p3 = ['n', 0]
    state = [[[p1, 180], ['n', 0], p3, [p2, endAngle]]]

   
    # now get coords and add them to dictionary
    coords = calcCoords([0.0, 0.0], pieceID[firstP], 0)
    keyCoords[p1] = [0.0, 0.0]
    keyCoords[p2] = coords[-1]
    if pieceID[firstP][2] != 9:
        keyCoords[p3str] = coords[4]
       
    # now also add all coords into the piecesPlaced dictionary
    p1 = str(firstP) + '.1'
    #p2 = [[0.0, 0.0]]
    #coords = p2 + coords
    coordsCreated[p1] = coords
    return state, coordsCreated, keyCoords
        
        
    
def nextStates(currState, currCoords, currKeyCoords):
    # initialising variables
    nextStateList = []
    nextStateCoords = []
    nextStateKeyCoords = []
    #print("currState", currState)
    
    # state looks something like this
    # [ [3.1.1, 270], [n, 0], [3.1.3, 45], [3.1.2, 90] ]
    # this is a junction piece
    # [ [1.1.1, 270], [n, 0], [n, 0], [1.1.2, 90] ]
    # [ [1.1.2, 90] , [j, 0], [j, 0], [2.1.1, 270] ]
    # [ [2.1.1, 270], [n, 0], [n, 0], [2.1.2, 135] ]
    # this a straight piece followed by a curved piece
    
    # first we check if it's an empty state
    if currState == []:
        return firstPiece()
    
    # first we check if theres any ends unconnected
    # do this by checking if for example 3.1.1 is in any other part
    count = -1
    usedList = []
    tempList = []
    tempPoint = []
    finalList = []
    juncList = []
    
    # each i looks like
    # [ [1.1.1, 270], [n,0], [n,0], [1.1.2, 90]]
    for i in currState:
        count = count + 1
        count2 = -1
        for j in i:
            count2 = count2 + 1
            if invalidCheck(j[0]):
                continue
            elif j[0] in tempList:
                usedList.append(j[0])
            else:
                tempList.append(j[0])
                tempPoint.append(count)
                tempPoint.append(count2)
    for i in tempList:
        if i in usedList:
            continue
        else:
            tempNum = tempList.index(i)*2
            temp = [tempPoint[tempNum], tempPoint[tempNum+1]]
            if tempPoint[tempNum+1] == 2:
                juncList.append(temp)
            else:
                finalList.append(temp)
                
    tempList = {}
    for i in currState:
        for j in i:
            temp = j[0].split('.')
            if invalidCheck(j[0]):
                continue
            elif temp[0] in tempList:
                if int(temp[1]) > tempList[temp[0]]:
                    tempList[temp[0]] = int(temp[1])
            else:
                tempList[temp[0]] = int(temp[1])
                
    # tempList looks like:
    # {'1': 1, '2': 1}
    # key is pieceID and value is number of pieces used
    
    # now with our dictionary tempList we know the pieceID and how many we've used of that piece
    availablePieces = {}
    for i in pieceID:
        availablePieces[i] = 1
        for j in tempList:
            if int(j) == i:
                if tempList[j] < pieceID[i][-3]:
                    availablePieces[i] = tempList[j] + 1
                elif tempList[j] >= pieceID[i][-3]:
                    availablePieces.pop(i)
    

    if finalList == [] or finalList == [[0,0]]:
        finalList = juncList
    
    
    if finalList == []: # terminal state of all pieces connected
        return [1], [1], [1]
                   
    if availablePieces == {}: # terminal state
        return [], [], []
    
    

    # available pieces looks like:
    # {1: 2, 2: 2, 3: 1}, where
    # key = pieceID
    # value = number we are on so for example
    # if we have 4 straight pieces and have used 2 then the value will be 3 as thats the next number of piece we are on
    # nothing gets added to it if we are out of pieces
    
    
    # now we go through each space and see what pieces we can have and add them to the nextstate
    for i in finalList:
        curAvaPart = currState[i[0]][i[1]]
        #print("curavaPart", curAvaPart)
        # curAvaPart looks like ['1.1.1', 270] for example
        # with this we go through each piece
        
        for piece in availablePieces:
            tempKeyCoords = currKeyCoords.copy()
            tempNextState = currState.copy()
            #print("ogstate",tempNextState)
            tempCoords = currCoords.copy()
            junctionCheck = False
            join = getJoin(curAvaPart[0])
            if pieceID[piece][0] != join:
                # print("Join", pieceID[piece][0])
                # print("Join2", join)
                # print("in", piece)
                p1 = str(piece) + '.'
                p2 = str(availablePieces[piece]) + '.'
                tempKey = p1 + str(availablePieces[piece])
                tempAngle = angleCheck(curAvaPart[1] + 180)
                tempStart = [p1 + p2 + '1', tempAngle]
                tempConnection = [tempStart, ['j', 0], ['j', 0], curAvaPart]
                #print("tempConnection",tempConnection)
                
                juncTemp = []
                # only true if junction
                if pieceID[piece][2] != 9:
                    juncTemp.append(p1 + p2 + '3')
                    juncTemp.append(curAvaPart[1] + pieceID[piece][4])
                    junctionCheck = True
                    
                endTemp = [p1 + p2 + '2']
                if junctionCheck:
                    endTemp.append(angleCheck(curAvaPart[1]))
                else:
                    endTemp.append(angleCheck(curAvaPart[1] + pieceID[piece][4]))


                tempPiece =  createTrack(i[1], juncTemp, tempStart, endTemp)
                #print("tempPiece", tempPiece)
                
                # now check for that coords don't overlap
                # for that we first need coords
                
                # first get coords of start point
                # curAvaPart[0] is the key
                # e.g. '3.1.1'
                # value returned is [[0.0, 0.0], [0.0, 0.0]]
                startCoord = tempKeyCoords[curAvaPart[0]]
                
                coordsOfNewPiece = calcCoords(startCoord, pieceID[piece], curAvaPart[1])
                #print("ogcds", coordsOfNewPiece)
                #print("coordsOfNewpiece", coordsOfNewPiece)
                
                # now we make a list of key coords of the currentpiece#
                pieceKey = {}
                tempst = coordsOfNewPiece[0]
                tempKeyCoords[tempStart[0]] = tempst
                if junctionCheck:
                    t1 = coordsOfNewPiece[8].copy()
                    tempKeyCoords[endTemp[0]] = t1.copy()
                    t1.append(endTemp[1])
                    pieceKey[endTemp[0]] = t1.copy()
                    #pieceKey[juncTemp[0]] = coordsOfNewPiece[0][3].append(juncTemp[1])
                    t2 = coordsOfNewPiece[4].copy()
                    tempKeyCoords[juncTemp[0]] = t2.copy()
                    t2.append(juncTemp[1])
                    pieceKey[juncTemp[0]] = t2.copy()
                    
                    #pieceKey[endTemp[0]] = coordsOfNewPiece[0][8].append(endTemp[1])
                else:
                    t1 = coordsOfNewPiece[4].copy()
                    tempKeyCoords[endTemp[0]] = t1.copy()
                    t1.append(endTemp[1])
                    #pieceKey[endTemp[0]] = coordsOfNewPiece[3].append(endTemp[1])
                    pieceKey[endTemp[0]] = t1.copy()

                # pieceKey looks like {'3.1.2' : coords, angle]}
                
                # we will first call a function that checks if the other end of this piece match up with any other ends
                otherKeys = []
                for points in finalList:
                    temp = currState[points[0]][points[1]]
                    if temp != curAvaPart:
                        otherKeys.append(temp)
                        
                for points in juncList:
                    #print("points", points)
                    temp = currState[points[0]][points[1]]
                    #print("temp", temp)
                    if temp != curAvaPart:
                        otherKeys.append(temp)
                        #print("otherKeys", otherKeys)
                
       
                #print("pieceKey", pieceKey)
                #print("")
                #print("otherKeys", otherKeys)
                #print("")
                #print("tempKeyCoords", tempKeyCoords)
                #print("pieceKey",pieceKey)
                #print("tempKeyCoords", tempKeyCoords)
                temp = connections(pieceKey, otherKeys, tempKeyCoords)
                #print("connections", temp)
                # print("currState:", currState)
                # print("")
                # print("currCoords:",currCoords)
                # print("")
                # print("currKeyCoords:",currKeyCoords)
                
                addStates = []
                keysToJoin = []
                if temp != []:
                    for i in temp:
                        temp2 = i[1][0].split('.')
                        #now with key of piece we reduce it from '3.1.1' to '3.1'
                        temp3 = temp2[0] + '.' + temp2[1]
                        keysToJoin.append(temp3)
                        p1 = i[0]
                        p2 = i[1]
                        p3 = [p1, ['j', 0], ['j', 0], p2]
                        addStates.append(p3)
                        
                joinedPart = curAvaPart[0].split('.')[0] + '.' + curAvaPart[0].split('.')[1]
                    
                # now with all things needed we can check our collideTest
                # collideTest will take in the variables
                # keysToJoin (these pieces will be skipped in the collideTest)
                # coordsOfNewPiece
                # currCoords
                # joinedPart
                
                # collideTest will return False if the piece is clashes with other pieces on track                     
                if collideTest(coordsOfNewPiece, currCoords, keysToJoin, joinedPart):
                    tempNextState.append(tempConnection)
                    tempNextState.append(tempPiece)
                    if addStates != []:
                        for i in addStates:
                            tempNextState.append(i)
                            #print("inLoop", i)
                    #print("tempNextState",tempNextState)
                    #tempKeyCoords
                    #print("cds", coordsOfNewPiece)
                    tempCoords[tempKey] = coordsOfNewPiece
                    # now with everything sorted we now add it to lists
                    nextStateList.append(tempNextState)
                    nextStateCoords.append(tempCoords)
                    nextStateKeyCoords.append(tempKeyCoords)
                        
                    
    return nextStateList, nextStateCoords, nextStateKeyCoords

def init_state():
    state = [[['1.1.1', 180], ['n', 0], ['n', 0], ['1.1.2', 0]]]
    coords = {'1.1': [[0.0, 0.0], [0.0, 3.55], [0.0, 7.1], [0.0, 10.65], [0.0, 14.2]]}
    keyCoords = {'1.1.1': [0.0, 0.0], '1.1.2': [0.0, 14.2]}
    return state, coords, keyCoords

    
def beginProgram():
    piece_getter()
    
    # initialise variables
    state = []
    coords = {}
    keyCoords = {}
    #state, coords, keyCoords = init_state()
    state, coords, keyCoords = nextStates(state, coords, keyCoords)
    while ([], [], []) != nextStates(state, coords, keyCoords):
        stateList, coordsList, keyCoordsList = nextStates(state, coords, keyCoords)
        state = stateList[0]
        coords = coordsList[0]
        keyCoords =  keyCoordsList[0]
    
    i = 0
    while i < len(stateList):
        print("state " + str(i), stateList[i])
        print("")
        print("coords " + str(i), coordsList[i])
        print("")
        print("keyCoords " + str(i), keyCoordsList[i])
        print("")
        i = i + 1
        
    # print(keyCoordsList)
    # now get nextStates
    
def convertToKey(state):
    if state == [] or state == [1]:
        return '[]'
    longString = ""
    for i in state:
        if i[1][0] != 'j':
            temp = i[0][0]
            part = temp.split('.')[0] + '.' + temp.split('.')[1]
            if longString == "":
                longString = part + longString
            else:
                longString = longString + ';' + part
    return longString

def initMCTS():
    global stateKey
    global tree
    tree = {}
    piece_getter()
    
    s1, s2, s3 = nextStates([], {}, {})
    temp = convertToKey(s1)
    stateKey[temp] = [s1, s2, s3]
    keyOfState = temp
    
    tree['[]'] = ['start', 0, 0]
    
    tree[keyOfState] = ['[]', 0, 0]
    
    
    #while not terminal_state(stateKey[keyOfState]):
    while not completeTrack(stateKey[keyOfState]):
        timeout = 3
        start = time.time()#
        while (time.time() < start + timeout):
            bestSucc = MCTS(keyOfState, 1)
        #bestSucc = MCTS(keyOfState, 100)
        #print("best option", bestSucc)
        if bestSucc == []:
            print("process failed insufficent pieces")
            return
        t1, t2, t3 = bestSucc
        keyOfState = convertToKey(t1)
        stateKey[keyOfState] = [t1, t2, t3]
    #print(bestSucc)
    p1, p2, p3 = stateKey[keyOfState]
    #print("ACTUAL STATE", p1)
    #print("END")
    #print(nextStates(p1, p2, p3))
    #print("ENDAGAIN")
    temp = translator(p1)
    tempPT2 = translatorPT2(temp)
    #print("tempPT2", tempPT2)
    #print("big string", convertToKey(p1))
    fileOutput(tempPT2)
    
    
    
    
def select(root_node):
    global stateKey
    global tree
    
    while not isleaf(root_node):
        newRootNodeList = getChildren(root_node)
        maxUCB = -math.inf
        for i in newRootNodeList:
            curUCB = getUCB(i)
            if curUCB > maxUCB:
                maxUCB = curUCB
                bestChild = stateKey[i]
                root_node = bestChild
    return root_node

def MCTS(root_stateKey, num_iterations):
    global stateKey
    global tree
    
    
    root_node = stateKey[root_stateKey]
    for i in range(num_iterations):
        selected_node = select(root_node)
        expand(selected_node)
        simulate_score = simulate(selected_node)
        backpropagate(selected_node, simulate_score)
    best_child = bestChild(root_node)
    return best_child
    
    
def bestChild(root_node):
    global stateKey
    global tree
    tempKey = convertToKey(root_node[0])
    chosen_child = []
    maxVisits = -math.inf
    for i in tree:
        if tree[i][0] == tempKey:
            if tree[i][2] > maxVisits:
                maxVisits = tree[i][2]
                chosen_child = stateKey[i]
    return chosen_child
        
def expand(selected_node):
    global stateKey
    global tree
    
    if terminal_state(selected_node):
        return
    stateList, coordList, keyCoordList = nextStates(selected_node[0], selected_node[1], selected_node[2])
    index = -1
    parentKey = convertToKey(selected_node[0])
    for action in stateList:
        index = index + 1
        tempKey = convertToKey(action)
        stateKey[tempKey] = [stateList[index], coordList[index], keyCoordList[index]]
        tree[tempKey] = [parentKey, 0, 0]
        
        
        
def terminal_state(selected_node):
    t1, t2, t3 = selected_node
    if nextStates(t1, t2, t3) == ([], [], []) or nextStates(t1, t2, t3) == ([1], [1], [1]):
        return True
    else:
        return False
    
def completeTrack(selected_node):
    t1, t2, t3 = selected_node
    if nextStates(t1, t2, t3) == ([1], [1], [1]):
        return True
    else:
        return False



def simulate(selected_node):
    global stateKeyShort
    
    incomplete = True
    
    value = 0
    
    state, coords, keyCoords = selected_node[0], selected_node[1], selected_node[2]
    
    while incomplete:
        # first check if current state is terminal
        t1, t2, t3 = nextStates(state, coords, keyCoords)
        if (t1, t2, t3) == ([1], [1], [1]): # fully connected
            p1, p2, p3 = evaluate_track(state, coords, keyCoords)
            value = value + (1 + 5*p1 + 0.8*p2 + 1*p3)
            incomplete = False
        elif (t1, t2, t3) == ([], [], []): # out of pieces
            value = value - 1
            incomplete = False
        else:
            # choose option
            option = random.randint(0, (len(t1)-1))
            state = t1[option]
            coords = t2[option]
            keyCoords = t3[option]
    return value


def evaluate_track(currState, currCoords, currKeyCoords):
    global pieceID
    # first check to see if all tracks were used
    pieceCounter = 0
    for i in currState:
        if isntJoin(i):
            pieceCounter = pieceCounter + 1
    
    totalPieces = 0
    for i in pieceID:
        totalPieces = totalPieces + pieceID[i][-3]
    
    piecePercentage = math.sqrt(pieceCounter / totalPieces)
    
    
    # now check about how much space has been used
    smallestX = math.inf
    biggestX = -math.inf
    smallestY = math.inf
    biggestY = -math.inf
    for i in currCoords:
        for j in currCoords[i]:
            if j[0] > biggestX:
                biggestX = j[0]
            elif j[0] < smallestX:
                smallestX = j[0]
            
            if j[1] > biggestY:
                biggestY = j[1]
            elif j[1] < smallestY:
                smallestY = j[1]
    Yside = biggestY - smallestY
    Xside = biggestX - smallestX
    area = Yside * Xside
    surrounding_area = 1200 * 1200
    
    areaPercentage = area / surrounding_area
    
    
    # now to check for curves made
    # count total curved pieces
    curvedCounter = 0
    for i in pieceID:
        if pieceID[i][4] != 0:
            curvedCounter = curvedCounter + pieceID[i][-3]
            
    #now count curves
    tot_curves = 0
    tempList = translator(currState)
    for i in tempList:
        curID = i[1]
        nextID = i[3]
        curPiece = curID.split('.')[0]
        nextPiece = nextID.split('.')[0]
        if curPiece != nextPiece:
            t1 = int(curPiece)
            t2 = int(nextPiece)
            curAng = pieceID[t1][4]
            nextAng = pieceID[t2][4]
            if curAng != nextAng:
                tot_curves = tot_curves + 1
                
    # now as percentage
    curvesPercentage = tot_curves / curvedCounter
    #curvesPercentage = 1
    
    return piecePercentage, areaPercentage, curvesPercentage


def backpropagate(selected_node, simulated_score):
    global stateKey
    global tree
    curKey = convertToKey(selected_node[0])
    
    while (tree[curKey][0] != 'start'):
        pred = tree[curKey][0]
        val = tree[curKey][1] + simulated_score
        visitz = tree[curKey][2] + 1
        tree[curKey] = [pred, val, visitz]
        #tree[curKey] = [tree[curKey[0], tree[curKey][1] + simulated_score, tree[curKey][2] + 1]]
        curKey = tree[curKey][0]
        
    
    
    
    
    
    
def getUCB(i):
    # where i is a key e.g. '1.1;1.2'
    global tree
    C = 0.1
    if tree[i][2] == 0:
        UCB = math.inf
    else:
        UCBp1 = tree[i][1]
        UCBp2 = C * math.sqrt((math.log(tree[tree[i][0]][2]))/ tree[i][2])
        UCB = UCBp1 + UCBp2
    return UCB

def getChildren(root_node):
    global tree
    children = []
    node = convertToKey(root_node[0])
    treeKeys = tuple(tree.keys())
    for i in treeKeys:
        if tree[i][0] == node:
            children.append(i)
    return children
            
    
def isleaf(root_node):
    global tree
    node = convertToKey(root_node[0])
    leafBool = True
    treeValues = tuple(tree.values())
    for i in range (len(treeValues)):
        if (treeValues[i][0] == node):
            leafBool = False and leafBool
        else:
            leafBool = True and leafBool
    return leafBool
    
def breadthsearch():
    piece_getter()
    
    # initialise variables
    state = []
    coords = {}
    keyCoords = {}
    
    #initialize start state#
    state, coords, keyCoords = nextStates(state, coords, keyCoords)
    
    agendaState, agendaCoordsList, agendaKeyCoordsList = nextStates(state, coords, keyCoords)
    #init agenda
    Goal = False
    failed = False
    while Goal == False:
        #print("currentStateofAgenda",agendaState)
        #print("")
        if agendaState == []:
            Goal = True
            failed = True
            continue
        newState = agendaState.pop(0)
        newCoords = agendaCoordsList.pop(0)
        newKeys = agendaKeyCoordsList.pop(0)
        t1, t2, t3 = nextStates(newState, newCoords, newKeys)
        if (t1, t2, t3) == ([1], [1], [1]):
            Goal = True
        elif (t1, t2, t3) == ([], [], []):
            continue
        else:
            agendaState = agendaState + t1
            agendaCoordsList = agendaCoordsList + t2
            agendaKeyCoordsList = agendaKeyCoordsList + t3
    if failed:
        print("process failed")
    else:
        print("finalState", newState)
        print("")
        for i in newState:
            print(i)
        print("")
        print("")
        print("finalCoords", newCoords)
        print("")
        print("")
        print("finalKeys", newKeys)
        
        
        

def getBest(keyCoordsList):
    i = 0
    best_total = math.inf
    best_i = 0
    for keyCoords in keyCoordsList:
        keyList = list(keyCoords.keys())
        #print(keyList)
        start = keyCoords[keyList[0]]
        end = keyCoords[keyList[-1]]
        startX = start[0]
        startY = start[1]
        endX = end[0]
        endY = end[1]
        diffX = (startX - endX) ** 2
        diffY = (startY - endY) ** 2
        total = diffX + diffY
        total = math.sqrt(total)
        if total < best_total:
            best_total = total
            best_i = i
        i = i + 1
    return best_i



def aStar():
    piece_getter()
    
    # initialise variables
    state = []
    coords = {}
    keyCoords = {}
    
    #initialize start state#
    state, coords, keyCoords = nextStates(state, coords, keyCoords)
    
    agendaState, agendaCoordsList, agendaKeyCoordsList = nextStates(state, coords, keyCoords)
    Goal = False
    failed = False
    while Goal == False:
        print(len(agendaState))
        if agendaState == []:
            Goal = True
            failed = True
            continue
        nextIndex = getBest(agendaKeyCoordsList)
        newState = agendaState.pop(nextIndex)
        newCoords = agendaCoordsList.pop(nextIndex)
        newKeys = agendaKeyCoordsList.pop(nextIndex)
        t1, t2, t3 = nextStates(newState, newCoords, newKeys)
        if (t1, t2, t3) == ([1], [1], [1]):
            Goal = True
        elif (t1, t2, t3) == ([], [], []):
            continue
        else:
            agendaState = agendaState + t1
            agendaCoordsList = agendaCoordsList + t2
            agendaKeyCoordsList = agendaKeyCoordsList + t3
    if failed:
        print("process failed")
    else:
        print("finalState", newState)
        print("")
        for i in newState:
            print(i)
        print("")
        print("")
        print("finalCoords", newCoords)
        print("")
        print("")
        print("finalKeys", newKeys)
    temp = translator(newState)
    tempPT2 = translatorPT2(temp)
    print("tempPT2", tempPT2)
    print("big string", convertToKey(newState))
    fileOutput(tempPT2)
        
        
def translator(state):
    print("input state", state)
    # roberts looks like
    # 'longStraight';ID;PREVID;NEXTID;BATCH
    # 'JunctionRight';ID;PREVID;NEXTID1, NEXTID2;BATCH
    pieceInRob = []
    start = state[0]
    batch = 1
    highestBatch = 1
    # start with batch 1
    for i in state:
        
        if isJoin(i):
            continue
        junc = False
        #check if it's a junction
        if i[2][0] != 'n':
            junc = True
            #batch = batch + 1
            
        print("lolol")
        temp = i[0][0].split('.')
        currID = temp[0] + '.' + temp[1]
        
        name = pieceID[int(temp[0])][-2]
        # now currID looks like '1.1' for example
        
        print(i)
        #now get prevID
        print("state", state)
        print("i00", i[0][0])
        prevConTemp = getConnection(state, i[0][0])
        prevID = prevConTemp.split('.')[0] + '.' + prevConTemp.split('.')[1]
        if prevConTemp.split('.')[2] == '3':
            batch = batch + 1
        
        # now get nextID or ID's if junction
        if junc:
            t1 = i[3][0] # first connection of junc
            t2 = i[2][0] # second connection of junc
            c1 = getConnection(state, t1)
            c2 = getConnection(state, t2)
            conn1 = c1.split('.')[0] + '.' + c1.split('.')[1]
            conn2 = c2.split('.')[0] + '.' + c2.split('.')[1]
            nextID = conn1 + ',' + conn2
        else:
            t1 = i[3][0]
            c1 = getConnection(state, t1)
            conn1 = c1.split('.')[0] + '.' + c1.split('.')[1]
            nextID = conn1
            
        # now create list for each line (piece)
        temporary = []
        temporary.append(name)
        temporary.append(currID)
        temporary.append(prevID)
        temporary.append(nextID)
        temporary.append(str(batch))
        pieceInRob.append(temporary)
    for i in pieceInRob:
        print(i)
    return pieceInRob

def translatorPT2(outputList):
    properOutputList = []
    num = 0
    translatorKeys = {}
    for i in outputList:
        num = num + 1
        temp = i[1]
        translatorKeys[temp] = num
        
    # this for loop above has given each piece a unique ID
    # allows us to further convert my output into an input required for roberts code
    for i in outputList:
        name = i[0]
        if i[1] in translatorKeys.keys():
            currID = str(translatorKeys[i[1]])
        
        if i[2] in translatorKeys.keys():
            prevID = str(translatorKeys[i[2]])
            
        if len(i[3]) > 6:
            # we have 2 parts
            t1 = i[3].split(',')[0]
            t2 = i[3].split(',')[1]
            if t1 in translatorKeys.keys():
                p1 = str(translatorKeys[t1])
            if t2 in translatorKeys.keys():
                p2 = str(translatorKeys[t2])
            nextID = p1 + ',' + p2
        else:
            if i[3] in translatorKeys.keys():
                nextID = str(translatorKeys[i[3]])
        batch = i[4]
        
        fullPart = name + ';' + currID + ';' + prevID + ';' + nextID + ';' + batch
        properOutputList.append(fullPart)
    return properOutputList

    
def fileOutput(trackList):
    with open('output.txt', 'w') as file:
        for i in trackList:
            file.write(i + "\n")
            
    
    
    

def tester():
    piece_getter()
    # t1 = [[['1.1.1', 180], ['n', 0], ['n', 0], ['1.1.2', 45]], [['1.2.1', 225], ['j', 0], ['j', 0], ['1.1.2', 45]], [['1.2.1', 225], ['n', 0], ['n', 0], ['1.2.2', 90.0]], [['1.3.1', 270.0], ['j', 0], ['j', 0], ['1.2.2', 90.0]], [['1.3.1', 270.0], ['n', 0], ['n', 0], ['1.3.2', 135.0]], [['1.4.1', 315.0], ['j', 0], ['j', 0], ['1.3.2', 135.0]], [['1.4.1', 315.0], ['n', 0], ['n', 0], ['1.4.2', 180.0]], [['1.5.1', 0], ['j', 0], ['j', 0], ['1.4.2', 180.0]], [['1.5.1', 0], ['n', 0], ['n', 0], ['1.5.2', 225.0]], [['1.6.1', 45.0], ['j', 0], ['j', 0], ['1.5.2', 225.0]], [['1.6.1', 45.0], ['n', 0], ['n', 0], ['1.6.2', 270.0]], [['1.7.1', 90.0], ['j', 0], ['j', 0], ['1.6.2', 270.0]], [['1.7.1', 90.0], ['n', 0], ['n', 0], ['1.7.2', 315.0]]]
    # t2 = {'1.1': [[0.0, 0.0], [0.73, 3.747], [1.461, 5.197], [2.191, 6.238], [2.922, 7.053]], '1.2': [[2.922, 7.053], [6.669, 7.783], [8.119, 8.514], [9.16, 9.244], [9.975, 9.975, 90.0]], '1.3': [[9.975, 9.975], [13.722, 9.245], [15.172, 8.514], [16.213, 7.784], [17.028, 7.053, 135.0]], '1.4': [[17.028, 7.053], [17.758, 3.306], [18.489, 1.856], [19.219, 0.815], [19.95, 0.0, 180.0]], '1.5': [[19.95, 0.0], [19.22, -3.747], [18.489, -5.197], [17.759, -6.238], [17.028, -7.053, 225.0]], '1.6': [[17.028, -7.053], [13.281, -7.783], [11.831, -8.514], [10.79, -9.244], [9.975, -9.975, 270.0]], '1.7': [[9.975, -9.975], [6.228, -9.245], [4.778, -8.514], [3.737, -7.784], [2.922, -7.053, 315.0]]}
    # t3 = {'1.1.1': [0.0, 0.0], '1.1.2': [2.922, 7.053], '1.2.1': [2.922, 7.053], '1.2.2': [9.975, 9.975], '1.3.1': [9.975, 9.975], '1.3.2': [17.028, 7.053], '1.4.1': [17.028, 7.053], '1.4.2': [19.95, 0.0], '1.5.1': [19.95, 0.0], '1.5.2': [17.028, -7.053], '1.6.1': [17.028, -7.053], '1.6.2': [9.975, -9.975], '1.7.1': [9.975, -9.975], '1.7.2': [2.922, -7.053]}
    # s1, s2, s3 = nextStates(t1, t2, t3)
    t1 = [[['1.1.1', 180], ['n', 0], ['1.1.3', 45.0], ['1.1.2', 0]], [['3.1.1', 180], ['j', 0], ['j', 0], ['1.1.2', 0]], [['3.1.1', 180], ['n', 0], ['n', 0], ['3.1.2', 45.0]], [['2.1.1', 225.0], ['j', 0], ['j', 0], ['3.1.2', 45.0]], [['2.1.1', 225.0], ['n', 0], ['2.1.3', 180.0], ['2.1.2', 45.0]], [['3.2.1', 225.0], ['j', 0], ['j', 0], ['2.1.2', 45.0]], [['3.2.1', 225.0], ['n', 0], ['n', 0], ['3.2.2', 90.0]], [['3.3.1', 270.0], ['j', 0], ['j', 0], ['3.2.2', 90.0]], [['3.3.1', 270.0], ['n', 0], ['n', 0], ['3.3.2', 135.0]], [['3.4.1', 315.0], ['j', 0], ['j', 0], ['3.3.2', 135.0]], [['3.4.1', 315.0], ['n', 0], ['n', 0], ['3.4.2', 180.0]], [['3.5.1', 0], ['j', 0], ['j', 0], ['3.4.2', 180.0]], [['3.5.1', 0], ['n', 0], ['n', 0], ['3.5.2', 225.0]], [['3.6.1', 45.0], ['j', 0], ['j', 0], ['3.5.2', 225.0]], [['3.6.1', 45.0], ['n', 0], ['n', 0], ['3.6.2', 270.0]], [['3.7.1', 90.0], ['j', 0], ['j', 0], ['3.6.2', 270.0]], [['3.7.1', 90.0], ['n', 0], ['n', 0], ['3.7.2', 315.0]]]
    t2 = {'1.1': [[0.0, 0.0], [0.73, 3.747], [1.461, 5.197], [2.191, 6.238], [2.922, 7.053], [0.0, 2.5], [0.0, 5.0], [0.0, 7.5], [0.0, 10.0]], '3.1': [[0.0, 10.0], [0.73, 13.747], [1.461, 15.197], [2.191, 16.238], [2.922, 17.053]], '2.1': [[2.922, 17.053], [9.263, 20.377], [8.532, 18.927], [7.802, 17.886], [7.071, 17.071], [4.69, 18.821], [6.458, 20.589], [8.225, 22.356], [9.993, 24.124]], '3.2': [[9.993, 24.124], [13.74, 24.854], [15.19, 25.585], [16.231, 26.315], [17.046, 27.046]], '3.3': [[17.046, 27.046], [20.793, 26.316], [22.243, 25.585], [23.284, 24.855], [24.099, 24.124]], '3.4': [[24.099, 24.124], [24.829, 20.377], [25.56, 18.927], [26.29, 17.886], [27.021, 17.071]], '3.5': [[27.021, 17.071], [26.291, 13.324], [25.56, 11.874], [24.83, 10.833], [24.099, 10.018]], '3.6': [[24.099, 10.018], [20.352, 9.288], [18.902, 8.557], [17.861, 7.827], [17.046, 7.096]], '3.7': [[17.046, 7.096], [13.299, 7.826], [11.849, 8.557], [10.808, 9.287], [9.993, 10.018]]}
    t3 = {'1.1.1': [0.0, 0.0], '1.1.2': [0.0, 10.0], '1.1.3': [2.922, 7.053], '3.1.1': [0.0, 10.0], '3.1.2': [2.922, 17.053], '2.1.1': [2.922, 17.053], '2.1.2': [9.993, 24.124], '2.1.3': [7.071, 17.071], '3.2.1': [9.993, 24.124], '3.2.2': [17.046, 27.046], '3.3.1': [17.046, 27.046], '3.3.2': [24.099, 24.124], '3.4.1': [24.099, 24.124], '3.4.2': [27.021, 17.071], '3.5.1': [27.021, 17.071], '3.5.2': [24.099, 10.018], '3.6.1': [24.099, 10.018], '3.6.2': [17.046, 7.096], '3.7.1': [17.046, 7.096], '3.7.2': [9.993, 10.018]}
    s1, s2, s3 = nextStates(t1, t2, t3)
    print(s1)
    
def test():
    piece_getter()
    
    # initialise variables
    state = []
    coords = {}
    keyCoords = {}
    
    
    state, coords, keyCoords = nextStates(state, coords, keyCoords)
    #actions = [2, 2, 0]
    #actions = [4, 2, 0]
    #actions = [2,2,2,2,4,4,3]
    actions = [1,1,1,1,3,3,2]
    while actions != []:
        print("STARTRTTT")
        i = 0 
        stateList, coordsList, keyCoordsList = nextStates(state, coords, keyCoords)
        # while i < len(stateList):
        #     print("state " + str(i), stateList[i])
        #     print("")
        #     print("coords " + str(i), coordsList[i])
        #     print("")
        #     print("keyCoords " + str(i), keyCoordsList[i])
        #     print("")
        #     i = i + 1
        index = actions.pop(0)
        state = stateList[index]
        coords = coordsList[index]
        keyCoords = keyCoordsList[index]
        
    # while ([], [], []) != nextStates(state, coords, keyCoords):
    #     stateList, coordsList, keyCoordsList = nextStates(state, coords, keyCoords)
    #     state = stateList[0]
    #     coords = coordsList[0]
    #     keyCoords =  keyCoordsList[0]
    
    #stateList, coordsList, keyCoordsList = nextStates(state, coords, keyCoords)
    #stateList, coordsList, keyCoordsList = nextStates(state, coords, keyCoords)
    #print(stateList)
    # print("")
    # print("state[0] ",stateList[0])
    # print("")
    # print("state[1] ",stateList[1])
    # #print(coordsList)
    # print("")
    # print("coords[0] ", coordsList[0])
    # print("")
    # print("coords[1] ", coordsList[1])
    # print("")
    # print("keyCoords[0] ", keyCoordsList[0])
    # print("")
    # print("keyCoords[1] ", keyCoordsList[1])
    print("here we are")
    i = 0
    # while i < len(stateList):
    #     print("state " + str(i), stateList[i])
    #     print("")
    #     print("coords " + str(i), coordsList[i])
    #     print("")
    #     print("keyCoords " + str(i), keyCoordsList[i])
    #     print("")
    #     i = i + 1
    for i in coords:
        print(i)
        print(coords[i])
    for i in keyCoords:
        print(i)
        print(keyCoords[i])
    print(state)
#tester()
#aStar()        
#beginProgram()
#breadthsearch()
#tester()
#output()
#piece_getter()
#preMCTSGlo()
initMCTS()

seconds = time.time() - start_time
print("Time in seconds since the start", seconds)
# piece_getter()
# print(calcCoords([0.0,0.0], pieceID[2], 0))


