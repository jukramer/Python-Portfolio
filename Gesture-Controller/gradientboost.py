from regressiontree import *


class GradientBoost:
    def __init__(self, lr, nEstimators, maxDepth, minSamplesSplit, minSamplesLeaf, classes):
        self._lr = lr
        self._nEstimators = nEstimators
        self._maxDepth = maxDepth
        self._minSamplesSplit = minSamplesSplit
        self._minSamplesLeaf = minSamplesLeaf
        self._classes = classes
        self._nClasses = len(classes)
        
        self._estimators = [
            [RegressionTree(maxDepth, minSamplesSplit, minSamplesLeaf) for _ in range(nEstimators)] for _ in range(self._nClasses)
        ]
       
    def pred(self, X):
        F = self._F0
        for tree in self._estimators:
            F += self._lr*tree.pred(X)
            
        return F
     
    def train(self, X, y):
        Y = self._labelToOneHot(y)
        logits = []
        for cls in self._classes:
            if np.count_nonzero(y==cls) == 0:
                logits.append(0)
            logits.append(np.log10(np.count_nonzero(y==cls)/np.shape(y)[0]))
        
        F0 = np.array(logits)[None,:]
        F0 = np.tile(F0, (y.shape[0], 1))
        F = F0
        
        P = self._softmax(F) # Probabilities
        G = Y - P # Gradients
        H = P * (1 - P) # Hessians
        
        
        
        
            
        # self._F0 = np.mean(y)
        # F = self._F0
        # for tree in self._estimators:
        #     r = y - F
            
        #     tree.train(X, r)
        #     F += self._lr*tree.pred(X)
         
    def _softmax(self, F):    
        F = F - np.max(F, axis=1, keepdims=True) # subtract max per row for stability
        return np.exp(F)/np.sum(np.exp(F), axis=1, keepdims=True)
            
    def _crossEntropyLoss(self, y, p):
        return np.sum(-y*np.log10(p))
    
    def _labelToOneHot(self, y : np.ndarray):
        y = y.flatten()
        Y = np.zeros((y.shape[0], np.max(y) + 1))
        Y[np.arange(y.shape[0]), y] = 1
        
        return Y