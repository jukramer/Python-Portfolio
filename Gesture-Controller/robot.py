### DISCLAIMER - ROBOT SIMULATION GENERATED USING CLAUDE ###
import math
import threading
import time
from collections import Counter, deque

import cv2
import mediapipe as mp
import numpy as np
import pygame

from tracker import options, HandLandmarker, HAND_CONNECTIONS, getAngles
from gradientboost import GradientBoost

CAMERA_INDEX = 1             
TRAINING_CSV = 'trainingData.csv'

COMMANDS = {
    0: ('FORWARD', 1.0,  1.0),
    1: ('STOP',    0.0,  0.0),
    2: ('LEFT',   -0.6,  0.6),   
    3: ('RIGHT',   0.6, -0.6),   
}
STOP_LABEL = 1               

SMOOTHING_WINDOW = 5            
MAX_WHEEL_SPEED = 220.0          
WHEEL_ACCEL = 600.0              
WHEEL_BASE = 44.0               

WIN_W, WIN_H = 1000, 640
ARENA = pygame.Rect(20, 20, 640, 600)
CAM_SIZE = (320, 240)


def trainModel():
    data = np.loadtxt(TRAINING_CSV, delimiter=',', skiprows=1)
    X = data[:, :-1]
    y = data[:, -1].astype(int).reshape(-1, 1)

    n = X.shape[0]
    split = int(0.9 * n)
    gb = GradientBoost((0, 1, 2, 3), 0.1, 5, 10, 2, 2, 1) 
    gb.train(X[:split], y[:split])

    if split < n:
        acc = np.mean(gb.pred(X[split:]) == y[split:])
        print(f'Held-out accuracy: {acc:.2%}')
    return gb


class GestureController(threading.Thread):
    def __init__(self, model):
        super().__init__(daemon=True)
        self.model = model
        self.lock = threading.Lock()
        self.running = True
        self.command = STOP_LABEL       
        self.handSeen = False
        self.frame = None            
        self.error = None

    def stop(self):
        self.running = False

    def snapshot(self):
        with self.lock:
            return self.command, self.handSeen, self.frame, self.error

    def run(self):
        history = deque(maxlen=SMOOTHING_WINDOW)
        cap = cv2.VideoCapture(CAMERA_INDEX)
        if not cap.isOpened():
            self.error = f'Could not open camera {CAMERA_INDEX}'
            return

        startTime = time.monotonic()
        lastTs = -1
        try:
            with HandLandmarker.create_from_options(options) as detector:
                while self.running:
                    ok, frame = cap.read()
                    if not ok:
                        self.error = 'Camera read failed'
                        break

                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    mpImage = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

                    ts = int((time.monotonic() - startTime) * 1000)
                    if ts <= lastTs:
                        ts = lastTs + 1
                    lastTs = ts
                    res = detector.detect_for_video(mpImage, ts)

                    label = None
                    if res.hand_landmarks:
                        hand = res.hand_landmarks[0]          
                        h, w, _ = rgb.shape
                        px = [np.array((int(lm.x * w), int(lm.y * h))) for lm in hand]

                        feats = getAngles(px).reshape(1, -1)
                        if np.all(np.isfinite(feats)):
                            label = int(self.model.pred(feats)[0, 0])

                        for a, b in HAND_CONNECTIONS:
                            cv2.line(rgb, tuple(px[a]), tuple(px[b]), (255, 0, 0), 2)
                        for p in px:
                            cv2.circle(rgb, tuple(p), 4, (0, 255, 0), -1)

                    history.append(STOP_LABEL if label is None else label)
                    smoothed = Counter(history).most_common(1)[0][0]

                    small = cv2.resize(rgb, CAM_SIZE)
                    with self.lock:
                        self.command = smoothed
                        self.handSeen = label is not None
                        self.frame = small
        except Exception as e:                              
            self.error = f'{type(e).__name__}: {e}'
        finally:
            cap.release()


class SimRobot:
    def __init__(self, x, y):
        self.x0, self.y0 = x, y
        self.reset()

    def reset(self):
        self.x, self.y = self.x0, self.y0
        self.theta = math.pi / 2          
        self.vL = 0.0
        self.vR = 0.0
        self.trail = deque(maxlen=600)

    def update(self, targetL, targetR, dt, bounds):
        step = WHEEL_ACCEL * dt
        self.vL += max(-step, min(step, targetL - self.vL))
        self.vR += max(-step, min(step, targetR - self.vR))

        v = (self.vL + self.vR) / 2.0
        w = (self.vR - self.vL) / WHEEL_BASE   
        self.theta += w * dt
        self.x += v * math.cos(self.theta) * dt
        self.y -= v * math.sin(self.theta) * dt   

        m = 24
        self.x = max(bounds.left + m, min(bounds.right - m, self.x))
        self.y = max(bounds.top + m, min(bounds.bottom - m, self.y))

        if not self.trail or math.hypot(self.x - self.trail[-1][0],
                                        self.y - self.trail[-1][1]) > 3:
            self.trail.append((self.x, self.y))

    def _toScreen(self, fwd, left):
        c, s = math.cos(self.theta), math.sin(self.theta)
        return (self.x + fwd * c - left * s,
                self.y - (fwd * s + left * c))

    def draw(self, surf):
        L = 26                                  
        W = WHEEL_BASE / 2 - 4                
        body = [self._toScreen(f, l) for f, l in
                [(L, W), (L, -W), (-L, -W), (-L, W)]]
        pygame.draw.polygon(surf, (70, 130, 220), body)
        pygame.draw.polygon(surf, (20, 40, 90), body, 2)

        for side in (+1, -1):
            wheel = [self._toScreen(f, side * (WHEEL_BASE / 2) + dl)
                     for f, dl in [(14, 4), (14, -4), (-14, -4), (-14, 4)]]
            pygame.draw.polygon(surf, (30, 30, 30), wheel)

        tail = self._toScreen(0, 0)
        tip = self._toScreen(L + 12, 0)
        pygame.draw.line(surf, (255, 200, 40), tail, tip, 4)
        pygame.draw.circle(surf, (255, 200, 40), (int(tip[0]), int(tip[1])), 6)


def drawGrid(surf, rect, spacing=40):
    for x in range(rect.left, rect.right, spacing):
        pygame.draw.line(surf, (45, 48, 55), (x, rect.top), (x, rect.bottom))
    for y in range(rect.top, rect.bottom, spacing):
        pygame.draw.line(surf, (45, 48, 55), (rect.left, y), (rect.right, y))


def drawWheelBar(surf, font, label, value, x, y):
    w, h = 120, 16
    pygame.draw.rect(surf, (60, 60, 70), (x, y, w, h))
    mid = x + w // 2
    frac = max(-1, min(1, value / MAX_WHEEL_SPEED))
    bar = int(frac * w / 2)
    colour = (90, 200, 120) if frac >= 0 else (220, 100, 90)
    pygame.draw.rect(surf, colour, (min(mid, mid + bar), y, abs(bar), h))
    pygame.draw.line(surf, (200, 200, 200), (mid, y - 2), (mid, y + h + 2))
    surf.blit(font.render(f'{label} {value:6.0f}', True, (210, 210, 210)), (x + w + 10, y - 2))


def robotMain():
    print('Training classifier...')
    model = trainModel()

    controller = GestureController(model)
    controller.start()

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption('HandBot')
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('consolas', 18)
    big = pygame.font.SysFont('consolas', 34, bold=True)

    robot = SimRobot(ARENA.centerx, ARENA.centery)
    showTrail = True
    panelX = ARENA.right + 20

    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif e.key == pygame.K_r:
                    robot.reset()
                elif e.key == pygame.K_t:
                    showTrail = not showTrail

        cmd, handSeen, frame, error = controller.snapshot()
        name, fL, fR = COMMANDS.get(cmd, COMMANDS[STOP_LABEL])
        robot.update(fL * MAX_WHEEL_SPEED, fR * MAX_WHEEL_SPEED, dt, ARENA)

        screen.fill((24, 26, 30))
        pygame.draw.rect(screen, (32, 35, 40), ARENA)
        drawGrid(screen, ARENA)
        pygame.draw.rect(screen, (120, 120, 130), ARENA, 2)

        if showTrail and len(robot.trail) > 1:
            pygame.draw.lines(screen, (80, 90, 120), False, list(robot.trail), 2)
        robot.draw(screen)

        if frame is not None:
            surf = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
            screen.blit(surf, (panelX, 20))
        pygame.draw.rect(screen, (120, 120, 130), (panelX, 20, *CAM_SIZE), 2)

        y = 20 + CAM_SIZE[1] + 24
        screen.blit(font.render('Gesture command', True, (150, 150, 160)), (panelX, y))
        colour = (90, 200, 120) if handSeen else (220, 100, 90)
        screen.blit(big.render(name, True, colour), (panelX, y + 24))
        screen.blit(font.render('hand detected' if handSeen else 'no hand -> STOP',
                                True, colour), (panelX, y + 70))

        y += 110
        drawWheelBar(screen, font, 'L', robot.vL, panelX, y)
        drawWheelBar(screen, font, 'R', robot.vR, panelX, y + 30)
        v = (robot.vL + robot.vR) / 2
        w = math.degrees((robot.vR - robot.vL) / WHEEL_BASE)
        screen.blit(font.render(f'v = {v:6.1f} px/s', True, (210, 210, 210)), (panelX, y + 70))
        screen.blit(font.render(f'w = {w:6.1f} deg/s', True, (210, 210, 210)), (panelX, y + 94))

        screen.blit(font.render('R reset  T trail  ESC quit', True, (120, 120, 130)),
                    (panelX, WIN_H - 36))

        if error:
            screen.blit(font.render(error, True, (255, 120, 120)), (ARENA.left + 10, ARENA.top + 8))

        pygame.display.flip()

    controller.stop()
    controller.join(timeout=2)
    pygame.quit()


if __name__ == '__main__':
    robotMain()