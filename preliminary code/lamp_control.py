"""
Lamp control via serial input
Control GPIO 8 lamp from Mac through serial console
"""
import machine
import sys

# Lamp on GPIO 8
lamp = machine.Pin(8, machine.Pin.OUT)
lamp.off()

# Status LED
led = machine.Pin("LED", machine.Pin.OUT)

print("=" * 50)
print("Lamp Control (GPIO 8)")
print("Type commands in console:")
print("  'on'  - Turn lamp ON")
print("  'off' - Turn lamp OFF")
print("  'toggle' - Toggle lamp")
print("  'status' - Show current status")
print("=" * 50)

def show_status():
    state = "ON" if lamp.value() == 1 else "OFF"
    print(f"Lamp is: {state}")

show_status()

while True:
    try:
        # Read input from Mac console
        command = input("Command: ").strip().lower()

        if command == "on":
            lamp.on()
            led.on()
            print("Lamp turned ON")
            show_status()

        elif command == "off":
            lamp.off()
            led.off()
            print("Lamp turned OFF")
            show_status()

        elif command == "toggle":
            lamp.toggle()
            led.toggle()
            show_status()

        elif command == "status":
            show_status()

        else:
            print("Unknown command. Try: on, off, toggle, status")

    except KeyboardInterrupt:
        print("\nStopping...")
        lamp.off()
        led.off()
        break
