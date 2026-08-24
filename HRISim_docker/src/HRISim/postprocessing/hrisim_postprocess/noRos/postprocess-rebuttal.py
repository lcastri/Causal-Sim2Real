# import math
import os
import pandas as pd
# import numpy as np
# import matplotlib.pyplot as plt
# from scipy.fft import fft, fftfreq
# from scipy.signal import butter, filtfilt
# import copy
from enum import Enum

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
ID_TO_WP = {v: k for k, v in WPS.items()}  
  
def get_initrow(df):
    for r in range(len(df)):
        if (df.iloc[r]["G_X"] != -1000 and df.iloc[r]["G_Y"] != -1000 and df.iloc[r]["R_B"] != 0 and df.iloc[r].notnull().all()):
            return r
        
SF = 10 #Hz
INDIR = '/home/hrisim/ros_ws/src/HRISim/postprocessing/hrisim_postprocess/csv/'
OUTDIR = '/home/hrisim/ros_ws/src/HRISim/postprocessing/hrisim_postprocess/csv_pp-1/'
BAGNAME= ['S1', 'S2']
STEP = 1
        
for bag in BAGNAME:
    print(f"Subsampling {bag}")
    DF = pd.read_csv(os.path.join(INDIR, f"{bag}", f"{bag}.csv"))
    
    # Remove initial rows with missing or invalid data
    r = get_initrow(DF)
    DF = pd.DataFrame(DF.values[r:,:], columns=DF.columns)
    DF.reset_index(drop=True, inplace=True)
    
    # Subsample the DataFrame using the Static method
    df_sub = DF.iloc[::STEP].copy()
    df_sub.reset_index(drop=True, inplace=True)
    
    ###########################################################################
    # Postprocessing
    ###########################################################################
    df_sub['BC'] = -df_sub['R_B'].diff()    
    df_sub['BC'] = df_sub['BC'].fillna(0.0)
    
    df_sub['DIST'] = ((df_sub['R_X']-df_sub['G_X'])**2 + (df_sub['R_Y']-df_sub['G_Y'])**2)**0.5
        
    ###########################################################################
    # FILTERING STRATEGY: Remove acceleration and braking phases to focus on cruising behavior
    ###########################################################################
    # # Filter out rows where DIST <= 1.0 to avoid including data points where the robot is slowing down near the goal
    # THRESHOLD = 1.0
    # df_sub = df_sub[df_sub['DIST'] > THRESHOLD]
    # df_sub.reset_index(drop=True, inplace=True)
    ROWS_TO_SKIP_ON_START = 15  
    BRAKING_DIST_THRESHOLD = 1.0 
    
    # 1. Crea un ID univoco ogni volta che la DESTINAZIONE cambia
    # Controlla se G_X è diverso dal G_X precedente, o se G_Y è diverso.
    goal_changed = (df_sub['G_X'] != df_sub['G_X'].shift()) | (df_sub['G_Y'] != df_sub['G_Y'].shift())
    df_sub['goal_group'] = goal_changed.cumsum()
    
    # 2. Conta le righe dall'inizio di questo specifico tragitto verso il goal
    df_sub['goal_row_number'] = df_sub.groupby('goal_group').cumcount()
    
    # 3. Definisci le maschere booleane per le righe DA TENERE
    is_past_acceleration = df_sub['goal_row_number'] >= ROWS_TO_SKIP_ON_START
    is_not_braking = df_sub['DIST'] > BRAKING_DIST_THRESHOLD
    
    # 4. Applica il filtro: tiene solo la fase di "Crociere"
    df_sub = df_sub[is_past_acceleration & is_not_braking].copy()
    
    # 5. Pulizia colonne temporanee
    df_sub.drop(columns=['goal_group', 'goal_row_number'], inplace=True)
    df_sub.reset_index(drop=True, inplace=True)
    
    for wp in WP:
        WDDF = pd.DataFrame()
        WDDF['S'] = df_sub['TOD']
        WDDF['W'] = WPS[wp.value]
        WDDF['V'] = df_sub['R_V']
        WDDF['B'] = df_sub['R_B']
        WDDF['O'] = df_sub['OBS']
        WDDF['L'] = df_sub['BC']
        WDDF["D"] = df_sub[f"{wp.value}_PD"]
        
        # Save specific columns      
        general_columns_name = ['S', 'W', 'V', 'B', 'L', 'O', 'D']
    
        output_dir = os.path.join(OUTDIR, f"{bag}")
        os.makedirs(output_dir, exist_ok=True)
        WDDF[general_columns_name].to_csv(os.path.join(output_dir, f"{bag}_{wp.value}.csv"), index=False)
        print(f"Saved processed data to {output_dir}/{bag}_{wp.value}.csv")
