import os
import pandas as pd
import numpy as np
import xml.etree.ElementTree as ET

def calculate_distances(filepath, waypoint_xml_string, planned_path_nodes):
    """
    Calculates the actual traveled distance and the planned distance 
    based on the provided XML waypoints, CSV path data, and a list of planned nodes.
    """
    # 1. Parse the XML waypoint data
    root = ET.fromstring(waypoint_xml_string)
    waypoints = {}
    for child in root:
        waypoints[child.attrib['id']] = (float(child.attrib['x']), float(child.attrib['y']))

    # 2. Load the CSV path dataset
    # (If the file doesn't exist, this will raise a FileNotFoundError)
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        print(f"Error: File {filepath} not found.")
        return 0.0, 0.0
    
    # 3. Calculate actual traveled distance
    df['dx'] = df['x'].diff()
    df['dy'] = df['y'].diff()
    df['step_distance'] = np.sqrt(df['dx']**2 + df['dy']**2)
    actual_distance = df['step_distance'].sum()
    
    # 4. Calculate planned travel distance based on the PLANNED_PATHS list
    planned_distance = 0
    for i in range(len(planned_path_nodes) - 1):
        start_wp = planned_path_nodes[i]
        end_wp = planned_path_nodes[i+1]
        
        # Check if both waypoints exist in the XML definitions
        if start_wp in waypoints and end_wp in waypoints:
            x1, y1 = waypoints[start_wp]
            x2, y2 = waypoints[end_wp]
            dist = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            planned_distance += dist
        else:
            missing = start_wp if start_wp not in waypoints else end_wp
            print(f"  Note: Could not calculate planned distance for segment '{start_wp}->{end_wp}'. Missing waypoint: '{missing}'")

    return actual_distance, planned_distance

if __name__ == "__main__":
    # Wrap the provided waypoints in a root tag for easy XML parsing
    waypoint_data = """
    <waypoints>
        <waypoint id="inb3235"  x="-4.84"  y="-0.44"   r="0.5"/>
        <waypoint id="inb3241"  x="21.53"  y="2.91"    r="0.5"/>
        <waypoint id="poster1"  x="19.38"  y="2.53"    r="0.25"/>
        <waypoint id="poster2"  x="16.73"  y="2.17"    r="0.25"/>
        <waypoint id="poster3"  x="14.31"  y="1.84"    r="0.25"/>
        <waypoint id="poster4"  x="11.81"  y="1.51"    r="0.25"/>
        <waypoint id="poster5"  x="6.10"   y="0.74"    r="0.25"/>
        <waypoint id="inb3238"  x="4.37"   y="0.41"    r="0.5"/>
        <waypoint id="inb3237"  x="-2.27"  y="-0.33"   r="0.5"/>
        <waypoint id="L"        x="34.23"  y="6.2"     r="0.85"/>
        <waypoint id="toilet"   x="33.53"  y="9.06"    r="0.5"/>
        <waypoint id="A"        x="-10.5"  y="-0.776"  r="0.25"/>
        <waypoint id="B"        x="-10.2"  y="-8.17"   r="0.25"/>
        <waypoint id="AB"       x="-10.2"  y="-5.16"   r="0.25"/>
        <waypoint id="C"        x="10.5"   y="-6"      r="0.25"/>
        <waypoint id="BC"       x="-0.752" y="-7.41"   r="0.25"/>
        <waypoint id="D"        x="20.9"   y="-4.88"   r="0.25"/>
        <waypoint id="E"        x="26.8"   y="-3.96"   r="0.25"/>
        <waypoint id="F"        x="31.84"  y="-3.24"   r="0.25"/>
        <waypoint id="G"        x="31.55"  y="-1.18"   r="0.25"/>
        <waypoint id="H"        x="37.75"  y="-2.06"   r="0.25"/>
        <waypoint id="I"        x="36.16"  y="4.33"    r="0.25"/>
        <waypoint id="M"        x="27.68"  y="4.94"    r="0.5"/>
        <waypoint id="LM"       x="30.62"  y="5.54"    r="0.25"/>
        <waypoint id="N"        x="25.55"  y="3.82"    r="0.65"/>
        <waypoint id="O"        x="26.5"   y="-0.75"   r="0.25"/>
        <waypoint id="R"        x="9.7"    y="0.234"   r="0.25"/>
        <waypoint id="CR"       x="10.1"   y="-3.12"   r="0.25"/>
        <waypoint id="S"        x="9.55"   y="1.17"    r="0.25"/>
    </waypoints>
    """
    
    PATH = '/home/hrisim/ros_ws/src/HRISim/postprocessing/hrisim_postprocess/noRos'
    CSVs = [
        'tiago_path-buffet-baseline.csv', 
        'tiago_path-poster-baseline.csv', 
        'tiago_path-buffet-causal.csv', 
        'tiago_path-poster-causal.csv'
    ]
    
    PLANNED_PATHS = [
        ['inb3241', 'N', 'O', 'E', 'F', 'G'], 
        ['N', 'inb3241', 'poster1', 'poster2', 'poster3', 'poster4', 'S', 'poster5', 'inb3238'],
        ['inb3241', 'N', 'M', 'LM', 'L', 'I', 'H', 'F', 'G'], 
        ['N', 'O', 'E', 'D', 'C', 'CR', 'R', 'S', 'poster5', 'inb3238']
    ]
    
    print("-" * 50)
    # zip pairs each CSV with its corresponding planned path list
    for csv_file, planned_path in zip(CSVs, PLANNED_PATHS):
        file_name = os.path.join(PATH, csv_file)
        actual, planned = calculate_distances(file_name, waypoint_data, planned_path)
        
        # Only print the final output if calculations were successful (actual distance > 0)
        if actual > 0 or planned > 0:
            print(f"\n{csv_file}:")
            print(f"The robot traveled a total actual distance of: {actual:.2f} meters.")
            print(f"Against a total planned distance of: {planned:.2f} meters.")
            print("-" * 50)