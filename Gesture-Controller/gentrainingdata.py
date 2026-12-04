import csv
import cv2 
import mediapipe as mp
import time
from tracker import *

SAMPLING_RATE = 5
INT = 1/SAMPLING_RATE
LABEL = 3 # 0: open, 1; fist, 2: raised index, 3: peace

lastTime = 0    

with open('trainingData.csv', 'a+', newline='') as f:
    writer = csv.writer(f)
    
    with HandLandmarker.create_from_options(options) as detector:
        cap = cv2.VideoCapture(1)
        
        while cap.isOpened():
            success, frame = cap.read()
            
            if not success:
                break
            
            # Drawing webcam, extracting angles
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
                        
                    # Record angles
                    if cv2.waitKey(1) & 0xFF == ord('s'):
                        currentTime = time.time()
                        if currentTime - lastTime > INT:
                            angles = getAngles(pixelPoints)
                            writer.writerow([*angles.flatten(), LABEL])
                            print(f'{sum(1 for line in f)-1} frames captured.')
                        
            cv2.imshow("HandBot", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break 
            
        cap.release()  
    
    cv2.destroyAllWindows()