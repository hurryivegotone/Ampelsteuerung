import machine
import dht
from time import sleep

# GP0 = VCC (power)
vcc = machine.Pin(0, machine.Pin.OUT)
vcc.on()

# DHT11 on GP1
sensor = dht.DHT11(machine.Pin(1))

while True:
    try:
        sensor.measure()
        temp = sensor.temperature()
        humid = sensor.humidity()
        print(f"Temp: {temp}C  Humidity: {humid}%")
        sleep(2)
    except:
        print("Error reading sensor")
        sleep(2)
