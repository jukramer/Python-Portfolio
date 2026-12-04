from regressiontree import *
import cv2 
import mediapipe as mp
from robot import *
from tracker import *
from gradientboost  import *

def camMain():
    with HandLandmarker.create_from_options(options) as detector:
        cap = cv2.VideoCapture(1)
        
        while cap.isOpened():
            success, frame = cap.read()
            
            if not success:
                break
            
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            mpImage = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            
            timestamp = int(cap.get(cv2.CAP_PROP_POS_MSEC))
            res = detector.detect_for_video(mpImage, timestamp)
            
            if res.hand_landmarks:
                for hand in res.hand_landmarks:
                    points = np.array([[lm.x, lm.y, lm.z] for lm in hand])
                    
                    h, w, _ = frame.shape
                    
                    pixelPoints = [np.array((int(lm[0]*w), int(lm[1]*h))) for lm in points]
                    
                    # Draw hand skeleton on camera feed
                    for start, end in HAND_CONNECTIONS:
                        cv2.line(frame, pixelPoints[start], pixelPoints[end], (255, 0, 0), 2)
                    
                    for point in pixelPoints:
                        cv2.circle(frame, point, 5, (0,255,0), -1)
                        
                    
            cv2.imshow("HandBot", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break 
            
        cap.release()  
    
    cv2.destroyAllWindows()


def trainGB():
    data = np.loadtxt('trainingData.csv', delimiter=',', skiprows=1)
    nRows = data.shape[0]
    X = data[:,:-1]
    y = data[:,-1].astype(int).reshape(-1,1)
    XTrain = X[:int(0.9*nRows),:]
    xTest = X[int(0.9*nRows):,:]
    yTrain = y[:int(0.9*nRows),:]
    yTest = y[int(0.9*nRows):,:]
    
    gb = GradientBoost((0,1,2,3), 0.1, 5, 10, 2, 2, 1)
    
    
if __name__ == '__main__':
    robotMain() # Run for full controller + sim
    # camMain() # Run to show webcam with hand skeleton overlay