from classifier import *
import cv2 
import mediapipe as mp
from robot import *
from tracker import *

def main():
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
                    
                    # Draw hand skeleton on camera feed
                    for start, end in HAND_CONNECTIONS:
                        cv2.line(frame, pixelPoints[start], pixelPoints[end], (255, 0, 0), 2)
                    
                    for point in pixelPoints:
                        cv2.circle(frame, point, 5, (0,255,0), -1)
                        
                    print(pixelPoints)
                    try:
                        Classifier.getAngles(pixelPoints)
                        print(pixelPoints)
                    except:
                        # print('no hand detected')
                        pass
                    
            cv2.imshow("HandBot", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break 
            
        cap.release()  
    
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()

# if __name__ == '__main__':
#     p = Pose(0, 0, 0)
#     rob = Robot(p, 0.2, 0.05, np.inf)
#     rob.update(100, 0, 0.01)
#     print(rob.pose.x, rob.pose.y, rob.pose.theta)