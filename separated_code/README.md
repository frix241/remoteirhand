# ESP32 firmware

[Desktop setup](../README.md) · [Español](#español)

1. Open [`arduino_remote.ino`](arduino_remote/arduino_remote.ino) in Arduino IDE.
2. Install the **esp32** board package by Espressif and the **IRremote** library by Armin Joachimsmeyer (Arduino-IRremote, series 4.x). This sketch uses `IRremote.hpp`, not `IRremoteESP8266`.
3. Select **ESP32 Dev Module** (or your actual board) and its serial port. Connect the IR LED circuit to GPIO 4. GPIO 2 is used as a status indicator.
4. Upload the sketch. Close the serial monitor before starting the Python app so it can open the port at 115200 baud.

## Standalone gesture example

The [desktop app](../README.md) can browse device codes from Flipper-IRDB. The standalone [Python example](python_detection/detect_hands.py) instead sends the sketch’s built-in Samsung commands. It uses the same Python environment; set `SERIAL_PORT` and `CAMERA_INDEX` in the script, then run from the repository root:

```bash
python separated_code/python_detection/detect_hands.py
```

## Español

1. Abre [`arduino_remote.ino`](arduino_remote/arduino_remote.ino) en Arduino IDE.
2. Instala el paquete de placas **esp32** de Espressif y la biblioteca **IRremote** de Armin Joachimsmeyer (Arduino-IRremote, serie 4.x). El sketch usa `IRremote.hpp`, no `IRremoteESP8266`.
3. Selecciona **ESP32 Dev Module** (o tu modelo) y el puerto correspondiente. Conecta el circuito del LED IR a GPIO 4. GPIO 2 es el indicador de estado.
4. Sube el sketch y cierra el monitor serie antes de iniciar la app, que abre el puerto a 115200 baudios.

La [app de escritorio](../README.md#español) permite explorar códigos de Flipper-IRDB. El [ejemplo de Python sin interfaz Qt](python_detection/detect_hands.py) envía los comandos Samsung integrados en el sketch. Usa el mismo entorno Python; ajusta `SERIAL_PORT` y `CAMERA_INDEX` y ejecuta `python separated_code/python_detection/detect_hands.py` desde la raíz.
