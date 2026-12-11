# CleanRush

![Windows](https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011-0078D6)
![Sin instalación](https://img.shields.io/badge/Instalaci%C3%B3n-ninguna-f59e0b)
![Versión](https://img.shields.io/badge/Versi%C3%B3n-2.3.0-f59e0b)

**Limpiador de archivos temporales y cachés para Windows, en un solo ejecutable.**
Analiza primero, enseña exactamente qué va a borrar y solo entonces limpia: papelera de
reciclaje, borrado permanente, modo simulación y comprobaciones de seguridad por ruta.
No hace falta instalar Python ni nada más.

---

## Descarga

Cada versión es un `.exe` portable. No hay instalador: se descarga la carpeta, se copia
donde quieras y se ejecuta.

| Versión | Ejecutable | Estado |
| --- | --- | --- |
| 2.3.0 | [exe/v2.3.0/CleanRush.exe](exe/v2.3.0/CleanRush.exe) | Actual |
| 2.2.0 | [exe/v2.2.0/CleanRush.exe](exe/v2.2.0/CleanRush.exe) | Conservada |
| 2.1.0 | [exe/v2.1.0/CleanRush.exe](exe/v2.1.0/CleanRush.exe) | Conservada |
| 2.0.1 | [exe/v2.0.1/CleanRush.exe](exe/v2.0.1/CleanRush.exe) | Conservada |
| 2.0.0 | [exe/v2.0.0/CleanRush.exe](exe/v2.0.0/CleanRush.exe) | Conservada |
| 1.0.1-beta | [exe/v1.0.1-beta/CleanRush.exe](exe/v1.0.1-beta/CleanRush.exe) | Histórica |

Cada carpeta del ejecutable tiene su propio `LEEME.txt`. Todas llevan las imágenes
dentro del binario.

## Qué hace

CleanRush libera espacio eliminando temporales, cachés de navegadores y restos de
actualizaciones, pero sin borrar a ciegas: primero calcula qué archivos y cuánto espacio
hay, y presenta el resultado para que tú decidas. Incluye además dos páginas de consulta
que solo leen información del disco: **Discos** (salud y volúmenes de cada unidad física)
y **Mapa** (qué carpetas ocupan el espacio).

## Características

- **Analizar antes de limpiar**: tabla con archivos, tamaño y avisos por ubicación.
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

## Uso

1. Descarga la carpeta de la versión que quieras y ábrela.
2. Ejecuta `CleanRush.exe`.
3. Pulsa **Analizar** y revisa qué se va a borrar.
4. Limpia a la papelera o de forma permanente.

Para limpiar carpetas del sistema, cierra la aplicación y ábrela con **Ejecutar como
administrador** (botón derecho sobre el `.exe`). La aplicación no se eleva sola.

La primera vez, Windows puede mostrar el aviso «Windows protegió su PC» porque el
ejecutable no tiene firma digital. Pulsa **Más información → Ejecutar de todas formas**.

### Modo consola

El ejecutable también acepta argumentos:

```bat
CleanRush.exe --list-locations
CleanRush.exe --scan --json
CleanRush.exe --clean            REM simulación: no borra
CleanRush.exe --clean --yes      REM borra de verdad
CleanRush.exe --clean --yes --mode permanent
CleanRush.exe --empty-recycle-bin --yes
```

`--location CLAVE`, `--min-age HORAS` y `--risky` limitan la operación.

## Qué necesita

- Windows 10 u 11, 64 bits.
- Nada más. No hace falta Python ni instalar componentes.
- Permisos de administrador solo para carpetas del sistema.

## Tecnologías

Hecho con **Python 3.10+** e interfaz **PyQt6**. La papelera, los discos y los permisos
usan la API de Windows desde Python (`ctypes`). Los ajustes y el historial se guardan en
JSON. El ejecutable se genera con **PyInstaller**.

## Versiones

Cada versión está en su propia carpeta, con su README y su registro de cambios:

| Versión | Estado | Documentación |
| --- | --- | --- |
| 2.3.0 | Actual | [CleanRush-v2.3.0/README.md](CleanRush-v2.3.0/README.md) |
| 2.2.0 | Conservada | [CleanRush-v2.2.0/README.md](CleanRush-v2.2.0/README.md) |
| 2.1.0 | Conservada | [CleanRush-v2.1.0/README.md](CleanRush-v2.1.0/README.md) |
| 2.0.1 | Conservada | [CleanRush-v2.0.1/README.md](CleanRush-v2.0.1/README.md) |
| 2.0.0 | Conservada | [CleanRush-v2.0.0/README.md](CleanRush-v2.0.0/README.md) |
| 1.0.1-beta | Histórica | [CleanRush-v1.0.1-beta/README.md](CleanRush-v1.0.1-beta/README.md) |

## Estructura del repositorio

```
README.md                   Este documento
exe/                        Ejecutables portables por versión (lo que se descarga)
CleanRush-v1.0.1-beta/      Código de la primera beta
CleanRush-v2.0.0/           Reescritura completa: motor e interfaz separados
CleanRush-v2.0.1/           Correcciones de la 2.0
CleanRush-v2.1.0/           Rediseño de la interfaz
CleanRush-v2.2.0/           Página de discos
CleanRush-v2.3.0/           Página de mapa de carpetas (versión actual)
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

## Límites conocidos

- Sin permisos de administrador no se pueden limpiar carpetas del sistema.
- Los archivos en uso pueden fallar; se cuentan como avisos.
- No se eliminan las carpetas vacías que quedan tras la limpieza.
- La interfaz se ha validado en modo offscreen; la revisión visual final queda pendiente.
- No incluye análisis antivirus.

## Autor

Mario Hernández Jiménez.
