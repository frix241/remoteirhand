# Remote IR Hand

Interfaz PyQt6 para detección de manos y selección de comandos IR. Incluye una implementación separada para Python y Arduino/ESP32.

## Estado

Proyecto de práctica conservado para consulta y mejora. Las instrucciones describen el código incluido; las limitaciones específicas se indican abajo.

## Uso

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Configurar cámara y puerto serie en `gui_app.py`. Para la variante ESP32, consultar `separated_code/README.md`. Se necesitan cámara y hardware IR para una prueba completa. `IRDB` es un submódulo. Descargar la base con `git submodule update --init IRDB`. Se restauró `.gitmodules` y se verificó el commit referenciado contra el repositorio original.

## Contenido

| Ruta | Contenido |
| --- | --- |
| [gui_app.py](gui_app.py) | Archivo del proyecto |
| [IRDB/](IRDB) | Referencia gitlink a la base de códigos IR |
| [irdb_parser.py](irdb_parser.py) | Archivo del proyecto |
| [main.py](main.py) | Archivo del proyecto |
| [requirements.txt](requirements.txt) | Dependencias Python |
| [separated_code/](separated_code) | Ejercicios y recursos |

## Mejoras de mantenimiento

El parser IR ignora metadatos anteriores al primer comando con nombre.

## Comprobaciones

`python -m unittest discover -p test_irdb_parser.py` y análisis sintáctico Python.

La cámara, MediaPipe, la interfaz gráfica y la emisión IR necesitan prueba con el hardware real.
