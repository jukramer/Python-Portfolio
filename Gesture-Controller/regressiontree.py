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
    
    np.clip(angles, -1, 1, out=angles) # for stability    
    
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
        self._lambda = 0.1
        
    # Pass None/0 to keep existing config
    def setConfig(self, maxDepth, minSamplesSplit, minSamplesLeaf):
        if maxDepth: self._maxDepth = maxDepth 
        if minSamplesSplit: self._minSamplesSplit = minSamplesSplit 
        if minSamplesLeaf: self._minSamplesLeaf = minSamplesLeaf 
        
    def pred(self, X : np.ndarray):
        y : np.ndarray = np.zeros((X.shape[0],1))
        for i in range(X.shape[0]):
            node = self._root
            y[i,:] = self._predNode(node, X[i,:])
            
        return y
    
    def _predNode(self, node : Node, Xrow):
        if node.value is not None:
            return node.value
        
        if Xrow[node.feature] <= node.threshold:
            return self._predNode(node.left, Xrow)
        elif Xrow[node.feature] > node.threshold:
            return self._predNode(node.right, Xrow)
        
    def train(self, X, y):
        self._root = self._buildTree(X, y, 0)
        print('Trained successfully.')
        
    def _buildTree(self, X, y, depth):
        if depth >= self._maxDepth or y.shape[0] <= self._minSamplesLeaf:
            return Node(value=np.mean(y))

        split = self._splitNode(X, y)
        if split is None:
            return Node(value = np.mean(y))
        
        xLeft, xRight, yLeft, yRight, feature, threshold = split
        
        node = Node(feature, threshold)
        node.left = self._buildTree(xLeft, yLeft, depth+1)
        node.right = self._buildTree(xRight, yRight, depth+1)
        
        return node
    
    def _splitNode(self, X: np.ndarray, y: np.ndarray):
        if X.shape[0] < self._minSamplesSplit:
            return None

        nFeatures = X.shape[1]
        featureSplit = 0
        thresholdSplit = 0
        gainGlob = -np.inf
        splitFound = False

        for feature in range(nFeatures):
            idxSort = X.argsort(axis=0)[:, feature]
            xSorted = X[idxSort, :]
            ySorted = y[idxSort, :]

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

        mask = X[:, featureSplit] <= thresholdSplit

        xLeft = X[mask, :]
        xRight = X[~mask, :]
        yLeft = y[mask, :]
        yRight = y[~mask, :]

        return xLeft, xRight, yLeft, yRight, featureSplit, thresholdSplit
            
    # returns array of indices for thresholds in order best-worst
    def _thresholdEval(self, X, y, thresholds):
        gains = []
        for threshold in thresholds:
            nLeft = X[X <= threshold].shape[0]
            yLeft = y[:nLeft,:]
            yRight = y[nLeft:,:]
            gains.append(self._splitGain(yLeft, yRight))
        
        gains = np.array(gains)
        idxSort = np.argsort(gains)[::-1]
        
        return thresholds[idxSort], gains[idxSort]
        
    def _splitGain(self, yLeft, yRight):
        SSEold = self._SSE(np.concatenate([yLeft, yRight]))
        return SSEold - self._SSE(yLeft) - self._SSE(yRight)
    
    def _candidateThresholds(self, X : np.ndarray):
        return 0.5*(X[:-1] + X[1:])   
        
    def _SSE(self, X):
        return np.sum((X-np.mean(X))**2)
    
    
class NewtonTree(RegressionTree):
    def __init__(self, maxDepth, minSamplesSplit, minSamplesLeaf, regParam):
        super().__init__(maxDepth, minSamplesSplit, minSamplesLeaf)    
        self._lambda = regParam
    
    def train(self, X, y, G, H):
        self._root = self._buildTree(X, y, G, H, 0)
        print('Trained successfully.')
    
    def _buildTree(self, X, y, G, H, depth):
        if depth >= self._maxDepth or y.shape[0] <= self._minSamplesLeaf:
            return Node(value=self._leafVal(G, H))

        split = self._splitNode(X, y, G, H)
        if split is None:
            return Node(value=self._leafVal(G, H))
        
        xLeft, xRight, yLeft, yRight, GLeft, GRight, HLeft, HRight, feature, threshold = split
        
        node = Node(feature, threshold)
        node.left = self._buildTree(xLeft, yLeft, GLeft, HLeft, depth+1)
        node.right = self._buildTree(xRight, yRight, GRight, HRight, depth+1)
        
        return node
    
    def _splitNode(self, X, y, G, H):
        if X.shape[0] < self._minSamplesSplit:
                    return None
        
        nFeatures = X.shape[1]
        featureSplit = 0
        thresholdSplit = 0
        gainGlob = -np.inf
        splitFound = False

        for feature in range(nFeatures):
            idxSort = X.argsort(axis=0)[:, feature]
            xSorted = X[idxSort, :]
            ySorted = y[idxSort, :]
            GSorted = G[idxSort, :]
            HSorted = H[idxSort, :]

            thresholds = self._candidateThresholds(xSorted[:, feature])
            thresholdsRanked, gains = self._thresholdEval(xSorted[:, feature], ySorted, GSorted, HSorted, thresholds)

            for gain, threshold in zip(gains, thresholdsRanked):
                xLeft = xSorted[xSorted[:, feature] <= threshold, :]
                xRight = xSorted[xSorted[:, feature] > threshold, :]

                if (xLeft.shape[0] >= self._minSamplesLeaf and xRight.shape[0] >= self._minSamplesLeaf):

                    if gain > gainGlob:
                        featureSplit = feature
                        thresholdSplit = threshold
                        gainGlob = gain
                        splitFound = True

                    break

        if not splitFound or gainGlob <= 0:
            return None

        mask = X[:, featureSplit] <= thresholdSplit

        xLeft = X[mask, :]
        xRight = X[~mask, :]
        yLeft = y[mask, :]
        yRight = y[~mask, :]
        GLeft = G[mask, :]
        GRight = G[~mask, :]
        HLeft = H[mask, :]
        HRight = H[~mask, :]

        return xLeft, xRight, yLeft, yRight, GLeft, GRight, HLeft, HRight, featureSplit, thresholdSplit
        
    def _thresholdEval(self, X, y, G, H, thresholds):
        gains = []
        for threshold in thresholds:
            nLeft = X[X <= threshold].shape[0]
            GLeft = G[:nLeft,:]
            GRight = G[nLeft:,:]
            HLeft = H[:nLeft,:]
            HRight = H[nLeft:,:]
            
            gains.append(self._splitGain(GLeft, GRight, HLeft, HRight))
        
        gains = np.array(gains)
        idxSort = np.argsort(gains)[::-1]
        
        return thresholds[idxSort], gains[idxSort]    
        
    def _splitGain(self, GLeft, GRight, HLeft, HRight):
        G = np.concatenate([GLeft, GRight])
        H = np.concatenate([HLeft, HRight])
        
        return 0.5 * (np.sum(GLeft)**2/(np.sum(HLeft)+self._lambda)
                    + np.sum(GRight)**2/(np.sum(HRight)+self._lambda)
                    - np.sum(G)**2/(np.sum(H)+self._lambda))
        
    def _leafVal(self, G, H):
        return np.sum(G)/(np.sum(H) + self._lambda)
    
if __name__ == '__main__':
    tree = RegressionTree(np.inf, 2, 2)
    X = np.array([[2, 3],
                      [1, 2],
                      [5, 2],
                      [5, 6],
                      [7, 2],
                      [9, 0], 
                      [8, 2], 
                      [1, 1],
                      [7, 4]])
    
    y = np.array([1,6,3,7,9,4,3,7,0])[:,None]
    tree.train(X, y)
    
    print(tree.pred(X))