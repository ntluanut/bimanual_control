#!/usr/bin/env python3
import cv2,rospy,mujoco
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from cv_bridge import CvBridge
import numpy as np

TABLE_X = 0.4
TABLE_Y = 0.7
TABLE_Z = 0.4375


camera_info = rospy.wait_for_message('/mujoco_server/cameras/topdown_cam/rgb/camera_info', CameraInfo)
fx = camera_info.K[0]
fy = camera_info.K[4]
cx = camera_info.K[2]
cy = camera_info.K[5]

def load_cam_pos():
    model = mujoco.MjModel.from_xml_path('bimanual_ws/src/Bimanual_Robot_Project_MuJoCo/franka_emika_panda/scene.xml')
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    topdown_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, 'topdown_cam')
    cam_pos = data.cam_xpos[topdown_id].copy()
    return cam_pos


def pixel_to_3d(msg):
    depth = bridge.imgmsg_to_cv2(msg, 'passthrough')
    H, W = depth.shape
    v, u = np.nonzero(depth > 0.05)
    z = depth[v, u]

    X_c = (u - cx) * z / fx
    Y_c = (v - cy) * z / fy
    Z_c = z

    return np.vstack((X_c, Y_c, Z_c), axis=1)

def depth_cb(msg):
    depth = bridge.imgmsg_to_cv2(msg, 'passthrough').astype(np.float32)
    if msg.encoding == '16UC1':
        depth *= 0.001
    p_c = pixel_to_3d(depth, fx, fy, cx, cy)


rospy.init_node('camera_node')
rospy.Subscriber('/mujoco_server/cameras/topdown_cam/depth/image_raw',Image,top_callback)
rospy.Subscriber('/mujoco_server/cameras/side_cam/depth/image_raw',Image,side_callback)
rospy.Subscriber('/mujoco_server/cameras/topdown_cam/rgb/camera_info', CameraInfo, camera_info_cb)
rospy.Subscriber('/mujoco_server/cameras/side_cam/rgb/camera_info', CameraInfo, camera_info_cb)
rospy.spin()