<div align="center">

<img src="CleanRush-v2.3.0/assets/imagen2.png" alt="CleanRush" width="140">

# CleanRush

**Limpia tu PC sin borrar a ciegas.**

![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=flat-square&logo=windows11&logoColor=white)
![64 bits](https://img.shields.io/badge/arquitectura-x64%20%2F%2064%20bits-4B5563?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/Interfaz-PyQt6-41CD52?style=flat-square)
![Sin conexión](https://img.shields.io/badge/Red-no%20usada-f59e0b?style=flat-square)

Analiza primero. Te enseña qué va a borrar. Solo entonces limpia.

</div>

---

## ✨ Qué hace

Libera espacio eliminando temporales, cachés de navegadores y restos de actualizaciones.
Antes de borrar calcula qué archivos y cuánto espacio hay, y te deja decidir. Incluye dos
páginas que solo leen el disco: **Discos** y **Mapa**.

## 🚀 Características

| Caracteristica | Descripción |
| --- | --- |
| **Analizar antes de limpiar** | Tabla con archivos, tamaño y avisos por ubicación. |
| **Papelera por defecto** | El borrado permanente pide confirmación. |
| **Reglas de seguridad** | No borra raíces ni rutas del sistema, ni sigue enlaces simbólicos. |
| **Catálogo de ubicaciones** | Sistema, usuario, navegadores y herramientas de desarrollo. |
| **Discos** | Modelo, bus, salud, serie, firmware y volúmenes. |
| **Mapa** | Qué carpetas ocupan el espacio, navegable y cancelable. |
| **Historial** | Limpiezas reales, exportables a CSV. |
| **Tema claro y oscuro** | Ajustes persistentes y aviso de permisos (UAC). |
| **Modo consola** | Salida JSON para automatizar. |

## 🧰 Tecnologías

| Capa | Herramienta |
| --- | --- |
| Lenguaje | Python 3.10+ |
| Interfaz | PyQt6 |
| Sistema | `ctypes` (papelera, discos, permisos) |
| Datos | JSON en `%APPDATA%\CleanRush\` |
| Ejecutable | PyInstaller |

## 📖 Uso

1. Abre **CleanRush**.
2. Pulsa **Analizar** y revisa qué se va a borrar.
3. Limpia a la papelera o de forma permanente.

> Para carpetas del sistema, ábrelo como administrador. La app no se eleva sola.

---

<div align="center">

Hecho por [Mayonesa_72](https://github.com/Mayonesa27)

</div>
