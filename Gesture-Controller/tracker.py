import cv2 
import mediapipe as mp
import numpy as np

# MediaPipe config
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path = "hand_landmarker.task"),
    running_mode=VisionRunningMode.VIDEO,
    num_hands=1
)

with HandLandmarker.create_from_options(options) as detector:
    cap = cv2.VideoCapture(0)
    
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
                print('Landmark array: ', points.shape)
                
                h, w, _ = frame.shape
                
                for x, y, z in points:
                    px = int(x*w)
                    py = int(y*h)
                    cv2.circle(frame, (px,py), 5, (0,255,0), -1)
                
        cv2.imshow("HandBot", frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break 
        
    cap.release() 
    
cv2.destroyAllWindows()
        
    


class HandTracker:
    def __init__(self, maxHands, detectionConf, trackingConf):
        self.mpHands = mp.solutions.hands
        self.mpDraw = mp.solutions.drawing_utils
        
        self.hands = self.mpHands.Hands(static_image_mode=False, max_num_hands=maxHands, min_detection_confidence=detectionConf, min_tracking_confidence=trackingConf)