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

# --- Sensor / pedestrian detection ---
SENSOR_POLL_INTERVAL  = 1.0    # seconds between readings
RISE_WINDOW           = 6.0    # seconds of history the rise is measured over
TEMP_RISE_DELTA       = 1.0    # min degC rise over the window (DHT11 = 1 degC steps)
HUMID_RISE_DELTA      = 5.0    # min % RH rise over the window
REQUEST_COOLDOWN      = 20.0    # seconds to ignore re-triggers after a request
SENSOR_FAULT_LIMIT    = 5      # consecutive read errors before fail-safe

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
# RISE DETECTOR
#   A pedestrian = a SHARP, SIMULTANEOUS RISE in temperature AND
#   humidity between consecutive readings, within RISE_WINDOW seconds.
#   Falling (or flat) values never trigger: someone stepping up to the
#   sensor causes a quick jump up; their leaving causes a slow drift
#   down, which we ignore.
# =====================================================

class RiseDetector:
    def __init__(self):
        self.history = []          # recent (ms, temp, humid) within the window
        self.d_temp = 0.0
        self.d_humid = 0.0

    def update(self, temp, humid, now_ms):
        """Feed a reading + its timestamp. Returns True on a sharp rise."""
        if temp is None or humid is None:
            return False

        # Keep only readings from the last RISE_WINDOW seconds
        cutoff = int(RISE_WINDOW * 1000)
        self.history = [s for s in self.history
                        if ticks_diff(now_ms, s[0]) <= cutoff]

        # Compare current reading against the OLDEST one still in the
        # window, so a rise that builds up over a few seconds is caught
        is_rise = False
        self.d_temp = self.d_humid = 0.0
        if self.history:
            _, old_temp, old_humid = self.history[0]
            self.d_temp = temp - old_temp
            self.d_humid = humid - old_humid
            if self.d_temp >= TEMP_RISE_DELTA and self.d_humid >= HUMID_RISE_DELTA:
                is_rise = True

        self.history.append((now_ms, temp, humid))
        return is_rise

# =====================================================
# STATE MACHINE
# =====================================================

# (vehicle color, pedestrian color, duration seconds, next state)
# REST has duration None: it waits for a pedestrian request instead
PHASES = {
    'VEHICLE_GREEN':     ('green',     'red',   None,                   'VEHICLE_YELLOW'),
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
        self.detector = RiseDetector()
        self.last_poll = ticks_ms()
        self.sensor_faults = 0
        self.pedestrian_request = False
        self.last_request_ms = ticks_diff(ticks_ms(), int(REQUEST_COOLDOWN * 1000) + 1)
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

    def latch_request(self):
        """Latch a pedestrian crossing request, respecting cooldown"""
        now = ticks_ms()
        if ticks_diff(now, self.last_request_ms) >= REQUEST_COOLDOWN * 1000:
            if not self.pedestrian_request:
                print("** Pedestrian crossing REQUESTED (sensor peak)")
            self.pedestrian_request = True
            self.last_request_ms = now

    def _poll_sensor(self):
        """Poll sensor and detect pedestrian rises"""
        if ticks_diff(ticks_ms(), self.last_poll) < SENSOR_POLL_INTERVAL * 1000:
            return

        self.last_poll = ticks_ms()
        temp, humid = read_sensor()

        if temp is None:
            self.sensor_faults += 1
            print("Sensor read error (%d/%d)" % (self.sensor_faults, SENSOR_FAULT_LIMIT))
            return

        # Good reading: clear fault state
        self.sensor_faults = 0

        is_rise = self.detector.update(temp, humid, self.last_poll)
        flag = "  <-- RISE (pedestrian detected)" if is_rise else ""
        print("Sensor: T=%sC RH=%s%% (dT=%+.1f dRH=%+.1f)%s" % (
            temp, humid, self.detector.d_temp, self.detector.d_humid, flag))

        if is_rise:
            self.latch_request()

    def tick(self):
        """Main update tick - call frequently"""
        self._poll_sensor()

        veh, ped, duration, nxt = PHASES[self.state]

        # VEHICLE_GREEN is a rest state: honor a request once vehicles had their minimum green
        if self.state == 'VEHICLE_GREEN':
            if self.pedestrian_request and self._elapsed() >= VEHICLE_MIN_GREEN:
                self.pedestrian_request = False
                self._enter(nxt)
            return

        # Timed phase: advance when elapsed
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
