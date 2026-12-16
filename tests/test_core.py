"""Pruebas del núcleo de CleanRush (sin interfaz gráfica)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cleanrush.core import cleaner, disks, folders, formatting, history, locations, safety, scanner, settings, system  # noqa: E402
from cleanrush.core.models import FileEntry  # noqa: E402

WINDOWS = os.name == "nt"


class TemporaryDirectoryTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.dir = Path(self._temporary.name)

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def make_file(self, relative: str, content: bytes = b"x" * 10) -> Path:
        path = self.dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path


class SafetyTests(TemporaryDirectoryTest):
    def test_file_inside_allowed_root_is_accepted(self) -> None:
        target = self.make_file("cache/a.tmp")
        ok, reason = safety.check_deletable(target, [self.dir])
        self.assertTrue(ok, reason)

    def test_root_itself_is_rejected(self) -> None:
        ok, reason = safety.check_deletable(self.dir, [self.dir])
        self.assertFalse(ok)
        self.assertIn("raíz", reason)

    def test_outside_allowed_roots_is_rejected(self) -> None:
        target = self.make_file("a.tmp")
        ok, reason = safety.check_deletable(target, [self.dir / "otra"])
        self.assertFalse(ok)
        self.assertIn("fuera", reason)

    @unittest.skipUnless(WINDOWS, "requiere rutas de Windows")
    def test_system32_is_protected(self) -> None:
        system_root = Path(os.environ["SystemRoot"])
        target = system_root / "System32" / "drivers" / "etc" / "hosts"
        ok, reason = safety.check_deletable(target, [system_root / "Temp", system_root])
        self.assertFalse(ok)
        self.assertIn("protegida", reason)

    def test_roots_are_not_pruned_for_temp_like_paths(self) -> None:
        kept = safety.prune_roots([self.dir])
        self.assertEqual(kept, [self.dir])


class ScannerTests(TemporaryDirectoryTest):
    def location(self, **overrides) -> locations.Location:
        data = {
            "key": "test",
            "name": "Prueba",
            "description": "",
            "category": "Test",
            "roots": (str(self.dir),),
        }
        data.update(overrides)
        return locations.Location(**data)

    def test_finds_recursive_files_with_size(self) -> None:
        self.make_file("a.tmp", b"x" * 100)
        self.make_file("sub/b.tmp", b"y" * 50)
        report = scanner.scan([self.location()], options=scanner.ScanOptions())
        self.assertEqual(report.total_files, 2)
        self.assertEqual(report.total_size, 150)

    def test_patterns_filter_files(self) -> None:
        self.make_file("a.tmp")
        self.make_file("b.log")
        self.make_file("c.dmp")
        report = scanner.scan(
            [self.location(patterns=("*.tmp", "*.dmp"))], options=scanner.ScanOptions()
        )
        names = sorted(Path(entry.path).name for entry in report.scans[0].files)
        self.assertEqual(names, ["a.tmp", "c.dmp"])

    def test_non_recursive_location_skips_subfolders(self) -> None:
        self.make_file("a.tmp")
        self.make_file("sub/b.tmp")
        report = scanner.scan(
            [self.location(recursive=False)], options=scanner.ScanOptions()
        )
        self.assertEqual(report.total_files, 1)

    def test_min_age_filters_recent_files(self) -> None:
        old = self.make_file("viejo.tmp")
        self.make_file("nuevo.tmp")
        os.utime(old, (1_600_000_000, 1_600_000_000))
        report = scanner.scan(
            [self.location()], options=scanner.ScanOptions(min_age_hours=1)
        )
        names = [Path(entry.path).name for entry in report.scans[0].files]
        self.assertEqual(names, ["viejo.tmp"])

    def test_cancellation_stops_scan(self) -> None:
        for index in range(50):
            self.make_file(f"archivo{index}.tmp")
        report = scanner.scan(
            [self.location()],
            options=scanner.ScanOptions(),
            should_cancel=lambda: True,
        )
        self.assertTrue(report.cancelled)

    def test_truncation_limit_is_reported(self) -> None:
        for index in range(10):
            self.make_file(f"archivo{index}.tmp")
        report = scanner.scan(
            [self.location()], options=scanner.ScanOptions(max_files_per_location=4)
        )
        self.assertEqual(report.total_files, 4)
        self.assertTrue(report.scans[0].truncated)

    def test_missing_root_produces_empty_scan(self) -> None:
        location = self.location(roots=(str(self.dir / "no-existe"),))
        report = scanner.scan([location], options=scanner.ScanOptions())
        self.assertEqual(report.total_files, 0)


class CleanerTests(TemporaryDirectoryTest):
    def entries(self) -> list[FileEntry]:
        first = self.make_file("a.tmp", b"x" * 100)
        second = self.make_file("sub/b.tmp", b"y" * 50)
        return [
            FileEntry(first, first.stat().st_size, first.stat().st_mtime),
            FileEntry(second, second.stat().st_size, second.stat().st_mtime),
        ]

    def test_dry_run_does_not_delete(self) -> None:
        entries = self.entries()
        report = cleaner.clean(
            entries,
            options=cleaner.CleanOptions(dry_run=True),
            allowed_roots=[self.dir],
        )
        self.assertEqual(report.succeeded, 2)
        self.assertEqual(report.deleted, 0)
        self.assertEqual(report.freed, 0)
        self.assertEqual(report.would_free, 150)
        self.assertTrue(all(entry.path.exists() for entry in entries))

    def test_permanent_deletion_removes_files(self) -> None:
        entries = self.entries()
        report = cleaner.clean(
            entries,
            options=cleaner.CleanOptions(mode="permanent"),
            allowed_roots=[self.dir],
        )
        self.assertEqual(report.deleted, 2)
        self.assertEqual(report.freed, 150)
        self.assertFalse(any(entry.path.exists() for entry in entries))

    def test_read_only_file_is_deleted(self) -> None:
        target = self.make_file("solo_lectura.tmp")
        os.chmod(target, 0o444)
        entry = FileEntry(target, target.stat().st_size, target.stat().st_mtime)
        report = cleaner.clean(
            [entry],
            options=cleaner.CleanOptions(mode="permanent"),
            allowed_roots=[self.dir],
        )
        self.assertTrue(report.results[0].ok, report.results[0].error)
        self.assertFalse(target.exists())

    def test_files_outside_allowed_roots_are_refused(self) -> None:
        entries = self.entries()
        report = cleaner.clean(
            entries,
            options=cleaner.CleanOptions(mode="permanent"),
            allowed_roots=[self.dir / "otra"],
        )
        self.assertEqual(report.deleted, 0)
        self.assertEqual(report.failed, 2)
        self.assertTrue(all(entry.path.exists() for entry in entries))

    def test_recycle_mode_uses_windows_api(self) -> None:
        entries = self.entries()
        with mock.patch.object(system, "send_to_recycle_bin", return_value=True) as mocked:
            report = cleaner.clean(
                entries,
                options=cleaner.CleanOptions(mode="recycle"),
                allowed_roots=[self.dir],
            )
        self.assertEqual(report.deleted, 2)
        self.assertEqual(mocked.call_count, 2)
        self.assertTrue(all(entry.path.exists() for entry in entries))

    def test_recycle_failure_is_reported(self) -> None:
        entries = self.entries()[:1]
        with mock.patch.object(system, "send_to_recycle_bin", return_value=False):
            report = cleaner.clean(
                entries,
                options=cleaner.CleanOptions(mode="recycle"),
                allowed_roots=[self.dir],
            )
        self.assertEqual(report.deleted, 0)
        self.assertEqual(report.failed, 1)
        self.assertIn("papelera", (report.results[0].error or "").lower())

    def test_cancellation_keeps_remaining_files(self) -> None:
        entries = self.entries()
        report = cleaner.clean(
            entries,
            options=cleaner.CleanOptions(mode="permanent"),
            allowed_roots=[self.dir],
            should_cancel=lambda: True,
        )
        self.assertTrue(report.cancelled)
        self.assertEqual(report.results, [])
        self.assertTrue(all(entry.path.exists() for entry in entries))


class LocationTests(unittest.TestCase):
    def test_catalog_keys_are_unique(self) -> None:
        keys = [location.key for location in locations.CATALOG]
        self.assertEqual(len(keys), len(set(keys)))

    def test_risky_locations_are_disabled_by_default(self) -> None:
        for location in locations.CATALOG:
            if location.risky:
                self.assertFalse(location.default_enabled, location.key)

    def test_custom_location_from_folder(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            location = locations.custom_location("Mi carpeta", folder)
            self.assertEqual(location.category, "Personalizado")
            self.assertEqual(location.resolved_roots(), [Path(folder)])

    def test_grouping_keeps_categories(self) -> None:
        groups = locations.grouped(locations.CATALOG)
        self.assertIn("Sistema", groups)
        self.assertIn("Usuario", groups)
        self.assertIn("Navegadores", groups)

    def test_expansion_of_missing_environment_variable(self) -> None:
        location = locations.Location(
            key="x",
            name="X",
            description="",
            category="Test",
            roots=("%VARIABLE_QUE_NO_EXISTE_1234%\\temp",),
        )
        self.assertEqual(location.resolved_roots(), [])


class SettingsTests(TemporaryDirectoryTest):
    def store(self) -> settings.SettingsStore:
        return settings.SettingsStore(self.dir / "settings.json")

    def test_defaults_when_file_missing(self) -> None:
        loaded = self.store().load()
        self.assertEqual(loaded.theme, "dark")
        self.assertEqual(loaded.clean_mode, "recycle")

    def test_roundtrip(self) -> None:
        store = self.store()
        original = settings.AppSettings(
            theme="light",
            clean_mode="permanent",
            confirm_before_clean=False,
            min_age_hours=12.0,
            include_risky=True,
            disabled_locations=["prefetch"],
            history_limit=20,
        )
        store.save(original)
        loaded = store.load()
        self.assertEqual(loaded.theme, "light")
        self.assertEqual(loaded.clean_mode, "permanent")
        self.assertFalse(loaded.confirm_before_clean)
        self.assertEqual(loaded.min_age_hours, 12.0)
        self.assertTrue(loaded.include_risky)
        self.assertEqual(loaded.disabled_locations, ["prefetch"])
        self.assertEqual(loaded.history_limit, 20)

    def test_invalid_values_are_normalised(self) -> None:
        store = self.store()
        store.path.write_text(
            json.dumps({"theme": "neón", "clean_mode": "otro", "min_age_hours": -5}),
            encoding="utf-8",
        )
        loaded = store.load()
        self.assertEqual(loaded.theme, "dark")
        self.assertEqual(loaded.clean_mode, "recycle")
        self.assertEqual(loaded.min_age_hours, 0.0)

    def test_corrupt_file_is_quarantined(self) -> None:
        store = self.store()
        store.path.write_text("{esto no es json", encoding="utf-8")
        loaded = store.load()
        self.assertEqual(loaded.theme, "dark")
        self.assertTrue(store.path.with_suffix(".invalid").exists())

    def test_extra_locations_ignore_missing_folders(self) -> None:
        stored = settings.AppSettings(
            custom_locations=[
                {"name": "Inexistente", "path": str(self.dir / "nada")},
                {"name": "Real", "path": str(self.dir)},
            ]
        )
        extra = stored.extra_locations()
        self.assertEqual([location.name for location in extra], ["Real"])


class HistoryTests(TemporaryDirectoryTest):
    def store(self) -> history.HistoryStore:
        return history.HistoryStore(self.dir / "history.json")

    def entry(self, files: int = 3) -> history.HistoryEntry:
        return history.HistoryEntry(
            timestamp="2026-11-13T10:00:00",
            mode="recycle",
            files=files,
            size=1024,
            failed=0,
            duration=1.5,
        )

    def test_add_and_read(self) -> None:
        store = self.store()
        store.add(self.entry(5))
        entries = store.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].files, 5)
        self.assertEqual(entries[0].when, "13/11/2026 10:00")

    def test_limit_is_respected(self) -> None:
        store = self.store()
        for index in range(8):
            store.add(self.entry(index), limit=3)
        self.assertEqual(len(store.entries()), 3)

    def test_export_csv(self) -> None:
        store = self.store()
        store.add(self.entry())
        destination = self.dir / "export.csv"
        self.assertEqual(store.export_csv(destination), 1)
        content = destination.read_text(encoding="utf-8-sig")
        self.assertIn("Fecha;Modo;Archivos", content)
        self.assertIn("Papelera", content)

    def test_clear(self) -> None:
        store = self.store()
        store.add(self.entry())
        store.clear()
        self.assertEqual(store.entries(), [])

    def test_corrupt_file_returns_empty(self) -> None:
        store = self.store()
        store.path.write_text("no json", encoding="utf-8")
        self.assertEqual(store.entries(), [])


class FormattingTests(unittest.TestCase):
    def test_human_size(self) -> None:
        self.assertEqual(formatting.human_size(0), "0 B")
        self.assertEqual(formatting.human_size(512), "512 B")
        self.assertEqual(formatting.human_size(1024), "1 KB")
        self.assertEqual(formatting.human_size(1536), "1.5 KB")
        self.assertEqual(formatting.human_size(1024 ** 3 * 2), "2 GB")

    def test_human_count_and_duration(self) -> None:
        self.assertEqual(formatting.human_count(1234567), "1.234.567")
        self.assertEqual(formatting.human_duration(0.5), "500 ms")
        self.assertEqual(formatting.human_duration(2.25), "2.2 s")
        self.assertEqual(formatting.human_duration(75), "1 min 15 s")


class DisksTests(unittest.TestCase):
    PAYLOAD = {
        "volumes": [
            {
                "Letter": "C",
                "Label": "Sistema",
                "FileSystem": "NTFS",
                "DriveType": "Fixed",
                "Size": 1000,
                "Free": 400,
                "Health": "Healthy",
            },
            {
                "Letter": "E",
                "Label": "Expansion",
                "FileSystem": "exFAT",
                "DriveType": "Fixed",
                "Size": 2000,
                "Free": 1500,
                "Health": "Healthy",
            },
        ],
        "disks": [
            {
                "Number": 0,
                "Name": "SSD interno",
                "Serial": "SN-INTERNO",
                "Bus": "NVMe",
                "Media": "Unspecified",
                "Size": 1000,
                "Style": "GPT",
                "Status": "Online",
                "Health": "Healthy",
                "Boot": True,
                "System": True,
                "Firmware": "1.0",
            },
            {
                "Number": 1,
                "Name": "USB externo",
                "Serial": "SN-EXTERNO",
                "Bus": "USB",
                "Media": "HDD",
                "Size": 2000,
                "Style": "MBR",
                "Status": "Online",
                "Health": "Healthy",
                "Firmware": "2.0",
            },
        ],
        "partitions": [
            {"Disk": 0, "Number": 1, "Letter": "C", "Size": 1000, "Type": "Basic"},
            {"Disk": 1, "Number": 1, "Letter": "E", "Size": 2000, "Type": "Basic"},
        ],
        "cim": [
            {
                "Index": 0,
                "Firmware": "FW-0",
                "Interface": "NVMe",
                "MediaType": "SSD",
                "Status": "OK",
            }
        ],
        "physical": [
            {
                "DeviceId": 0,
                "Media": "SSD",
                "Bus": "NVMe",
                "Health": "Healthy",
                "SpindleSpeed": 0,
            },
            {
                "DeviceId": 1,
                "Media": "HDD",
                "Bus": "USB",
                "Health": "Healthy",
                "SpindleSpeed": 5400,
            },
        ],
    }

    def test_parse_maps_volumes_to_physical_disks(self) -> None:
        report = disks.parse_report(self.PAYLOAD)
        self.assertEqual(len(report.disks), 2)
        self.assertEqual(report.disks[0].volumes[0].letter, "C")
        self.assertEqual(report.disks[1].volumes[0].letter, "E")
        self.assertEqual(report.disks[1].volumes[0].filesystem, "exFAT")

    def test_media_comes_from_the_physical_disk(self) -> None:
        report = disks.parse_report(self.PAYLOAD)
        self.assertEqual(report.disks[0].media, "SSD")
        self.assertEqual(report.disks[0].media_label, "SSD")
        self.assertEqual(report.disks[1].speed_label, "5400 rpm")

    def test_external_disks_are_detected_by_bus(self) -> None:
        report = disks.parse_report(self.PAYLOAD)
        self.assertFalse(report.disks[0].external)
        self.assertTrue(report.disks[1].external)
        self.assertEqual(report.disks[1].position_label, "Externo")
        self.assertEqual(report.external_count, 1)

    def test_totals_and_free_space(self) -> None:
        report = disks.parse_report(self.PAYLOAD)
        self.assertEqual(report.total_size, 3000)
        self.assertEqual(report.total_free, 1900)
        self.assertEqual(report.volume_count, 2)
        self.assertEqual(report.note, "")

    def test_without_physical_disks_volumes_are_unassigned(self) -> None:
        report = disks.parse_report({"volumes": self.PAYLOAD["volumes"], "disks": []})
        self.assertEqual(report.disks, ())
        self.assertEqual(len(report.unassigned), 2)
        self.assertIn("solo los volúmenes", report.note)
        self.assertEqual(report.external_count, 0)

    def test_drive_type_and_bus_labels(self) -> None:
        self.assertEqual(disks.drive_type_label("3"), "Fijo")
        self.assertEqual(disks.drive_type_label("Removable"), "Extraíble")
        self.assertEqual(disks.bus_label("usb"), "USB")
        self.assertEqual(disks.media_label("ssd"), "SSD")
        self.assertEqual(disks.drive_type_label(""), "Desconocido")

    @unittest.skipUnless(WINDOWS, "solo Windows")
    def test_windows_volumes_are_read(self) -> None:
        found = disks.windows_volumes()
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(volume.letter for volume in found))
        self.assertTrue(any(volume.total > 0 for volume in found))

    @unittest.skipUnless(WINDOWS, "solo Windows")
    def test_collect_returns_a_report_with_volumes(self) -> None:
        report = disks.collect(timeout=40)
        self.assertIsInstance(report, disks.DiskReport)
        self.assertGreaterEqual(report.volume_count, 1)
        self.assertGreaterEqual(len(report.disks), 1)
        for disk in report.disks:
            self.assertTrue(disk.name)
            self.assertGreaterEqual(disk.size, 0)


class FoldersTests(TemporaryDirectoryTest):
    def build_tree(self) -> None:
        for name, size in (("Grande", 4000), ("Mediana", 2000), ("Pequeña", 500)):
            target = self.dir / name
            target.mkdir()
            (target / "a.bin").write_bytes(b"x" * size)
        nested = self.dir / "Mediana" / "sub" / "hondo"
        nested.mkdir(parents=True)
        (nested / "b.bin").write_bytes(b"y" * 300)
        (self.dir / "suelto.log").write_bytes(b"z" * 100)

    def test_sizes_are_grouped_by_top_level_folder(self) -> None:
        self.build_tree()
        scan = folders.scan_folders(self.dir)
        self.assertEqual([item.name for item in scan.folders], ["Grande", "Mediana", "Pequeña"])
        self.assertEqual(scan.folders[0].size, 4000)
        self.assertEqual(scan.folders[1].size, 2300)
        self.assertEqual(scan.folders[1].files, 2)
        self.assertEqual(scan.loose_files, 1)
        self.assertEqual(scan.loose_size, 100)
        self.assertEqual(scan.total_size, 6900)
        self.assertEqual(scan.total_files, 5)

    def test_share_is_a_percentage_of_the_total(self) -> None:
        self.build_tree()
        scan = folders.scan_folders(self.dir)
        total = sum(scan.share(item) for item in scan.folders)
        self.assertAlmostEqual(total, 6800 / 6900 * 100, places=1)
        self.assertAlmostEqual(scan.share(scan.folders[0]), 57.97, places=1)

    def test_summary_mentions_totals_and_permission_issues(self) -> None:
        self.build_tree()
        scan = folders.scan_folders(self.dir)
        self.assertIn("6.7 KB", scan.summary())
        self.assertIn("archivos sueltos", scan.summary())

    def test_cancellation_returns_partial_results(self) -> None:
        self.build_tree()
        scan = folders.scan_folders(self.dir, should_cancel=lambda: True)
        self.assertTrue(scan.cancelled)
        self.assertEqual(scan.folders, ())
        self.assertIn("cancelado", scan.summary())

    def test_progress_callback_receives_updates(self) -> None:
        self.build_tree()
        updates: list[tuple[str, int, int]] = []
        folders.scan_folders(
            self.dir, on_progress=lambda name, files, size: updates.append((name, files, size))
        )
        self.assertTrue(updates)
        self.assertTrue(any(name == "Grande" for name, _files, _size in updates))

    def test_missing_path_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            folders.scan_folders(self.dir / "no-existe")

    def test_file_path_is_rejected(self) -> None:
        target = self.make_file("archivo.txt")
        with self.assertRaises(ValueError):
            folders.scan_folders(target)


class SystemTests(unittest.TestCase):
    def test_summary_mentions_role(self) -> None:
        text = system.summary()
        self.assertTrue("administrador" in text or "usuario estándar" in text)
        self.assertIn("Python", text)

    def test_drives_are_listed(self) -> None:
        self.assertGreaterEqual(len(system.drives()), 1)

    @unittest.skipUnless(WINDOWS, "solo Windows")
    def test_recycle_bin_query(self) -> None:
        info = system.recycle_bin_info()
        self.assertIsNotNone(info)
        self.assertGreaterEqual(info.items, 0)

    def test_recycle_of_missing_file_fails_cleanly(self) -> None:
        self.assertFalse(system.send_to_recycle_bin(Path(tempfile.gettempdir()) / "no-existe-123.tmp"))


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "cleanrush.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    def test_version(self) -> None:
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("CleanRush", result.stdout)

    def test_list_locations(self) -> None:
        result = self.run_cli("--list-locations")
        self.assertEqual(result.returncode, 0)
        self.assertIn("user-temp", result.stdout)
        self.assertIn("chrome-cache", result.stdout)


if __name__ == "__main__":
    unittest.main()
