from enum import Enum


class TOD(Enum):
    STARTING = "starting"
    MORNING = "morning"
    LUNCH = "lunch"
    AFTERNOON = "afternoon"
    QUITTING = "quitting"
    OFF = "off"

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
   
  
class NODES(Enum):
  TOD = 0
  R_V = 1
  R_B = 2
  # NP = 3
  PD = 3
  BAC = 4
  WP = 5
  
class TaskResult(Enum):
    SUCCESS = 1
    FAILURE = -1
    WIP = 0

class Task(Enum):
    DELIVERY = "delivery"
    INVENTORY = "inventory"
    CLEANING = "cleaning"
    CHARGING = "charging"
    
    
TASKS = {
    Task.DELIVERY.value: 0,
    Task.INVENTORY.value: 1,
    Task.CLEANING.value: 2,
    Task.CHARGING.value: 3
}

TODS = {
    TOD.STARTING.value: 0,
    TOD.MORNING.value: 1,
    TOD.LUNCH.value: 2,
    TOD.AFTERNOON.value: 3,
    TOD.QUITTING.value: 4,
    TOD.OFF.value: 5
}

WPS = {
    WP.PARKING.value: 0,
    WP.DOOR_ENTRANCE.value: 1,
    WP.DOOR_ENTRANCE_CANTEEN.value: 2,
    WP.CORRIDOR_ENTRANCE.value: 3,
    WP.DOOR_CORRIDOR1.value: 4,
    WP.DOOR_CORRIDOR2.value: 5,
    WP.DOOR_CORRIDOR3.value: 6,
    WP.SHELF12.value: 7,
    WP.SHELF23.value: 8,
    WP.SHELF34.value: 9,
    WP.SHELF45.value: 10,
    WP.SHELF56.value: 11,
    WP.DOOR_OFFICE1.value: 12,
    WP.DOOR_OFFICE2.value: 13,
    WP.DOOR_TOILET1.value: 14,
    WP.DOOR_TOILET2.value: 15,
    WP.DELIVERY_POINT.value: 16,
    WP.CORRIDOR0.value: 17,
    WP.CORRIDOR1.value: 18,
    WP.CORRIDOR2.value: 19,
    WP.CORRIDOR3.value: 20,
    WP.CORRIDOR4.value: 21,
    WP.CORRIDOR5.value: 22,
    WP.ENTRANCE.value: 23,
    WP.OFFICE1.value: 24,
    WP.OFFICE2.value: 25,
    WP.TOILET1.value: 26,
    WP.TOILET2.value: 27,
    WP.TABLE2.value: 28,
    WP.TABLE3.value: 29,
    WP.TABLE4.value: 30,
    WP.TABLE5.value: 31,
    WP.TABLE6.value: 32,
    WP.CORR_CANTEEN_1.value: 33,
    WP.CORR_CANTEEN_2.value: 34,
    WP.CORR_CANTEEN_3.value: 35,
    WP.CORR_CANTEEN_4.value: 36,
    WP.CORR_CANTEEN_5.value: 37,
    WP.CORR_CANTEEN_6.value: 38,
    WP.KITCHEN_1.value: 39,
    WP.KITCHEN_2.value: 40,
    WP.KITCHEN_3.value: 41,
    WP.CORRIDOR_CANTEEN.value: 42,
    WP.SHELF1.value: 43,
    WP.SHELF2.value: 44,
    WP.SHELF3.value: 45,
    WP.SHELF4.value: 46,
    WP.SHELF5.value: 47,
    WP.SHELF6.value: 48,
    WP.CHARGING_STATION.value: 49,
}