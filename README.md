# Remote IR Hand

Control an infrared device with hand gestures. A webcam captures your hand, MediaPipe tracks it, and an ESP32 sends the infrared signal.

[Releases](https://github.com/frix241/remoteirhand/releases) · [Issues](https://github.com/frix241/remoteirhand/issues) · [Español](#español)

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

Run the app from the repository root so it can find the `IRDB` directory. If you already cloned without submodules, run `git submodule update --init IRDB`. Set `CAMERA_INDEX` or `SERIAL_PORT` in [`gui_app.py`](gui_app.py) if the defaults don’t match your setup. Select a device’s `.ir` file in the browser to see its commands. Not every code in the database is supported by the firmware.

## Contributing

Run the parser tests without a webcam or ESP32:

```bash
python -m unittest test_irdb_parser
```

For hardware bugs, include your OS, ESP32 board, device model, and IR protocol. Report issues or propose changes on GitHub.

## License

Copyright 2026 Remote IR Hand contributors. Project code and documentation are licensed under [Apache 2.0](LICENSE). [Flipper-IRDB](https://github.com/Lucaslhm/Flipper-IRDB) is a separate [CC0-1.0 dependency](https://github.com/Lucaslhm/Flipper-IRDB/blob/f4fdb72281da42920ecede238bd19c088e7e8f6b/LICENSE). Python and Arduino libraries are installed separately under their own licenses.

## Español

Remote IR Hand permite controlar equipos infrarrojos con gestos. Una cámara captura la mano, MediaPipe detecta el gesto y el ESP32 emite la señal IR.

### Instalación

Necesitas Python 3.12, una cámara web, un ESP32 conectado por USB, un circuito con LED infrarrojo (señal en GPIO 4) y un equipo con control IR. Carga el sketch siguiendo la [guía del firmware](separated_code/README.md#español) y ejecuta los comandos de [Quick start](#quick-start).

Ejecuta la app desde la raíz para que encuentre `IRDB`. Si clonaste sin submódulos, ejecuta `git submodule update --init IRDB`. Ajusta `CAMERA_INDEX` o `SERIAL_PORT` en [`gui_app.py`](gui_app.py) si es necesario y selecciona el archivo `.ir` de tu equipo. El firmware no admite todos los códigos de la base.

### Contribuciones y licencia

Prueba el analizador con `python -m unittest test_irdb_parser`. Si reportas un problema de hardware, incluye el sistema operativo, la placa ESP32, el modelo del equipo y el protocolo IR.

El código y la documentación usan [Apache 2.0](LICENSE). Flipper-IRDB es una dependencia separada bajo CC0-1.0; las demás dependencias conservan sus propias licencias.
