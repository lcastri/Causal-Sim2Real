import pickle
import json
import random
import networkx as nx
import constants as constants

TASK_LIST = {tod.value: [] for tod in constants.TOD}
TOP_GOAL = ["B1", "C1"]
BOTTOM_GOAL = ["door1", "door2", "D3"]
   
if __name__ == "__main__":  
    GPATH = "/home/hrisim/ros_ws/src/HRISim/peopleflow/peopleflow_manager/res/airport/graph.pkl"
    with open(GPATH, 'rb') as f:
        G = pickle.load(f)

    random_target = 200
    whereIam = 'C1'
    for tod in constants.TOD:
        for s in range(random_target):
            if whereIam in TOP_GOAL:
                next_goal = random.choice(BOTTOM_GOAL)
            else:
                next_goal = random.choice(TOP_GOAL)
            TASK_LIST[tod.value].append(next_goal)
            whereIam = next_goal
    
    with open('/home/hrisim/ros_ws/src/HRISim/hrisim_plans/hardcoded/task_list.json', 'w') as f:
        json.dump(TASK_LIST, f)
