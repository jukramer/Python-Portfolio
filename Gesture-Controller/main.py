from robot import *

if __name__ == '__main__':
    p = Pose(0, 0, 0)
    rob = Robot(p, 0.2, 0.05, np.inf)
    rob.update(100, 0, 0.01)
    print(rob.pose.x, rob.pose.y, rob.pose.theta)