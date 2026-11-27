#!/usr/bin/env python3
import cv2,rospy,mujoco
from sensor_msgs.msg import Image
import numpy as np






def top_callback(msg):
    top_img = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)

    K = np.array(msg.K).reshape(3, 3)
    fx, fy = K[0,0],K[1,1]
    cx, cy = K[0,2],K[1,2]

    u = fx 


def side_callback(msg):
    side_img = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)

rospy.init_node('camera_node')
rospy.Subscriber('/mujoco_server/cameras/topdown_cam/rgb/image_raw',Image,top_callback)
rospy.Subscriber('/mujoco_server/cameras/side_cam/rgb/image_raw',Image,side_callback)
rospy.spin()