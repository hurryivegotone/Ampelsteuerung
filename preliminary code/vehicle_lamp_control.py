"""
Traffic Light Control (Ampel 1 - Cars)
Control RGB lamp (Red, Yellow, Green) from Mac through serial console
GPIO 6: Red
GPIO 7: Yellow
GPIO 8: Green
"""
import machine

# Traffic light pins
red = machine.Pin(18, machine.Pin.OUT)
yellow = machine.Pin(19, machine.Pin.OUT)
green = machine.Pin(20, machine.Pin.OUT)

# Status LED
led = machine.Pin("LED", machine.Pin.OUT)

# Turn all off initially
red.off()
yellow.off()
green.off()
led.off()

print("=" * 50)
print("Traffic Light Control (Ampel 1 - Cars)")
print("Pins: Red=6, Yellow=7, Green=8")
print()
print("Commands:")
print("  red on/off       - Control red light")
print("  yellow on/off    - Control yellow light")
print("  green on/off     - Control green light")
print("  status           - Show all colors status")
print("  all off          - Turn all lights off")
print("=" * 50)

def show_status():
    r = "ON" if red.value() == 1 else "OFF"
    y = "ON" if yellow.value() == 1 else "OFF"
    g = "ON" if green.value() == 1 else "OFF"
    print(f"Red: {r}  |  Yellow: {y}  |  Green: {g}")

show_status()

while True:
    try:
        command = input("\nCommand: ").strip().lower()

        if command == "red on":
            red.on()
            led.on()
            print("Red ON")
            show_status()

        elif command == "red off":
            red.off()
            print("Red OFF")
            show_status()

        elif command == "yellow on":
            yellow.on()
            led.on()
            print("Yellow ON")
            show_status()

        elif command == "yellow off":
            yellow.off()
            print("Yellow OFF")
            show_status()

        elif command == "green on":
            green.on()
            led.on()
            print("Green ON")
            show_status()

        elif command == "green off":
            green.off()
            print("Green OFF")
            show_status()

        elif command == "status":
            show_status()

        elif command == "all off":
            red.off()
            yellow.off()
            green.off()
            led.off()
            print("All lights OFF")
            show_status()

        else:
            print("Commands: red on/off, yellow on/off, green on/off, status, all off")

    except KeyboardInterrupt:
        print("\nStopping... turning all lights off")
        red.off()
        yellow.off()
        green.off()
        led.off()
        break
