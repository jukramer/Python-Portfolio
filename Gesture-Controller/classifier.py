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


class Classifier:
    def __init__(self):
        pass
    
    @staticmethod
    def getAngles(self, pixelPoints):
        print(pixelPoints)
        # angles = np.array()
        