from regressiontree import *

class GradientBoost:
    def __init__(self, classes, lr, nEstimators, maxDepth, minSamplesSplit, minSamplesLeaf, regParam):
        self._lr = lr
        self._nEstimators = nEstimators
        self._maxDepth = maxDepth
        self._minSamplesSplit = minSamplesSplit
        self._minSamplesLeaf = minSamplesLeaf
        self._classes = np.sort(classes)
        self._nClasses = len(classes)
        self._lambda = regParam
        
        self._estimators = [
            [NewtonTree(maxDepth, minSamplesSplit, minSamplesLeaf, regParam) for _ in range(nEstimators)] for cls in classes
        ]
       
    def pred(self, X):
        F = np.tile(self._F0, (X.shape[0], 1))
        
        for i in range(self._nClasses):
            T = 0
            for tree in self._estimators[i]:
                T += tree.pred(X)
            F[:,i:i+1] += self._lr*T
            
        P = self._softmax(F)
        
        return self._classes[np.argmax(P, axis=1)][:,None]
            
    def train(self, X, y):
        logits = []
        for cls in self._classes:
            if np.count_nonzero(y==cls) == 0:
                raise ValueError(f'Class {cls} does not appear in training data.')
            logits.append(np.log(np.count_nonzero(y==cls)/np.shape(y)[0]))
        
        Y = self._labelToOneHot(y)
        
        F0 = np.array(logits)[None,:]
        self._F0 = F0 # Untiled
        F0 = np.tile(F0, (y.shape[0], 1)) # Tiled
        F = F0
        
        for i in range(self._nEstimators):
            P = self._softmax(F) # Probabilities
            G = Y - P # Gradients
            H = P * (1 - P) # Hessians
            
            for j, cls in enumerate(self._classes):
                print(F.shape)
                
                Gcls = G[:,j:j+1]
                Hcls = H[:,j:j+1]
                
                tree = self._estimators[j][i]
                tree.train(X, y, Gcls, Hcls)
                F[:,j:j+1] += self._lr * tree.pred(X)
            
    def _softmax(self, F):    
        F = F - np.max(F, axis=1, keepdims=True) # subtract max per row for stability
        return np.exp(F)/np.sum(np.exp(F), axis=1, keepdims=True)
            
    def _crossEntropyLoss(self, y, p):
        return np.sum(-y*np.log(p))
    
    def _labelToOneHot(self, y : np.ndarray):
        y = y.flatten()
        idx = np.searchsorted(self._classes, y)
        Y = np.zeros((y.shape[0], self._nClasses))
        Y[np.arange(y.shape[0]), idx] = 1
        
        return Y
    

if __name__ == '__main__':
    gb = GradientBoost((0, 1, 2), 0.1, 3, 10, 2, 2, 1)
    X = np.array([[1, 2, 1],
                  [2, 1, 2], 
                  [3, 3, 3],
                  [8, 8, 8], 
                  [5, 5, 5],
                  [6, 9, 6], 
                  [7, 7, 7],
                  [8, 8, 8],
                  [9, 9, 9]])
    y = np.array([0,0,0,1,1,1,2,2,2])[:,None]
    print(X)
    print(y)
    
    gb.train(X, y)
    print(gb.pred(X))
    