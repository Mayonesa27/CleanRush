"""Discos del equipo: volúmenes montados e información física.

Los volúmenes (letra, etiqueta, sistema de archivos, capacidad y espacio libre) se
leen con la API de Windows, que siempre está disponible. Los datos que solo conoce
el subsistema de almacenamiento (modelo, número de serie, bus, tipo de medio, salud
y estilo de particiones) se piden a PowerShell con Get-Disk/Get-Partition.

Todo fallo se degrada con elegancia: si PowerShell no responde se muestran los
volúmenes y una nota, nunca una excepción en la ventana.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import shutil
import string
import subprocess
from dataclasses import dataclass, field
from datetime import datetime

WINDOWS = os.name == "nt"

DRIVE_TYPE_LABELS = {
    "1": "Sin raíz",
    "2": "Extraíble",
    "3": "Fijo",
    "4": "Red",
    "5": "CD/DVD",
    "6": "RAM",
    "0": "Desconocido",
    "fixed": "Fijo",
    "removable": "Extraíble",
    "network": "Red",
    "cd-rom": "CD/DVD",
    "cdrom": "CD/DVD",
    "ram": "RAM",
    "norootdirectory": "Sin raíz",
    "unknown": "Desconocido",
}

BUS_LABELS = {
    "NVME": "NVMe",
    "SATA": "SATA",
    "USB": "USB",
    "SAS": "SAS",
    "RAID": "RAID",
    "SD": "SD",
    "MMC": "eMMC",
    "VIRTUAL": "Virtual",
    "FILE BACKED VIRTUAL": "Virtual",
    "SCSI": "SCSI",
    "1394": "FireWire",
    "UNKNOWN": "Desconocido",
    "": "—",
}

MEDIA_LABELS = {
    "SSD": "SSD",
    "HDD": "HDD",
    "SCM": "SCM",
    "UNSPECIFIED": "—",
    "": "—",
}


@dataclass(frozen=True)
class Volume:
    """Un volumen montado (una letra de unidad)."""

    letter: str
    label: str = ""
    filesystem: str = ""
    drive_type: str = ""
    total: int = 0
    free: int = 0
    health: str = ""

    @property
    def root(self) -> str:
        return f"{self.letter}:\\" if self.letter else ""

    @property
    def used(self) -> int:
        return max(0, self.total - self.free)

    @property
    def ratio(self) -> float:
        return (self.used / self.total) if self.total else 0.0

    @property
    def type_label(self) -> str:
        return drive_type_label(self.drive_type)

    @property
    def is_removable(self) -> bool:
        return self.type_label == "Extraíble"


@dataclass(frozen=True)
class Partition:
    """Una partición de un disco físico."""

    number: int
    size: int = 0
    letter: str = ""
    kind: str = ""


@dataclass(frozen=True)
class PhysicalDisk:
    """Un disco físico tal y como lo ve Windows."""

    number: int
    name: str
    serial: str = ""
    bus: str = ""
    media: str = ""
    rpm: int = 0
    size: int = 0
    style: str = ""
    status: str = ""
    health: str = ""
    boot: bool = False
    system: bool = False
    firmware: str = ""
    interface: str = ""
    partitions: tuple[Partition, ...] = ()
    volumes: tuple[Volume, ...] = ()

    @property
    def bus_label(self) -> str:
        return bus_label(self.bus)

    @property
    def media_label(self) -> str:
        return media_label(self.media)

    @property
    def speed_label(self) -> str:
        return f"{self.rpm} rpm" if self.rpm else ""

    @property
    def external(self) -> bool:
        return self.bus_label in {"USB", "SD", "eMMC", "FireWire"} or any(
            volume.is_removable for volume in self.volumes
        )

    @property
    def position_label(self) -> str:
        return "Externo" if self.external else "Interno"

    @property
    def reviewed_size(self) -> int:
        return self.size or sum(volume.total for volume in self.volumes)

    @property
    def free(self) -> int:
        return sum(volume.free for volume in self.volumes)

    @property
    def used(self) -> int:
        return max(0, self.reviewed_size - self.free)

    @property
    def ratio(self) -> float:
        return (self.used / self.reviewed_size) if self.reviewed_size else 0.0


@dataclass(frozen=True)
class DiskReport:
    """Foto completa del almacenamiento del equipo."""

    disks: tuple[PhysicalDisk, ...] = ()
    volumes: tuple[Volume, ...] = ()
    unassigned: tuple[Volume, ...] = ()
    note: str = ""
    gathered_at: str = ""

    @property
    def total_size(self) -> int:
        if self.disks:
            return sum(disk.reviewed_size for disk in self.disks)
        return sum(volume.total for volume in self.volumes)

    @property
    def total_free(self) -> int:
        return sum(volume.free for volume in self.volumes)

    @property
    def external_count(self) -> int:
        if self.disks:
            return sum(1 for disk in self.disks if disk.external)
        return sum(1 for volume in self.volumes if volume.is_removable)

    @property
    def volume_count(self) -> int:
        return len(self.volumes)


# --------------------------------------------------------------------------- #
# Lectura de volúmenes con la API de Windows
# --------------------------------------------------------------------------- #


def drive_type_label(value: object) -> str:
    """Traduce el tipo de unidad numérico o textual de Windows."""
    text = str(value or "").strip()
    if not text:
        return "Desconocido"
    return DRIVE_TYPE_LABELS.get(text.lower(), text)


def bus_label(value: object) -> str:
    text = str(value or "").strip().upper()
    return BUS_LABELS.get(text, text.title() if text else "—")


def media_label(value: object) -> str:
    text = str(value or "").strip().upper()
    return MEDIA_LABELS.get(text, text.title() if text else "—")


def windows_volumes() -> list[Volume]:
    """Volúmenes montados leídos con kernel32 (sin PowerShell)."""
    if not WINDOWS:
        return []
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - sin API no hay datos
        return []

    try:
        mask = int(kernel32.GetLogicalDrives())
    except Exception:  # noqa: BLE001
        return []

    found: list[Volume] = []
    for index, letter in enumerate(string.ascii_uppercase):
        if not mask & (1 << index):
            continue
        root = f"{letter}:\\"
        try:
            kind = int(kernel32.GetDriveTypeW(root))
        except Exception:  # noqa: BLE001
            kind = 0
        if kind == 1:  # DRIVE_NO_ROOT_DIR
            continue

        label_buffer = ctypes.create_unicode_buffer(261)
        fs_buffer = ctypes.create_unicode_buffer(261)
        serial = ctypes.c_uint32()
        max_length = ctypes.c_uint32()
        flags = ctypes.c_uint32()
        label = ""
        filesystem = ""
        try:
            ok = kernel32.GetVolumeInformationW(
                root,
                label_buffer,
                261,
                ctypes.byref(serial),
                ctypes.byref(max_length),
                ctypes.byref(flags),
                fs_buffer,
                261,
            )
            if ok:
                label = label_buffer.value.strip()
                filesystem = fs_buffer.value.strip()
        except Exception:  # noqa: BLE001 - etiqueta opcional
            pass

        free_bytes = ctypes.c_ulonglong()
        total_bytes = ctypes.c_ulonglong()
        available = ctypes.c_ulonglong()
        total = 0
        free = 0
        try:
            if kernel32.GetDiskFreeSpaceExW(
                root,
                ctypes.byref(available),
                ctypes.byref(total_bytes),
                ctypes.byref(free_bytes),
            ):
                total = int(total_bytes.value)
                free = int(free_bytes.value)
        except Exception:  # noqa: BLE001 - unidad desconectada
            pass

        found.append(
            Volume(
                letter=letter,
                label=label,
                filesystem=filesystem,
                drive_type=str(kind),
                total=total,
                free=free,
            )
        )
    return found


# --------------------------------------------------------------------------- #
# Información física con PowerShell
# --------------------------------------------------------------------------- #

_PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$volumes = @(Get-Volume | Where-Object { $_.DriveLetter } | ForEach-Object {
  [pscustomobject]@{
    Letter = [string]$_.DriveLetter
    Label = [string]$_.FileSystemLabel
    FileSystem = [string]$_.FileSystem
    DriveType = [string]$_.DriveType
    Size = [long]$_.Size
    Free = [long]$_.SizeRemaining
    Health = [string]$_.HealthStatus
  }
})
$disks = @(Get-Disk | ForEach-Object {
  [pscustomobject]@{
    Number = [int]$_.Number
    Name = [string]$_.FriendlyName
    Serial = [string]$_.SerialNumber
    Bus = [string]$_.BusType
    Media = [string]$_.MediaType
    Size = [long]$_.Size
    Style = [string]$_.PartitionStyle
    Status = [string]$_.OperationalStatus
    Health = [string]$_.HealthStatus
    Boot = [bool]$_.IsBoot
    System = [bool]$_.IsSystem
    Firmware = [string]$_.FirmwareVersion
  }
})
$partitions = @(Get-Partition | ForEach-Object {
  [pscustomobject]@{
    Disk = [int]$_.DiskNumber
    Number = [int]$_.PartitionNumber
    Letter = [string]$_.DriveLetter
    Size = [long]$_.Size
    Type = [string]$_.Type
  }
})
$cim = @(Get-CimInstance -ClassName Win32_DiskDrive | ForEach-Object {
  [pscustomobject]@{
    Index = [int]$_.Index
    Firmware = [string]$_.FirmwareRevision
    Interface = [string]$_.InterfaceType
    MediaType = [string]$_.MediaType
    Status = [string]$_.Status
  }
})
$physical = @(Get-PhysicalDisk | ForEach-Object {
  [pscustomobject]@{
    DeviceId = [int]$_.DeviceId
    Name = [string]$_.FriendlyName
    Media = [string]$_.MediaType
    Bus = [string]$_.BusType
    Health = [string]$_.HealthStatus
    Serial = [string]$_.SerialNumber
    SpindleSpeed = [int]$_.SpindleSpeed
  }
})
[pscustomobject]@{
  volumes = $volumes
  disks = $disks
  partitions = $partitions
  cim = $cim
  physical = $physical
} | ConvertTo-Json -Depth 6 -Compress
"""


def _powershell() -> str | None:
    for candidate in ("powershell.exe", "powershell", "pwsh.exe", "pwsh"):
        path = shutil.which(candidate)
        if path:
            return path
    return None


def _run_powershell(script: str, timeout: float = 25.0) -> str:
    executable = _powershell()
    if executable is None:
        raise OSError("PowerShell no está disponible.")
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    creation = 0
    if WINDOWS:
        creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    completed = subprocess.run(
        [
            executable,
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-EncodedCommand",
            encoded,
        ],
        capture_output=True,
        timeout=timeout,
        creationflags=creation,
        check=False,
    )
    output = completed.stdout.decode("utf-8-sig", errors="replace").strip()
    if not output:
        detail = completed.stderr.decode("utf-8-sig", errors="replace").strip()
        raise OSError(detail or "PowerShell no devolvió datos.")
    return output


def _as_list(value: object) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _as_int(value: object) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _as_text(value: object) -> str:
    return str(value or "").strip()


def _normalise_letter(value: object) -> str:
    text = _as_text(value).rstrip("\\/:").strip()
    return text[:1].upper() if text else ""


def _serial_key(value: object) -> str:
    """Normaliza un número de serie para emparejar disco lógico y físico."""
    text = _as_text(value).replace(" ", "").replace(".", "").upper()
    return "" if not text or set(text) <= {"0"} else text


def _volume_from_payload(item: dict) -> Volume | None:
    letter = _normalise_letter(item.get("Letter"))
    if not letter:
        return None
    return Volume(
        letter=letter,
        label=_as_text(item.get("Label")),
        filesystem=_as_text(item.get("FileSystem")),
        drive_type=_as_text(item.get("DriveType")),
        total=_as_int(item.get("Size")),
        free=_as_int(item.get("Free")),
        health=_as_text(item.get("Health")),
    )


def _merge_volumes(primary: list[Volume], fallback: list[Volume]) -> list[Volume]:
    """Prefiere las cifras de *primary* y rellena huecos con *fallback*."""
    by_letter = {volume.letter: volume for volume in fallback}
    merged: list[Volume] = []
    for volume in primary:
        other = by_letter.pop(volume.letter, None)
        if other is not None:
            volume = Volume(
                letter=volume.letter,
                label=volume.label or other.label,
                filesystem=volume.filesystem or other.filesystem,
                drive_type=volume.drive_type or other.drive_type,
                total=volume.total or other.total,
                free=volume.free if volume.total else other.free,
                health=volume.health or other.health,
            )
        merged.append(volume)
    merged.extend(by_letter.values())
    merged.sort(key=lambda item: item.letter)
    return merged


def parse_report(payload: object, volumes: list[Volume] | None = None) -> DiskReport:
    """Convierte el JSON de PowerShell en un DiskReport.

    Es una función pura para poder probarla con datos de ejemplo. Si el JSON no
    trae discos físicos, los volúmenes pasan a «sin asignar» y se explica en la nota.
    """
    data = payload if isinstance(payload, dict) else {}
    read_volumes = [
        volume
        for volume in (
            _volume_from_payload(item)
            for item in _as_list(data.get("volumes"))
            if isinstance(item, dict)
        )
        if volume is not None
    ]
    all_volumes = _merge_volumes(read_volumes, volumes or [])
    by_letter = {volume.letter: volume for volume in all_volumes}

    partitions_by_disk: dict[int, list[dict]] = {}
    for item in _as_list(data.get("partitions")):
        if isinstance(item, dict):
            partitions_by_disk.setdefault(_as_int(item.get("Disk")), []).append(item)

    cim_by_index: dict[int, dict] = {}
    for item in _as_list(data.get("cim")):
        if isinstance(item, dict):
            cim_by_index[_as_int(item.get("Index"))] = item

    physical_by_id: dict[int, dict] = {}
    physical_by_serial: dict[str, dict] = {}
    for item in _as_list(data.get("physical")):
        if not isinstance(item, dict):
            continue
        physical_by_id[_as_int(item.get("DeviceId"))] = item
        key = _serial_key(item.get("Serial"))
        if key:
            physical_by_serial[key] = item

    disks: list[PhysicalDisk] = []
    used_letters: set[str] = set()
    for item in _as_list(data.get("disks")):
        if not isinstance(item, dict):
            continue
        number = _as_int(item.get("Number"))
        info = cim_by_index.get(number, {})
        physical = physical_by_id.get(number)
        if physical is None:
            physical = physical_by_serial.get(_serial_key(item.get("Serial")), {})

        partitions: list[Partition] = []
        disk_volumes: list[Volume] = []
        for part in sorted(
            partitions_by_disk.get(number, []),
            key=lambda entry: _as_int(entry.get("Number")),
        ):
            letter = _normalise_letter(part.get("Letter"))
            partitions.append(
                Partition(
                    number=_as_int(part.get("Number")),
                    size=_as_int(part.get("Size")),
                    letter=letter,
                    kind=_as_text(part.get("Type")),
                )
            )
            if letter:
                volume = by_letter.get(letter)
                if volume is not None:
                    disk_volumes.append(volume)
                    used_letters.add(letter)

        media = _as_text(physical.get("Media")) or _as_text(item.get("Media"))
        if media.upper() in {"", "UNSPECIFIED"}:
            raw_media = _as_text(info.get("MediaType"))
            if "SSD" in raw_media.upper():
                media = "SSD"
            elif "HARD" in raw_media.upper() or "FIXED" in raw_media.upper():
                media = "HDD"

        size = _as_int(item.get("Size"))
        if not size:
            size = sum(volume.total for volume in disk_volumes)

        disks.append(
            PhysicalDisk(
                number=number,
                name=_as_text(item.get("Name")) or f"Disco {number}",
                serial=_as_text(item.get("Serial")),
                bus=_as_text(physical.get("Bus")) or _as_text(item.get("Bus")),
                media=media,
                rpm=_as_int(physical.get("SpindleSpeed")),
                size=size,
                style=_as_text(item.get("Style")),
                status=_as_text(item.get("Status")) or _as_text(info.get("Status")),
                health=_as_text(physical.get("Health")) or _as_text(item.get("Health")),
                boot=bool(item.get("Boot")),
                system=bool(item.get("System")),
                firmware=_as_text(item.get("Firmware"))
                or _as_text(info.get("Firmware")),
                interface=_as_text(info.get("Interface")),
                partitions=tuple(partitions),
                volumes=tuple(disk_volumes),
            )
        )

    disks.sort(key=lambda disk: (disk.number, disk.name.lower()))
    unassigned = [
        volume
        for volume in all_volumes
        if volume.letter not in used_letters
    ]

    note = ""
    if not disks:
        note = (
            "Windows no devolvió la información física de los discos; "
            "se muestran solo los volúmenes montados."
        )
    return DiskReport(
        disks=tuple(disks),
        volumes=tuple(all_volumes),
        unassigned=tuple(unassigned),
        note=note,
        gathered_at=datetime.now().isoformat(timespec="seconds"),
    )


def collect(timeout: float = 25.0) -> DiskReport:
    """Reúne la información de todos los discos; nunca lanza por falta de datos."""
    volumes = windows_volumes()
    try:
        raw = _run_powershell(_PS_SCRIPT, timeout=timeout)
        payload = json.loads(raw)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return DiskReport(
            disks=(),
            volumes=tuple(volumes),
            unassigned=tuple(volumes),
            note=(
                "No se pudo consultar el estado físico de los discos "
                f"({str(exc).splitlines()[0][:120] if str(exc) else 'sin detalle'}); "
                "se muestran solo los volúmenes montados."
            ),
            gathered_at=datetime.now().isoformat(timespec="seconds"),
        )
    return parse_report(payload, volumes)
