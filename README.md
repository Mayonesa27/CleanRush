# CleanRush 2.3.0

Limpiador de archivos temporales y cachés para Windows, con interfaz gráfica y modo
consola. Analiza primero, enseña qué va a borrar y solo entonces limpia.

## ✨ Características

- **Página «Mapa»**: elige una unidad y mira qué carpetas ocupan su espacio, con tamaño,
  proporción y número de archivos.
- Doble clic en una carpeta para entrar, **Subir** para volver y **Abrir en el
  Explorador** para ver la ruta actual.
- El mapa solo lee tamaños: no borra nada, y el análisis se puede detener.
- **Página «Discos»** con modelo, bus, salud, particiones y espacio de cada unidad.
- **Papelera por defecto**, borrado permanente con confirmación y reglas de seguridad
  por ruta.
- **Historial** con exportación a CSV y **ajustes** persistentes.

## 🚀 Uso

Doble clic en `CleanRush.exe`. Hace falta Windows 10 u 11 de 64 bits.

Si una carpeta del sistema necesita permisos, la ventana lo avisa y ofrece un botón para
reiniciar el programa como administrador.

## ⚠️ Límites conocidos

- Sin permisos de administrador no se pueden limpiar las carpetas del sistema.
- Los archivos en uso pueden fallar; se cuentan como avisos.
- No se eliminan las carpetas vacías que quedan tras la limpieza.
