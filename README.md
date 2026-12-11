# CleanRush

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/Interfaz-PyQt6-41CD52)
![Windows](https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011-0078D6)
![Versión](https://img.shields.io/badge/Versión-2.3.0-f59e0b)

**Limpiador de archivos temporales y cachés para Windows.** Analiza primero, enseña
exactamente qué va a borrar y solo entonces limpia: papelera de reciclaje, borrado
permanente, modo simulación y comprobaciones de seguridad por ruta.

---

## Qué hace

CleanRush libera espacio eliminando temporales, cachés de navegadores y restos de
actualizaciones, pero sin borrar a ciegas: primero calcula qué archivos y cuánto espacio
hay, y presenta el resultado para que el usuario decida. Incluye además dos páginas de
consulta que solo leen información del disco: **Discos** (salud y volúmenes de cada
unidad física) y **Mapa** (qué carpetas ocupan el espacio).

## Características

- **Analizar antes de limpiar**: tabla con archivos, tamaño y avisos por ubicación.
- **Modo simulación** por defecto en consola: `--clean` sin `--yes` nunca borra.
- **Papelera de reciclaje** como modo normal; el borrado permanente exige confirmación
  explícita de que no se puede deshacer.
- **Reglas de seguridad**: solo se borra dentro de las carpetas elegidas, nunca la raíz
  de una ubicación, y las rutas protegidas del sistema quedan bloqueadas.
- **Sin seguir enlaces simbólicos ni uniones** del sistema de archivos.
- **Catálogo de ubicaciones** por categorías: sistema, usuario, navegadores (Chrome,
  Edge, Firefox, Brave, Opera), desarrollo (pip, npm, Yarn, NuGet, Gradle) y carpetas
  personalizadas.
- **Página Discos** con modelo, bus, tipo de medio, salud, serie, firmware y volúmenes.
- **Página Mapa** con tamaño y proporción de cada carpeta, navegable y cancelable.
- **Historial** de limpiezas reales con exportación a CSV.
- **Temas claro y oscuro**, ajustes persistentes y aviso de permisos con reinicio
  elevado (UAC).
- **Modo consola** completo con salida JSON.
- **Trabajo en hilo aparte** con progreso y botón Detener.

## Tecnologías

| Capa | Tecnología |
| --- | --- |
| Lenguaje | Python 3.10+ (probado con 3.13.1) |
| Interfaz | PyQt6 |
| Sistema | Win32 mediante `ctypes` (papelera, discos, permisos) |
| Datos | JSON en `%APPDATA%\CleanRush\` |
| Pruebas | `unittest` (57 pruebas) y prueba de humo de Qt en offscreen |
| Empaquetado | PyInstaller (`build_exe.bat`) |

## Instalación

```bat
python -m pip install -r requirements.txt
```

## Uso

```bat
python cleanrush.py
```

Con permisos de administrador (pide UAC, no se eleva solo):

```bat
run_as_admin.bat
```

### Modo consola

```bat
python cleanrush.py --list-locations
python cleanrush.py --scan --json
python cleanrush.py --clean            REM simulación: no borra
python cleanrush.py --clean --yes      REM borra de verdad
python cleanrush.py --clean --yes --mode permanent
python cleanrush.py --empty-recycle-bin --yes
```

`--location CLAVE`, `--min-age HORAS` y `--risky` limitan la operación.

## Versiones

| Versión | Estado | Documentación |
| --- | --- | --- |
| 2.3.0 | Actual | [CleanRush-v2.3.0/README.md](CleanRush-v2.3.0/README.md) |
| 2.2.0 | Conservada | [CleanRush-v2.2.0/README.md](CleanRush-v2.2.0/README.md) |
| 2.1.0 | Conservada | [CleanRush-v2.1.0/README.md](CleanRush-v2.1.0/README.md) |
| 2.0.1 | Conservada | [CleanRush-v2.0.1/README.md](CleanRush-v2.0.1/README.md) |
| 2.0.0 | Conservada | [CleanRush-v2.0.0/README.md](CleanRush-v2.0.0/README.md) |
| 1.0.1-beta | Histórica | [CleanRush-v1.0.1-beta/README.md](CleanRush-v1.0.1-beta/README.md) |

La carpeta `exe/` contiene las compilaciones portables por versión.

## Estructura del repositorio

```
README.md                   Este documento
CleanRush-v1.0.1-beta/      Primera beta (ejecutable único)
CleanRush-v2.0.0/           Reescritura completa: motor y interfaz separados
CleanRush-v2.0.1/           Correcciones de la 2.0
CleanRush-v2.1.0/           Rediseño de la interfaz
CleanRush-v2.2.0/           Página de discos
CleanRush-v2.3.0/           Página de mapa de carpetas (versión actual)
exe/                        Ejecutables portables por versión
```

Dentro de cada versión: `cleanrush.py`, `cleanrush/core/` (motor sin Qt),
`cleanrush/ui/` (interfaz), `assets/`, `tests/`, `requirements.txt` y los `.bat`.

## Seguridad

- Solo se borra dentro de las carpetas de las ubicaciones elegidas.
- Nunca se borra la carpeta raíz de una ubicación.
- Rutas bloqueadas: `System32`, `SysWOW64`, `WinSxS`, `Program Files`, `SystemRoot`,
  `ProgramData`, `USERPROFILE` y raíces de unidad.
- No se siguen enlaces simbólicos ni uniones.
- Las carpetas añadidas a mano exigen aviso y casilla de confirmación, porque al
  limpiarlas se borra **todo** su contenido.
- Cada archivo se registra con su resultado; los fallos quedan en el historial.

## Datos y privacidad

Ajustes, historial e iconos generados viven en `%APPDATA%\CleanRush\`. La aplicación no
usa la red y no envía datos a ningún sitio.

## Pruebas

```bat
python -m unittest discover -s tests -p "test_*.py"
python tests/smoke_gui.py
```

Las pruebas usan carpetas temporales propias y simulan la llamada a la papelera: no
tocan archivos reales del sistema.

## Límites conocidos

- Sin permisos de administrador no se pueden limpiar carpetas del sistema.
- Los archivos en uso pueden fallar; se cuentan como avisos.
- No se eliminan las carpetas vacías que quedan tras la limpieza.
- La interfaz se ha validado en modo offscreen; la revisión visual final queda pendiente.
- No incluye análisis antivirus.

## Autor

Mario Hernández Jiménez.
