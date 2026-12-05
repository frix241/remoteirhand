<p align="center"><img src="logo.svg" width="88" alt=""></p>
<h1 align="center">Remote IR Hand</h1>
<p align="center">Control infrared devices with hand gestures, a webcam, and an ESP32.</p>
<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="separated_code/README.md">Firmware</a> ·
  <a href="https://github.com/frix241/remoteirhand/releases">Releases</a> ·
  <a href="LICENSE">Apache-2.0</a> ·
  <a href="#español">Español</a>
</p>

MediaPipe tracks your hand, the desktop app maps supported gestures to commands for your selected device, and an ESP32 transmits the infrared signal. You can browse the device database without an ESP32 in simulation mode.

![Remote IR Hand in simulation mode with a Samsung TV selected and its infrared commands listed](docs/screenshots/desktop.webp)

## Quick start

You’ll need Python 3.12, a webcam, a USB-connected ESP32, an IR LED circuit (signal on GPIO 4), and an IR-controlled device. The [firmware guide](separated_code/README.md) explains how to flash the ESP32.

```bash
git clone --recurse-submodules https://github.com/frix241/remoteirhand.git
cd remoteirhand
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

On Linux, install your distribution’s OpenGL and GLib runtime libraries if OpenCV reports missing `libGL.so.1` or `libgthread-2.0.so.0`.

On Windows, create the environment with `py -3.12 -m venv .venv` and activate it in PowerShell with `.\.venv\Scripts\Activate.ps1`.

If you already cloned without submodules, run `git submodule update --init IRDB`. Set `CAMERA_INDEX` in [`gui_app.py`](gui_app.py) if you need a different webcam. Select a device’s `.ir` file in the browser to see its commands. Not every code in the database is supported by the firmware.

## Development

Run the parser tests without a webcam or ESP32:

```bash
python -m unittest test_irdb_parser
```

For [hardware reports](https://github.com/frix241/remoteirhand/issues), include your OS, ESP32 board, device model, and IR protocol. The bundled [Flipper-IRDB submodule](https://github.com/Lucaslhm/Flipper-IRDB) is a separate [CC0-1.0 dependency](https://github.com/Lucaslhm/Flipper-IRDB/blob/f4fdb72281da42920ecede238bd19c088e7e8f6b/LICENSE).

## Español

Remote IR Hand permite controlar equipos infrarrojos con gestos. Una cámara captura la mano, MediaPipe detecta el gesto y el ESP32 emite la señal IR.

La app reúne el buscador de dispositivos, la cámara y los comandos IR en una sola ventana. El indicador del ESP32 muestra cuándo estás en modo simulación.

### Instalación

Necesitas Python 3.12, una cámara web, un ESP32 conectado por USB, un circuito con LED infrarrojo (señal en GPIO 4) y un equipo con control IR. Carga el sketch siguiendo la [guía del firmware](separated_code/README.md#español) y ejecuta los comandos de [Quick start](#quick-start).

Si clonaste sin submódulos, ejecuta `git submodule update --init IRDB`. Ajusta `CAMERA_INDEX` en [`gui_app.py`](gui_app.py) si necesitas otra cámara y selecciona el archivo `.ir` de tu equipo. El firmware no admite todos los códigos de la base.

### Desarrollo

Prueba el analizador con `python -m unittest test_irdb_parser`. Si [reportas un problema de hardware](https://github.com/frix241/remoteirhand/issues), incluye el sistema operativo, la placa ESP32, el modelo del equipo y el protocolo IR.
