#!/usr/bin/env python3
import cv2,rospy,mujoco
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from cv_bridge import CvBridge
import numpy as np

rospy.init_node('camera_node')
bridge = CvBridge()

TABLE_X = 0.4
TABLE_Y = 0.7
TABLE_Z = 0.4375


top_camera_info = rospy.wait_for_message('/mujoco_server/cameras/topdown_cam/rgb/camera_info', CameraInfo)
t_fx = top_camera_info.K[0]
t_fy = top_camera_info.K[4]
t_cx = top_camera_info.K[2]
t_cy = top_camera_info.K[5]

side_camera_info = rospy.wait_for_message('/mujoco_server/cameras/side_cam/rgb/camera_info', CameraInfo)
s_fx = side_camera_info.K[0]
s_fy = side_camera_info.K[4]
s_cx = side_camera_info.K[2]
s_cy = side_camera_info.K[5]

top_msg, side_msg = None, None

def top_callback(msg):
    global top_msg
    top_msg = msg

def side_callback(msg):
    global side_msg
    side_msg = msg

def crop(p_w):
    m = (np.abs(p_w[:, 0] - 0.4) < 0.10) & \
        (np.abs(p_w[:, 1] - 0.7) < 0.10) & \
        (p_w[:, 2] > 0.5) & (p_w[:, 2] < 1.2)
    return p_w[m]

def load_cam_pos():
    model = mujoco.MjModel.from_xml_path('../../Bimanual_Robot_Project_MuJoCo/franka_emika_panda/scene.xml')
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    topdown_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, 'topdown_cam')
    side_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, 'side_cam')

    flip = np.diag([1, -1, -1])

    topdown_cam_pos = data.cam_xpos[topdown_id].copy()
    topdown_cam_rot = data.cam_xmat[topdown_id].copy().reshape(3, 3) @ flip

    side_cam_pos = data.cam_xpos[side_id].copy()
    side_cam_rot = data.cam_xmat[side_id].copy().reshape(3, 3) @ flip

    return topdown_cam_pos,topdown_cam_rot, side_cam_pos, side_cam_rot


def pixel_to_3d(depth,fx, fy, cx, cy):
    v, u = np.nonzero(np.isfinite(depth) & (depth > 0.05))
    z = depth[v, u]

    X_c = (u - cx) * z / fx
    Y_c = (v - cy) * z / fy
    Z_c = z

    return np.stack((X_c, Y_c, Z_c), axis=1)

def camera_to_world(p_c, cam_pos, cam_rot): 
    return p_c @ cam_rot.T + cam_pos

def get_object_pos():
    top_depth = bridge.imgmsg_to_cv2(top_msg, 'passthrough').astype(np.float32)
    side_depth = bridge.imgmsg_to_cv2(side_msg, 'passthrough').astype(np.float32)

    top_cam_pos,top_cam_rot, side_cam_pos, side_cam_rot = load_cam_pos()

    if top_msg.encoding == '16UC1':
        top_depth *= 0.001

    if side_msg.encoding == '16UC1':
        side_depth *= 0.001

    top_p_c = pixel_to_3d(top_depth, t_fx, t_fy, t_cx, t_cy)
    side_p_c = pixel_to_3d(side_depth, s_fx, s_fy, s_cx, s_cy)
    top_p_w = top_p_c @ top_cam_rot.T + top_cam_pos
    side_p_w = side_p_c @ side_cam_rot.T + side_cam_pos

    top_obj = crop(top_p_w)
    side_obj = crop(side_p_w)

    obj = np.vstack((top_obj, side_obj))


    lo = np.percentile(obj, 2, axis=0)
    hi = np.percentile(obj, 98, axis=0)

    center = (lo + hi) / 2
    x, y, z = center


    return x,y,z


rospy.Subscriber('/mujoco_server/cameras/topdown_cam/depth/image_raw', Image, top_callback)
rospy.Subscriber('/mujoco_server/cameras/side_cam/depth/image_raw', Image, side_callback)

rate = rospy.Rate(10)
while not rospy.is_shutdown():
    if top_msg is not None and side_msg is not None:
        result = get_object_pos()
        print('object pos: x=%.3f y=%.3f z=%.3f' % result)

    rate.sleep()

