"""Swap SimulatedController for an ESP32/MQTT class with the same set_level/state."""
STATES={"GREEN":("NORMAL – DRIVE SAFELY","OFF"),
        "YELLOW":("CAUTION – PEDESTRIAN NEAR ROAD","CAUTION ALERT"),
        "ORANGE":("DANGER AHEAD – SLOW DOWN","STANDBY"),
        "RED":("HIGH RISK – SLOW DOWN","HIGH-RISK ALARM")}
class SimulatedController:
    def __init__(s): s.set_level("GREEN")
    def set_level(s,level,alarm_id=0):
        msg,buz=STATES[level]; s.state={"level":level,"led":msg,"buzzer":buz,"alarm_id":alarm_id,"simulated":True}
