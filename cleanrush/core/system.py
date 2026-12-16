"""Integración con Windows: permisos, discos y papelera de reciclaje."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
import string
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

WINDOWS = os.name == "nt"

FO_DELETE = 3
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400

SHERB_NOCONFIRMATION = 0x0001
SHERB_NOPROGRESSUI = 0x0002
SHERB_NOSOUND = 0x0004


@dataclass(frozen=True)
class DriveInfo:
    root: str
    total: int
    free: int

    @property
    def used(self) -> int:
        return self.total - self.free


@dataclass(frozen=True)
class RecycleBinInfo:
    items: int
    size: int


def is_admin() -> bool:
    """True si el proceso tiene privilegios de administrador."""
    if not WINDOWS:
        return hasattr(os, "geteuid") and os.geteuid() == 0
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001 - cualquier fallo se trata como sin permisos
        return False


def relaunch_as_admin(extra_args: tuple[str, ...] = ()) -> bool:
    """Vuelve a lanzar la aplicación pidiendo elevación. Devuelve si se lanzó."""
    if not WINDOWS:
        return False
    if getattr(sys, "frozen", False):
        executable = sys.executable
        arguments = list(extra_args)
    else:
        executable = sys.executable
        arguments = [str(Path(sys.argv[0]).resolve()), *extra_args]
    parameters = subprocess.list2cmdline(arguments)
    try:
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, parameters, None, 1)
    except Exception:  # noqa: BLE001
        return False
    return int(result) > 32


def drives() -> list[DriveInfo]:
    """Unidades disponibles con su espacio total y libre."""
    found: list[DriveInfo] = []
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        if not os.path.exists(root):
            continue
        try:
            usage = shutil.disk_usage(root)
        except OSError:
            continue
        found.append(DriveInfo(root, usage.total, usage.free))
    return found


def send_to_recycle_bin(path: str | Path) -> bool:
    """Mueve un archivo a la papelera de reciclaje de Windows."""
    if not WINDOWS:
        return False
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", ctypes.c_uint16),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    try:
        resolved = str(Path(path).resolve())
    except OSError:
        return False
    buffer = ctypes.create_unicode_buffer(resolved + "\0", len(resolved) + 2)
    operation = SHFILEOPSTRUCTW()
    operation.wFunc = FO_DELETE
    operation.pFrom = ctypes.cast(buffer, wintypes.LPCWSTR)
    operation.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    try:
        code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    except Exception:  # noqa: BLE001
        return False
    return code == 0 and not operation.fAnyOperationsAborted


def recycle_bin_info() -> RecycleBinInfo | None:
    """Tamaño y número de elementos de la papelera, si Windows lo permite."""
    if not WINDOWS:
        return None

    class SHQUERYRBINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint32),
            ("i64Size", ctypes.c_int64),
            ("i64NumItems", ctypes.c_int64),
        ]

    info = SHQUERYRBINFO()
    info.cbSize = ctypes.sizeof(info)
    try:
        code = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
    except Exception:  # noqa: BLE001
        return None
    if code != 0:
        return None
    return RecycleBinInfo(int(info.i64NumItems), int(info.i64Size))


def empty_recycle_bin() -> bool:
    """Vacía la papelera de reciclaje sin diálogos."""
    if not WINDOWS:
        return False
    flags = SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
    try:
        code = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
    except Exception:  # noqa: BLE001
        return False
    return code in (0, 1)  # 1 = S_FALSE (ya estaba vacía)


def open_in_explorer(path: str | Path) -> bool:
    """Abre una carpeta en el Explorador de Windows."""
    target = Path(path)
    if not target.exists():
        return False
    if not WINDOWS:
        return False
    try:
        os.startfile(str(target))  # type: ignore[attr-defined]
    except OSError:
        return False
    return True


def summary() -> str:
    """Descripción breve del sistema para la barra de estado."""
    try:
        version = f"{platform.system()} {platform.release()}"
    except Exception:  # noqa: BLE001
        version = platform.system() or "Windows"
    role = "administrador" if is_admin() else "usuario estándar"
    return f"{version} · {role} · Python {platform.python_version()}"
