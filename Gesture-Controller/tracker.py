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
    angles[3,0] = np.arccos(np.clip(a.dot(b) / (np.linalg.norm(a)*np.linalg.norm(b)), -1, 1))
    
    
    return angles  


if __name__ == '__main__':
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
                    
                    h, w, _ = frame.shape
                    
                    pixelPoints = [(int(lm[0]*w), int(lm[1]*h)) for lm in points]
                    
                    for start, end in HAND_CONNECTIONS:
                        cv2.line(frame, pixelPoints[start], pixelPoints[end], (255, 0, 0), 2)
                    
                    for point in pixelPoints:
                        cv2.circle(frame, point, 5, (0,255,0), -1)
                    
            cv2.imshow("HandBot", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break 
            
        cap.release()  
        
    cv2.destroyAllWindows()