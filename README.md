# CleanRush

Limpiador de archivos temporales y cachés para Windows. Analiza primero, enseña qué va a
borrar y solo entonces limpia. No borra a ciegas.

## Qué hace

Libera espacio eliminando temporales, cachés de navegadores y restos de actualizaciones.
Antes de borrar calcula qué archivos y cuánto espacio hay, y te deja decidir. Incluye dos
páginas de consulta que solo leen el disco: **Discos** (salud de cada unidad) y **Mapa**
(qué carpetas ocupan el espacio).

## Características

- Analizar antes de limpiar, con tabla de archivos, tamaño y avisos.
- Papelera de reciclaje por defecto; el borrado permanente pide confirmación.
- Reglas de seguridad: no borra la raíz de una ubicación ni rutas del sistema, y no
  sigue enlaces simbólicos.
- Catálogo de ubicaciones: sistema, usuario, navegadores (Chrome, Edge, Firefox, Brave,
  Opera) y desarrollo (pip, npm, Yarn, NuGet, Gradle).
- Página Discos con modelo, bus, salud, serie y volúmenes.
- Página Mapa con tamaño y proporción de cada carpeta.
- Historial con exportación a CSV.
- Tema claro y oscuro.
- Modo consola con salida JSON.

## Tecnologías

- Python 3.10+
- PyQt6 para la interfaz
- `ctypes` para la papelera, los discos y los permisos de Windows
- JSON para ajustes e historial
- PyInstaller para el ejecutable

## Uso

1. Abre CleanRush.
2. Pulsa **Analizar** y revisa qué se va a borrar.
3. Limpia a la papelera o de forma permanente.

Para carpetas del sistema, ábrelo como administrador. La aplicación no se eleva sola.

## Autor

Mario Hernández Jiménez.
