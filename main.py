"""
Ampelsteuerung - Traffic Light Control System
Main application with all pins and components defined
"""
import machine
import dht
from time import sleep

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
    pedestrian_red.off()
    pedestrian_yellow.off()
    pedestrian_green.off()

    if color == 'red':
        pedestrian_red.on()
    elif color == 'yellow':
        pedestrian_yellow.on()
    elif color == 'green':
        pedestrian_green.on()

def set_vehicle_light(color):
    """Set vehicle light: 'red', 'yellow', 'green', or 'off'"""
    vehicle_red.off()
    vehicle_yellow.off()
    vehicle_green.off()

    if color == 'red':
        vehicle_red.on()
    elif color == 'yellow':
        vehicle_yellow.on()
    elif color == 'green':
        vehicle_green.on()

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
# MAIN LOOP (placeholder)
# =====================================================

if __name__ == '__main__':
    print("\nStarting main loop...")

    try:
        while True:
            # Test: cycle through lights
            print("\nPedestrian: Red")
            set_pedestrian_light('red')
            set_vehicle_light('red')
            sleep(2)

            print("Pedestrian: Green")
            set_pedestrian_light('green')
            set_vehicle_light('red')
            sleep(2)

            print("Vehicle: Green")
            set_pedestrian_light('red')
            set_vehicle_light('green')
            sleep(2)

            # Read sensor
            temp, humid = read_sensor()
            if temp is not None:
                print(f"Sensor: Temp={temp}C, Humidity={humid}%")

    except KeyboardInterrupt:
        print("\nStopping...")
        turn_off_all_lights()
        sensor_power.off()
        status_led.off()
