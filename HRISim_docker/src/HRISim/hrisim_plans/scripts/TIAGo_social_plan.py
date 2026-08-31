#!/usr/bin/env python
import math
import os
import pickle
import sys
import copy
import json
import numpy as np
import rospy
try:
    sys.path.insert(0, os.environ["PNP_HOME"] + '/scripts')
except:
    print("Please set PNP_HOME environment variable to PetriNetPlans folder.")
    sys.exit(1)

import pnp_cmd_ros
from pnp_cmd_ros import *
from robot_msgs.msg import BatteryStatus
from std_msgs.msg import String, Int32
from move_base_msgs.msg import MoveBaseAction
import actionlib
import hrisim_util.ros_utils as ros_utils
import hrisim_util.constants as constants
import networkx as nx
from peopleflow_msgs.msg import Time as pT
from robot_srvs.srv import NewTask, FinishTask, SetBattery, VisualisePath
import functools
from std_srvs.srv import Empty
import argparse
import heapq
from gazebo_msgs.srv import SetModelState
from gazebo_msgs.msg import ModelState
from geometry_msgs.msg import PoseWithCovarianceStamped, PoseStamped
from nav_msgs.msg import Odometry
from nav_msgs.srv import GetPlan
import time

BATTERY_CRITICAL_LEVEL = 20

def extract_waypoints_from_plan(ros_plan, graph):
    """
    Traduce il path continuo (generato dal global planner di ROS) 
    nella sequenza di nodi (waypoint) del grafo più vicini alla traiettoria.
    """
    pos = nx.get_node_attributes(graph, 'pos')
    queue_waypoints = []
    
    for pose_stamped in ros_plan.plan.poses:
        rx = pose_stamped.pose.position.x
        ry = pose_stamped.pose.position.y
        
        # Trova il nodo del grafo più vicino alla coordinata del plan
        closest_node = None
        min_dist = float('inf')
        for node, (nx_x, nx_y) in pos.items():
            dist = math.hypot(rx - nx_x, ry - nx_y)
            if dist < min_dist:
                min_dist = dist
                closest_node = node
                
        # Aggiungi alla coda solo se è diverso dall'ultimo nodo inserito
        if closest_node is not None:
            if not queue_waypoints or queue_waypoints[-1] != closest_node:
                queue_waypoints.append(closest_node)
                
    return queue_waypoints

def send_goal(p, next_dest, nextnext_dest=None, time_threshold=-1, first=False):
    pos = nx.get_node_attributes(G, 'pos')
    x, y = pos[next_dest]
    if nextnext_dest is not None:
        x2, y2 = pos[nextnext_dest]
        angle = math.atan2(y2-y, x2-x)
        inputs = [x, y, angle, time_threshold, 1 if not first and not rospy.get_param('/hrisim/robot_obs', False) else 0, P_OBS]
    else:
        inputs = [x, y, 0, time_threshold, 0, P_OBS]
    p.exec_action('gotoobs', "_".join([str(_input) for _input in inputs]))

def get_next_goal():
    global TASK_LIST

    if not rospy.get_param('/robot_battery/is_charging') and not rospy.get_param('/hrisim/robot_busy'):
        tod = rospy.get_param('/peopleflow/timeday')                                   
        if len(TASK_LIST[tod]) > 0:
            return TASK_LIST[tod][0], True
        else:
            rospy.logwarn("No tasks left, shutting down the planning.")
            return None, False

def set_battery(b):
    try:
        response = set_battery_level(b)
        if response.success:
            rospy.loginfo("Battery successfully set to 100%.")
        else:
            rospy.logwarn("Failed to set battery level.")
    except rospy.ServiceException as e:
        rospy.logerr(f"Service call to set_battery_level failed: {e}")
        
def set_robot_pos(dest):
    global ROBOT_CLOSEST_WP
    rospy.wait_for_service('/gazebo/set_model_state')
    try:
        pos = nx.get_node_attributes(G, 'pos')
        x, y = pos[dest]
        yaw = 0
        
        set_model_state = rospy.ServiceProxy('/gazebo/set_model_state', SetModelState)
        state_msg = ModelState()
        state_msg.model_name = 'tiago'

        state_msg.pose.position.x = float(x)
        state_msg.pose.position.y = float(y)
        state_msg.pose.position.z = 0
        state_msg.pose.orientation.z = math.sin(float(yaw)/2)
        state_msg.pose.orientation.w = math.cos(float(yaw)/2)
        state_msg.reference_frame = 'world'
        set_model_state(state_msg)

        pose_msg = PoseWithCovarianceStamped()
        pose_msg.header.stamp = rospy.Time.now()
        pose_msg.header.frame_id = 'world'
        pose_msg.pose.pose = state_msg.pose

        pose_msg.pose.covariance[0] = 0.25 
        pose_msg.pose.covariance[7] = 0.25 
        pose_msg.pose.covariance[35] = 0.0685

        initial_pose_pub.publish(pose_msg)
        ROBOT_CLOSEST_WP = dest
        rospy.sleep(2)
        rospy.logwarn(f"Robot position and orientation set: {dest}!")

    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s" % e)   
        
def Plan(p):
    while not ros_utils.wait_for_param("/pnp_ros/ready"):
        rospy.sleep(0.1)
        
    global NEXT_GOAL, QUEUE, GO_TO_CHARGER, G, TASK_LIST, set_battery_level, dynobs_remove_service, dynobs_timer_service
    ros_utils.wait_for_service('/hrisim/new_task')
    ros_utils.wait_for_service('/hrisim/finish_task')
    ros_utils.wait_for_service('/graph/path/show')
    ros_utils.wait_for_service('/hrisim/obstacles/remove')
    ros_utils.wait_for_service('/hrisim/obstacles/timer/off')
    ros_utils.wait_for_service('/hrisim/shutdown')
    ros_utils.wait_for_service('/hrisim/set_battery_level')
    ros_utils.wait_for_param("/peopleflow/timeday")

    new_task_service = rospy.ServiceProxy('/hrisim/new_task', NewTask)
    finish_task_service = rospy.ServiceProxy('/hrisim/finish_task', FinishTask)
    graph_path_show = rospy.ServiceProxy('/graph/path/show', VisualisePath)
    dynobs_remove_service = rospy.ServiceProxy('/hrisim/obstacles/remove', Empty)
    dynobs_timer_service = rospy.ServiceProxy('/hrisim/obstacles/timer/off', Empty) 
    shutdown_service = rospy.ServiceProxy('/hrisim/shutdown', Empty)
    set_battery_level = rospy.ServiceProxy('/hrisim/set_battery_level', SetBattery)
       
    rospy.logwarn("Waiting PeopleFlow timeday to be ready...")
    while rospy.get_param('/peopleflow/timeday') != INIT_TIME: rospy.sleep(0.1)
        
    set_battery(INIT_BATTERY)
    rospy.set_param('/hrisim/tasks/total', len(TASK_LIST[rospy.get_param('/peopleflow/timeday')]))
    rospy.set_param('/hrisim/robot_busy', False)
    PLAN_ON = True
    TASK_ON = False
    GO_TO_CHARGER = False
    
    rospy.logwarn("Ready for the plan!")
    while PLAN_ON:               
        if GO_TO_CHARGER:
            if TASK_ON:
                rospy.logerr(f"Task {task_id} fail for critical battery")
                finish_task_service(task_id, constants.TaskResult.CRITICAL_BATTERY.value, 1-(len(QUEUE)+1)/ORIG_QUEUE_LEN)
                TASK_ON = False
                rospy.logwarn("Cancelling all goals..")
                client = actionlib.SimpleActionClient('/move_base', MoveBaseAction)
                client.wait_for_server()
                client.cancel_all_goals()
                p.action_cmd('goto', "", 'interrupt')
                while rospy.get_param('/hrisim/robot_busy'): rospy.sleep(0.1)
        
                set_robot_pos(NEXT_GOAL)
                QUEUE = []
            rospy.set_param('/robot_battery/is_charging', True)
            set_battery(100)
            GO_TO_CHARGER = False
            
        elif not rospy.get_param('/robot_battery/is_charging') and not GO_TO_CHARGER and len(QUEUE) == 0:
            NEXT_GOAL, PLAN_ON = get_next_goal()
            if NEXT_GOAL is None: continue
            if isinstance(NEXT_GOAL, constants.WP): NEXT_GOAL = NEXT_GOAL.value
            rospy.logerr(f"New goal defined: {NEXT_GOAL}")
            
            # Attesa del servizio make_plan per usare il path sociale reale del robot
            rospy.wait_for_service('/move_base/make_plan')
            make_plan_service = rospy.ServiceProxy('/move_base/make_plan', GetPlan)

            try:
                start_time = time.perf_counter()
                
                # Estrai coordinate dal grafo
                pos = nx.get_node_attributes(G, 'pos')
                
                start_pose = PoseStamped()
                start_pose.header.frame_id = 'map'
                start_pose.pose.position.x = float(pos[ROBOT_CLOSEST_WP][0])
                start_pose.pose.position.y = float(pos[ROBOT_CLOSEST_WP][1])
                start_pose.pose.orientation.w = 1.0
                
                goal_pose = PoseStamped()
                goal_pose.header.frame_id = 'map'
                goal_pose.pose.position.x = float(pos[NEXT_GOAL][0])
                goal_pose.pose.position.y = float(pos[NEXT_GOAL][1])
                goal_pose.pose.orientation.w = 1.0
                
                # Chiama ROS per calcolare il piano globale
                tolerance = 0.5 
                ros_plan = make_plan_service(start_pose, goal_pose, tolerance)
                
                if not ros_plan.plan.poses:
                    raise ValueError("No valid path found by move_base make_plan!")
                
                # Mappa le coordinate del path continuo sui nodi discreti del grafo
                QUEUE = extract_waypoints_from_plan(ros_plan, G)
                
                ORIG_QUEUE_LEN = len(QUEUE)
                end_time = time.perf_counter()
                planning_time = end_time - start_time
                evaluations = 0 # Valore fittizio, A* non è più in uso
                
            except Exception as e:
                rospy.logerr(f"Planning failed: {e}")
                # Fallback in caso non riesca a trovare un piano
                continue
            
            graph_path_show(','.join(QUEUE))
            TASK_LIST[rospy.get_param('/peopleflow/timeday')].pop(0)
            task_id = new_task_service(NEXT_GOAL, QUEUE, 0, 0, planning_time, evaluations).task_id
            TASK_ON = True
            firstgoal = QUEUE[0]
        
        # Qui il goal viene prelevato dalla coda
        if not rospy.get_param('/hrisim/robot_busy') and len(QUEUE) > 0:
            next_sub_goal = QUEUE.pop(0)
            rospy.logwarn(f"Planning next goal: {next_sub_goal}")
            nextnext_sub_goal = QUEUE[0] if len(QUEUE) > 0 else None
            if nextnext_sub_goal is None:
                tod = rospy.get_param('/peopleflow/timeday')                                   
                nextnext_sub_goal = TASK_LIST[tod][0] if len(TASK_LIST[tod]) > 0 else None
            
            send_goal(p, next_sub_goal, nextnext_sub_goal, TIME_THRESHOLD, next_sub_goal == firstgoal)
            GOAL_STATUS = rospy.get_param('/hrisim/goal_status')
            if GOAL_STATUS == -1:
                rospy.logerr("Goal failed!")
                finish_task_service(task_id, constants.TaskResult.FAILURE.value, 1-(len(QUEUE)+1)/ORIG_QUEUE_LEN)
                TASK_ON = False
                set_robot_pos(NEXT_GOAL)
                QUEUE = []
                continue
            rospy.set_param('/hrisim/goal_status', 0)
            
            if len(QUEUE) == 0: 
                finish_task_service(task_id, constants.TaskResult.SUCCESS.value, 1.0)
                TASK_ON = False
                
    shutdown_service()
        
                                   
def cb_battery(msg):
    global BATTERY_LEVEL, GO_TO_CHARGER
    BATTERY_LEVEL = float(msg.level.data)
    if not GO_TO_CHARGER and not rospy.get_param('/robot_battery/is_charging') and BATTERY_LEVEL <= 20:        
        GO_TO_CHARGER = True
        
    elif BATTERY_LEVEL == 100 and rospy.get_param('/robot_battery/is_charging'):
        rospy.set_param('/robot_battery/is_charging', False)
        rospy.logwarn("Battery is already full, not planning any tasks.")
        
    
def cb_robot_closest_wp(wp: String):
    global ROBOT_CLOSEST_WP, task_pub
    ROBOT_CLOSEST_WP = wp.data
    
    
def cb_odom(odom: Odometry):
    v = abs(odom.twist.twist.linear.x)
    if (rospy.get_param('/hrisim/robot_obs', False) and v >= 0.5):
        dynobs_remove_service()
        rospy.set_param('/hrisim/robot_obs', False)
        dynobs_timer_service()
    
    
if __name__ == "__main__":  
    BATTERY_LEVEL = None
    ROBOT_CLOSEST_WP = None
    NEXT_GOAL = None
    GO_TO_CHARGER = False
    QUEUE = []
    rospy.set_param('/hrisim/robot_obs', False)

    global TASK_LIST

    p = PNPCmd()
        
    TLISTPATH = '/home/hrisim/ros_ws/src/HRISim/hrisim_plans/hardcoded/task_list.json'
    with open(TLISTPATH, 'r') as f:
        TASK_LIST = json.load(f)
    
    g_path = ros_utils.wait_for_param("/peopleflow_pedsim_bridge/g_path")
    with open(g_path, 'rb') as f:
        G = pickle.load(f)
    ros_utils.load_graph_to_rosparam(G, "/peopleflow/G")
    rospy.Subscriber("/hrisim/robot_battery", BatteryStatus, cb_battery)
    rospy.Subscriber("/hrisim/robot_closest_wp", String, cb_robot_closest_wp)
    rospy.Subscriber("/mobile_base_controller/odom", Odometry, cb_odom)
    initial_pose_pub = rospy.Publisher("/initialpose", PoseWithCovarianceStamped, queue_size=10)

    TIME_THRESHOLD = ros_utils.wait_for_param("/hrisim/abort_time_threshold")

    parser = argparse.ArgumentParser(description='Initialize robot parameters.')
    parser.add_argument('--init_time', type=str, required=True, help='Initial time to start the plan.')
    parser.add_argument('--init_battery', type=float, required=True, help='Initial battery level.')
    parser.add_argument('--p_obs', type=float, required=True, help='Probability of obstacles.')

    args = parser.parse_args()
    INIT_TIME = args.init_time
    INIT_BATTERY = args.init_battery
    P_OBS = args.p_obs
 
    p.begin()

    Plan(p)

    p.end()