import pickle
import json
import math
import os
import numpy as np
import pandas as pd
from metrics_utils import *
from tqdm import tqdm
from enum import Enum


class TOD(Enum):
    STARTING = "STARTING"
    POSTER = "S1"
    BUFFET = "S2"
    OFF = "OFF"

TODS = {t.value: i for i, t in enumerate(TOD)}

class WP(Enum):
    A1 = "A1"
    B1 = "B1"
    C1 = "C1"
    D1 = "D1"
    A_L1 = "A-L1"
    A_L2 = "A-L2"
    B_L1 = "B-L1"
    B_L2 = "B-L2"
    C_L1 = "C-L1"
    C_L2 = "C-L2"
    D_L1 = "D-L1"
    D_L2 = "D-L2"
    A2 = "A2"
    B2 = "B2"
    C2 = "C2"
    D2 = "D2"
    A3 = "A3"
    B3 = "B3"
    C3 = "C3"
    D3 = "D3"
    DOOR1 = "door1"
    DOOR2 = "door2"
    OUT1 = "out1"
    OUT2 = "out2"
    OUT3 = "out3"
    OUT4 = "out4"
    OUT5 = "out5"
    OUT6 = "out6"

WPS = {wp.value: i for i, wp in enumerate(WP)}


INDIR = '/home/hrisim/ros_ws/src/HRISim/postprocessing/hrisim_postprocess/csv/'
# BAGNAME= ['REASONING_CAUSAL_POSTER', 'REASONING_CAUSAL_BUFFET']
# BAGNAME= ['REASONING_NONCAUSAL_S1', 'REASONING_NONCAUSAL_S2', 'REASONING_CAUSAL_S1', 'REASONING_CAUSAL_S2', 'REASONING_SOCIAL_S1', 'REASONING_SOCIAL_S2']
BAGNAME= ['REASONING_SOCIAL_S1', 'REASONING_SOCIAL_S2']
SCENARIO = 'airport'
WPS_COORD = readScenario(SCENARIO)

Astar_time = 0.75
static_duration = 5
dynamic_duration = 4
ROBOT_MAX_VEL = 0.5
ROBOT_BASE_DIAMETER = 0.54
Ks = 100 / (static_duration * 3600)
Kd = (100 / (dynamic_duration * 3600) - Ks)/ROBOT_MAX_VEL
Kobs = 5

STALLED_THRESHOLD = 0.05
PROXEMIC_THRESHOLDS =  {
                        'no-interaction': (7.6, -1),
                        'public': (3.6, 7.6),
                        'social': (1.2, 3.6), 
                        'personal': (0.5, 1.2), 
                        'intimate': (0, 0.5), 
                        }

for bag in BAGNAME:
    tod = bag.split('_')[-1]
    
    with open(os.path.join(INDIR, bag, f'tasks-{tod}.json')) as pkl_file:
        TASKS = json.load(pkl_file)
    TASK_IDs = list(range(TASKS['n_tasks']))
        
    DF = pd.read_csv(os.path.join(INDIR, f"{bag}", f"{bag}.csv"))
    r = get_initrow(DF)
    DF = DF[r:]
            
    METRICS = {task_id: {} for task_id in TASK_IDs}
    for task_id in tqdm(TASK_IDs, desc=f"Extracting metrics from {bag}"):
        start_time = TASKS[str(task_id)]['start']
        end_time = TASKS[str(task_id)]['end']
            
        if end_time == 0: 
            del METRICS[task_id]
            continue
            
        # Filter the data for the task based on the start and end time
        task_df = DF[(DF['ros_time'] >= start_time) & (DF['ros_time'] <= end_time)]
            
        SUCCESS = TASKS[str(task_id)]['result']
        COMPLETION_PERCENTAGE = TASKS[str(task_id)]['completion_percentage']
        PATH_LENGTH = np.sum([
            math.sqrt(
                (WPS_COORD[TASKS[str(task_id)]['path'][wp_idx]]['x'] - WPS_COORD[TASKS[str(task_id)]['path'][wp_idx+1]]['x'])**2 + 
                (WPS_COORD[TASKS[str(task_id)]['path'][wp_idx]]['y'] - WPS_COORD[TASKS[str(task_id)]['path'][wp_idx+1]]['y'])**2
            )
            for wp_idx in range(len(TASKS[str(task_id)]['path'])-1)])
        NO_OBS_PLANNED_BATTERY_CONSUMPTION = compute_planned_battery_consumption(PATH_LENGTH, len(TASKS[str(task_id)]['path'])-1,
                                            ROBOT_MAX_VEL, Ks, Kd, Astar_time)
        OBS_PLANNED_BATTERY_CONSUMPTION = compute_planned_battery_consumption(PATH_LENGTH, len(TASKS[str(task_id)]['path'])-1,
                                                                              ROBOT_MAX_VEL, Ks*Kobs, Kd*Kobs, Astar_time)
        if SUCCESS == 1:
            TIME_TO_GOAL = TASKS[str(task_id)]['end'] - TASKS[str(task_id)]['start']
            TRAVELLED_DISTANCE = compute_travelled_distance(task_df)
            BATTERY_CONSUMPTION = compute_actual_battery_consumption(task_df)
            STALLED_TIME = compute_stalled_time(task_df, STALLED_THRESHOLD) - Astar_time*(len(TASKS[str(task_id)]['path'])-1)
            WASTED_TIME_TO_GOAL = 0
            WASTED_TRAVELLED_DISTANCE = 0
            WASTED_BATTERY_CONSUMPTION = 0
        else:
            TIME_TO_GOAL = 0
            TRAVELLED_DISTANCE = 0
            BATTERY_CONSUMPTION = 0
            STALLED_TIME = 0
            WASTED_TIME_TO_GOAL = TASKS[str(task_id)]['end'] - TASKS[str(task_id)]['start']
            WASTED_TRAVELLED_DISTANCE = compute_travelled_distance(task_df)
            WASTED_BATTERY_CONSUMPTION = compute_actual_battery_consumption(task_df)
        ROBOT_FALLS = task_df['R_HC'].sum()
        HUMAN_COLLISION = compute_human_collision(task_df, ROBOT_BASE_DIAMETER)
        SPACE_COMPLIANCE, AGENT_DISTANCES = compute_hall_count(task_df, PROXEMIC_THRESHOLDS)
        
            
        METRICS[task_id]['result'] = SUCCESS
        METRICS[task_id]['completion_percentage'] = float(COMPLETION_PERCENTAGE)
        METRICS[task_id]['travelled_distance_planned'] = float(PATH_LENGTH)
        METRICS[task_id]['travelled_distance_actual'] = float(TRAVELLED_DISTANCE)
        METRICS[task_id]['travelled_distance_wasted'] = float(WASTED_TRAVELLED_DISTANCE)
        METRICS[task_id]['battery_consumption_planned_noobs'] = float(NO_OBS_PLANNED_BATTERY_CONSUMPTION)
        METRICS[task_id]['battery_consumption_planned_obs'] = float(OBS_PLANNED_BATTERY_CONSUMPTION)
        METRICS[task_id]['battery_consumption_planned'] = (float(OBS_PLANNED_BATTERY_CONSUMPTION) + float(NO_OBS_PLANNED_BATTERY_CONSUMPTION))/2
        METRICS[task_id]['battery_consumption_actual'] = float(BATTERY_CONSUMPTION)
        METRICS[task_id]['battery_consumption_wasted'] = float(WASTED_BATTERY_CONSUMPTION)
        METRICS[task_id]['time_to_reach_goal_actual'] = float(TIME_TO_GOAL)
        METRICS[task_id]['time_to_reach_goal_wasted'] = float(WASTED_TIME_TO_GOAL)
        METRICS[task_id]['time_to_reach_goal_stalled'] = float(STALLED_TIME)
        METRICS[task_id]['robot_fallen'] = int(ROBOT_FALLS)
        METRICS[task_id]['human_collision'] = int(HUMAN_COLLISION)
        METRICS[task_id]['agent_distances'] = AGENT_DISTANCES
            

    # Add results to metrics dictionary
    tmp_tasks = list(METRICS.keys())
    METRICS['task_count'] = len(tmp_tasks)
    METRICS['overall_success'] = sum([1 if METRICS[task]['result'] == 1 else 0 for task in tmp_tasks])
    METRICS['overall_failure_people'] = sum([1 if METRICS[task]['result'] == -1 else 0 for task in tmp_tasks])
    METRICS['overall_failure_critical_battery'] = sum([1 if METRICS[task]['result'] == -2 else 0 for task in tmp_tasks])
    METRICS['overall_failure'] = METRICS['overall_failure_people'] + METRICS['overall_failure_critical_battery']
    METRICS['mean_completion_percentage'] = float(np.mean([METRICS[task]['completion_percentage'] for task in tmp_tasks]))

    METRICS['overall_travelled_distance_planned'] = float(np.sum([METRICS[task]['travelled_distance_planned'] for task in tmp_tasks]))
    METRICS['overall_travelled_distance_planned_only_success'] = float(np.sum([METRICS[task]['travelled_distance_planned'] for task in tmp_tasks if METRICS[task]['result'] == 1]))
    METRICS['overall_travelled_distance_actual'] = float(np.sum([METRICS[task]['travelled_distance_actual'] for task in tmp_tasks]))
    METRICS['overall_travelled_distance_wasted'] = float(np.sum([METRICS[task]['travelled_distance_wasted'] for task in tmp_tasks]))

    METRICS['overall_battery_consumption_planned_noobs'] = float(np.sum([METRICS[task]['battery_consumption_planned_noobs'] for task in tmp_tasks]))
    METRICS['overall_battery_consumption_planned_noobs_only_success'] = float(np.sum([METRICS[task]['battery_consumption_planned_noobs'] for task in tmp_tasks if METRICS[task]['result'] == 1]))
    METRICS['overall_battery_consumption_planned_obs'] = float(np.sum([METRICS[task]['battery_consumption_planned_obs'] for task in tmp_tasks]))
    METRICS['overall_battery_consumption_planned_obs_only_success'] = float(np.sum([METRICS[task]['battery_consumption_planned_obs'] for task in tmp_tasks if METRICS[task]['result'] == 1]))
    METRICS['overall_battery_consumption_planned'] = float(np.sum([METRICS[task]['battery_consumption_planned'] for task in tmp_tasks]))
    METRICS['overall_battery_consumption_planned_only_success'] = float(np.sum([METRICS[task]['battery_consumption_planned'] for task in tmp_tasks if METRICS[task]['result'] == 1]))
    METRICS['overall_battery_consumption_actual'] = float(np.sum([METRICS[task]['battery_consumption_actual'] for task in tmp_tasks]))
    METRICS['overall_battery_consumption_wasted'] = float(np.sum([METRICS[task]['battery_consumption_wasted'] for task in tmp_tasks]))
        
    METRICS['overall_time_to_reach_goal_stalled'] = float(np.sum([METRICS[task]['time_to_reach_goal_stalled'] for task in tmp_tasks]))
    METRICS['overall_time_to_reach_goal_actual'] = float(np.sum([METRICS[task]['time_to_reach_goal_actual'] for task in tmp_tasks]))
    METRICS['overall_time_to_reach_goal_wasted'] = float(np.sum([METRICS[task]['time_to_reach_goal_wasted'] for task in tmp_tasks]))
    METRICS['overall_task_time'] = METRICS['overall_time_to_reach_goal_stalled'] + METRICS['overall_time_to_reach_goal_actual'] + METRICS['overall_time_to_reach_goal_wasted']
        
    METRICS['overall_robot_fallen'] = sum([METRICS[task]['robot_fallen'] for task in tmp_tasks])
    METRICS['overall_human_collision'] = sum([METRICS[task]['human_collision'] for task in tmp_tasks])
    
    pkl_to_save = make_serializable(METRICS)
    with open(os.path.join(INDIR, f"{bag}", "metrics.pkl"), 'wb') as pkl_file:
        pickle.dump(pkl_to_save, pkl_file)
