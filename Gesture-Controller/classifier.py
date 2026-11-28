import numpy as np

HAND_CONNECTIONS = [
    # Thumb
    (0, 1), (1, 2), (2, 3), (3, 4),

    # Index finger
    (0, 5), (5, 6), (6, 7), (7, 8),

    # Middle finger
    (0, 9), (9, 10), (10, 11), (11, 12),

    # Ring finger
    (0, 13), (13, 14), (14, 15), (15, 16),

    # Pinky
    (0, 17), (17, 18), (18, 19), (19, 20),

    # Palm
    (5, 9), (9, 13), (13, 17)
]

def getAngles(pixelPoints):
    angles = np.zeros((4,1))
    
    # index
    a: np.ndarray = pixelPoints[8]-pixelPoints[6]
    b: np.ndarray = pixelPoints[5]-pixelPoints[6]
    angles[0,0] = np.arccos(a.dot(b) / (np.linalg.norm(a)*np.linalg.norm(b)))
    
    # middle
    a: np.ndarray = pixelPoints[12]-pixelPoints[10]
    b: np.ndarray = pixelPoints[9]-pixelPoints[10]
    angles[1,0] = np.arccos(a.dot(b) / (np.linalg.norm(a)*np.linalg.norm(b)))
    
    # ring
    a: np.ndarray = pixelPoints[16]-pixelPoints[14]
    b: np.ndarray = pixelPoints[13]-pixelPoints[14]
    angles[2,0] = np.arccos(a.dot(b) / (np.linalg.norm(a)*np.linalg.norm(b)))
    
    # pinky
    a: np.ndarray = pixelPoints[20]-pixelPoints[18]
    b: np.ndarray = pixelPoints[17]-pixelPoints[18]
    angles[3,0] = np.arccos(a.dot(b) / (np.linalg.norm(a)*np.linalg.norm(b)))    
    
    return angles  


class Node:
    def __init__(self, feature=None, threshold=None, value=None):
        self.feature = feature
        self.threshold = threshold
        self.left = None
        self.right = None
        self.value = value


class RegressionTree:
    _maxDepth : int
    _minSamplesSplit : int
    _minSamplesLeaf : int
    
    def __init__(self, maxDepth, minSamplesSplit, minSamplesLeaf):
        self._maxDepth = maxDepth
        self._minSamplesSplit = minSamplesSplit
        self._minSamplesLeaf = minSamplesLeaf
        
    # Pass None/0 to keep existing config
    def setConfig(self, maxDepth, minSamplesSplit, minSamplesLeaf):
        if maxDepth: self._maxDepth = maxDepth 
        if minSamplesSplit: self._minSamplesSplit = minSamplesSplit 
        if minSamplesLeaf: self._minSamplesLeaf = minSamplesLeaf 
        
    def pred(self, xVals):
        yVals = np.zeros((xVals.shape[0],1))
        for i in range(xVals.shape[0]):
            node = self._root
            yVals[i,:] = self._predNode(node, xVals[i,:])
            
        return yVals
    
    def _predNode(self, node : Node, xVal):
        if node.value is not None:
            return node.value
        
        if xVal[node.feature] <= node.threshold:
            return self._predNode(node.left, xVal)
        elif xVal[node.feature] > node.threshold:
            return self._predNode(node.right, xVal)
        
    def train(self, xVals, yVals):
        self._root = self._buildTree(xVals, yVals, 0)
        print('Trained successfully.')
        
    def _buildTree(self, xVals, yVals, depth):
        if depth >= self._maxDepth or yVals.shape[0] <= self._minSamplesLeaf:
            return Node(value=np.mean(yVals))

        split = self._splitNode(xVals, yVals)
        if split is None:
            return Node(value = np.mean(yVals))
        
        xLeft, xRight, yLeft, yRight, feature, threshold = split
        
        node = Node(feature, threshold)
        node.left = self._buildTree(xLeft, yLeft, depth+1)
        node.right = self._buildTree(xRight, yRight, depth+1)
        
        return node
    
    def _splitNode(self, xVals: np.ndarray, yVals: np.ndarray):
        if xVals.shape[0] < self._minSamplesSplit:
            return None

        nFeatures = xVals.shape[1]
        featureSplit = 0
        thresholdSplit = 0
        gainGlob = -np.inf
        splitFound = False

        for feature in range(nFeatures):
            idxSort = xVals.argsort(axis=0)[:, feature]
            xSorted = xVals[idxSort, :]
            ySorted = yVals[idxSort, :]

            thresholds = self._candidateThresholds(xSorted[:, feature])
            thresholdsRanked, gains = self._thresholdEval(xSorted[:, feature], ySorted, thresholds)

            for gain, threshold in zip(gains, thresholdsRanked):
                xLeft = xSorted[xSorted[:, feature] <= threshold, :]
                xRight = xSorted[xSorted[:, feature] > threshold, :]

                if (xLeft.shape[0] >= self._minSamplesLeaf
                        and xRight.shape[0] >= self._minSamplesLeaf):

                    if gain > gainGlob:
                        featureSplit = feature
                        thresholdSplit = threshold
                        gainGlob = gain
                        splitFound = True

                    break

        if not splitFound or gainGlob <= 0:
            return None

        mask = xVals[:, featureSplit] <= thresholdSplit

        xLeft = xVals[mask, :]
        xRight = xVals[~mask, :]
        yLeft = yVals[mask, :]
        yRight = yVals[~mask, :]

        return xLeft, xRight, yLeft, yRight, featureSplit, thresholdSplit
            
    # returns array of indices for thresholds in order best-worst
    def _thresholdEval(self, xVals, yVals, thresholds):
        gains = []
        for threshold in thresholds:
            nLeft = xVals[xVals <= threshold].shape[0]
            yLeft = yVals[:nLeft,:]
            yRight = yVals[nLeft:,:]
            gains.append(self._splitGain(yLeft, yRight))
        
        gains = np.array(gains)
        idxSort = np.argsort(gains)[::-1]
        
        return thresholds[idxSort], gains[idxSort]
        
    def _splitGain(self, yLeft, yRight):
        SSEold = self._SSE(np.concatenate([yLeft, yRight]))
        return SSEold - self._SSE(yLeft) - self._SSE(yRight)
    
    def _candidateThresholds(self, xVals : np.ndarray):
        return 0.5*(xVals[:-1] + xVals[1:])   
        
    def _SSE(self, xVals):
        return np.sum((xVals-np.mean(xVals))**2)
    
    
if __name__ == '__main__':
    tree = RegressionTree(np.inf, 2, 2)
    xVals = np.array([[2, 3],
                      [1, 2],
                      [5, 2],
                      [5, 6],
                      [7, 2],
                      [9, 0], 
                      [8, 2], 
                      [1, 1],
                      [7, 4]])
    
    yVals = np.array([1,6,3,7,9,4,3,7,0])[:,None]
    tree.train(xVals, yVals)
    
    print(tree.pred(xVals))