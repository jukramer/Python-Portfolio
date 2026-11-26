import numpy as np


class Pose:
    x: float
    y: float
    theta: float
    
    def __init__(self, x, y, theta):
        self.x = x
        self.y = y
        self.theta = theta
        
    def __neg__(self):
        return Pose(-self.x, -self.y, -self.theta)
        
    def __add__(self, other):
        return Pose(self.x + other.x, self.y + other.y, self.theta + other.theta)
        
    def __iadd__(self, other):
        self.x += other.x
        self.y += other.y
        self.theta += other.theta
        return self
        
    def __isub__(self, other):
        self.x += -other
        return self
    
    def __sub__(self, other):
        return Pose(self.x - other.x, self.y - other.y, self.theta - other.theta)
        
    def __mul__(self, s):
        return Pose(s*self.x, s*self.y, s*self.theta)
    
    def __eq__(self, other):
        return (self.x == other.x and self.y == other.y and self.theta == other.theta)
        
        
class Robot: 
    def __init__(self, pose, distWheel, rWheel, omegaWheelMax):
        # Robot geometry
        self.L = distWheel
        self.rWheel = rWheel
        
        # Global robot pos, heading, velocities
        self.pose = pose
        self.vel = 0
        self.omega = 0
        
        # Wheel velocities
        self.omegaL = 0
        self.omegaR = 0
        
        self.velL = 0
        self.velR = 0
        
        self.omegaWheelMax = omegaWheelMax
        
    # Update robot with desired forward velocity and angular speed
    def update(self, velCmd, omegaCmd, dt):
        self.vel = velCmd
        self.omega = omegaCmd
        
        self._invKin()
        self._fwdKin()
        
        self.pose += self._dPose()*dt
        
    def _fwdKin(self):
        self.velL = self.omegaL * self.rWheel
        self.velR = self.omegaR * self.rWheel
        self.vel = 0.5*(self.velL + self.velR)
        self.omega = (self.velR - self.velL) / self.L
        
    def _invKin(self):
        self.omegaL = min(self.omegaWheelMax, (self.vel - self.L*self.omega/2)/self.rWheel)
        self.omegaL = max(self.omegaL, -self.omegaWheelMax)
        self.omegaR = min(self.omegaWheelMax, (self.vel + self.L*self.omega/2)/self.rWheel)
        self.omegaR = max(self.omegaR, -self.omegaWheelMax)
        
    def _dPose(self):
        A = np.array([[np.cos(self.pose.theta), 0],
                      [np.sin(self.pose.theta), 0],
                      [                      0, 1]])
        
        c = A @ np.array([[self.vel], [self.omega]])
        
        return Pose(*c.T.tolist()[0])    
    
    
    
    
    
        
    
    