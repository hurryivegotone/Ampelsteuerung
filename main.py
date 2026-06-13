"""
Ampelsteuerung - Traffic Light Control System
Main application with all pins and components defined
"""
import machine
import dht
from time import sleep, ticks_ms, ticks_diff

# =====================================================
# CONFIG  --  tweak these for tuning
# =====================================================

# --- Timings (seconds) ---
PED_GREEN_TIME        = 8.0    # how long pedestrians get to cross
VEHICLE_MIN_GREEN     = 10.0   # min vehicle green before honoring a request
VEHICLE_YELLOW_TIME   = 3.0    # amber before vehicles stop (grün -> gelb -> rot)
VEHICLE_REDYELLOW_TIME = 2.0   # red+yellow before green (StVO: rot -> rot+gelb -> grün)
ALL_RED_PED_TO_VEH    = 6.0    # intergreen: pedestrian to vehicle handover (longer, pedestrians clear slower)
ALL_RED_VEH_TO_PED    = 3.0    # intergreen: vehicle to pedestrian handover (shorter, vehicles clear faster)

# --- Sensor polling ---
SENSOR_POLL_INTERVAL  = 1.0    # seconds between readings

# --- Behaviour ---
HEARTBEAT_HZ          = 1.0    # status LED heartbeat rate

# =====================================================
# PIN DEFINITIONS
# =====================================================

# Pedestrian Light (Fussgänger)
pedestrian_red = machine.Pin(6, machine.Pin.OUT)
pedestrian_yellow = machine.Pin(7, machine.Pin.OUT)
pedestrian_green = machine.Pin(8, machine.Pin.OUT)

# Vehicle Light (Autos)
vehicle_red = machine.Pin(18, machine.Pin.OUT)
vehicle_yellow = machine.Pin(19, machine.Pin.OUT)
vehicle_green = machine.Pin(20, machine.Pin.OUT)

# Sensor (DHT11 on GP1, powered by GP0)
sensor_power = machine.Pin(0, machine.Pin.OUT)
sensor_data = dht.DHT11(machine.Pin(1))

# Status LED
status_led = machine.Pin("LED", machine.Pin.OUT)

# =====================================================
# INITIALIZATION
# =====================================================

# Turn all lights off
pedestrian_red.off()
pedestrian_yellow.off()
pedestrian_green.off()
vehicle_red.off()
vehicle_yellow.off()
vehicle_green.off()

# Power on sensor
sensor_power.on()

print("=" * 60)
print("AMPELSTEUERUNG - Traffic Light Control System")
print("=" * 60)
print("\nPins configured:")
print("  Pedestrian: Red=GPIO6, Yellow=GPIO7, Green=GPIO8")
print("  Vehicle:    Red=GPIO18, Yellow=GPIO19, Green=GPIO20")
print("  Sensor:     Power=GPIO0, Data=GPIO1 (DHT11)")
print("\nSystem ready")
print("=" * 60)

# =====================================================
# HELPER FUNCTIONS
# =====================================================

def turn_off_all_lights():
    """Turn off all traffic lights"""
    pedestrian_red.off()
    pedestrian_yellow.off()
    pedestrian_green.off()
    vehicle_red.off()
    vehicle_yellow.off()
    vehicle_green.off()

def set_pedestrian_light(color):
    """Set pedestrian light: 'red', 'yellow', 'green', or 'off'"""
    pedestrian_red.value(color == 'red')
    pedestrian_yellow.value(color == 'yellow')
    pedestrian_green.value(color == 'green')

def set_vehicle_light(color):
    """Set vehicle light: 'red', 'yellow', 'green', 'redyellow', or 'off'"""
    vehicle_red.value(color in ('red', 'redyellow'))
    vehicle_yellow.value(color in ('yellow', 'redyellow'))
    vehicle_green.value(color == 'green')

def read_sensor():
    """Read temperature and humidity from sensor"""
    try:
        sensor_data.measure()
        temp = sensor_data.temperature()
        humid = sensor_data.humidity()
        return temp, humid
    except:
        return None, None

def blink_status(times=1):
    """Blink status LED"""
    for _ in range(times):
        status_led.on()
        sleep(0.1)
        status_led.off()
        sleep(0.1)

# =====================================================
# STATE MACHINE
# =====================================================

# (vehicle color, pedestrian color, duration seconds, next state)
PHASES = {
    'VEHICLE_GREEN':     ('green',     'red',   VEHICLE_MIN_GREEN,     'VEHICLE_YELLOW'),
    'VEHICLE_YELLOW':    ('yellow',    'red',   VEHICLE_YELLOW_TIME,   'ALL_RED_VEH_TO_PED'),
    'ALL_RED_VEH_TO_PED': ('red',      'red',   ALL_RED_VEH_TO_PED,    'PEDESTRIAN_GREEN'),
    'PEDESTRIAN_GREEN':  ('red',       'green', PED_GREEN_TIME,        'ALL_RED_PED_TO_VEH'),
    'ALL_RED_PED_TO_VEH': ('red',      'red',   ALL_RED_PED_TO_VEH,    'VEHICLE_REDYELLOW'),
    'VEHICLE_REDYELLOW': ('redyellow', 'red',   VEHICLE_REDYELLOW_TIME, 'VEHICLE_GREEN'),
}

class TrafficController:
    def __init__(self):
        self.state = None
        self.state_since = ticks_ms()
        self._enter('VEHICLE_GREEN')

    def _elapsed(self):
        """Time elapsed in current state (seconds)"""
        return ticks_diff(ticks_ms(), self.state_since) / 1000.0

    def _enter(self, state):
        """Enter a new state and apply its light settings"""
        self.state = state
        self.state_since = ticks_ms()
        veh, ped, duration, _ = PHASES[state]
        set_vehicle_light(veh)
        set_pedestrian_light(ped)
        print("-> %-20s veh=%-9s ped=%s (%.1fs)" % (state, veh, ped, duration if duration else 0))

    def tick(self):
        """Main update tick - call frequently"""
        veh, ped, duration, nxt = PHASES[self.state]

        # Advance to next state when duration elapsed
        if duration is not None and self._elapsed() >= duration:
            self._enter(nxt)

# =====================================================
# MAIN LOOP
# =====================================================

if __name__ == '__main__':
    print("=" * 60)
    print("AMPELSTEUERUNG - Traffic Light Controller")
    print("=" * 60)
    print(f"Vehicle green time   : {VEHICLE_MIN_GREEN}s")
    print(f"Pedestrian green time: {PED_GREEN_TIME}s")
    print("=" * 60)

    controller = TrafficController()

    try:
        while True:
            controller.tick()
            sleep(0.02)  # ~50 Hz tick rate

    except KeyboardInterrupt:
        print("\nStopping...")
        turn_off_all_lights()
        sensor_power.off()
        status_led.off()
