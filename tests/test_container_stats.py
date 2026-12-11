"""Unit checks for host-side Docker stats parsing and Prometheus textfile rendering."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

FILE = Path(__file__).resolve().parents[1] / "scripts" / "ship-container-stats.py"
spec = importlib.util.spec_from_file_location("ship_container_stats", FILE)
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)


class ContainerStatsTests(unittest.TestCase):
    def test_byte_units(self):
        self.assertEqual(stats.parse_bytes("64MiB"), 64 * 1024**2)
        self.assertEqual(stats.parse_bytes("512KiB"), 512 * 1024)
        self.assertEqual(stats.parse_bytes("1.5GiB"), 1.5 * 1024**3)
        self.assertEqual(stats.parse_bytes("3MB"), 3000000)
        self.assertEqual(stats.parse_bytes("0B"), 0)

    def test_invalid_memory_and_percentage(self):
        with self.assertRaises(ValueError):
            stats.parse_bytes("nanMB")
        with self.assertRaises(ValueError):
            stats.parse_percent("-10%")
        self.assertAlmostEqual(stats.parse_percent("12.34%"), 12.34)

    @mock.patch.object(stats.subprocess, "run")
    def test_collect_only_running_expected_containers(self, run):
        run.side_effect = [
            mock.Mock(stdout="lab-roundcube\nother-service\n"),
            mock.Mock(stdout=json.dumps({
                "Name": "lab-roundcube",
                "CPUPerc": "2.10%",
                "MemUsage": "64MiB / 2GiB",
                "MemPerc": "3.13%",
            }) + "\n"),
        ]
        result = stats.collect()
        self.assertEqual(list(result), ["lab-roundcube"])
        self.assertAlmostEqual(result["lab-roundcube"]["cpu_percent"], 2.10)
        self.assertEqual(result["lab-roundcube"]["memory_usage_bytes"], 64 * 1024**2)
        self.assertEqual(result["lab-roundcube"]["memory_limit_bytes"], 2 * 1024**3)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args.args[0][-1], "lab-roundcube")

    def test_render_prometheus_metrics(self):
        result = stats.render_metrics({
            "lab-roundcube": {
                "cpu_percent": 22.5,
                "memory_usage_bytes": 1048576.0,
                "memory_limit_bytes": 1073741824.0,
                "memory_percent": 0.097656,
            },
        }, 1784000000.0)
        self.assertIn('devsecops_container_cpu_percent{container="lab-roundcube"} 22.500000', result)
        self.assertIn('devsecops_container_memory_usage_bytes{container="lab-roundcube"} 1048576.000000', result)
        self.assertIn('devsecops_container_stats_collected_timestamp_seconds{container="lab-roundcube"}', result)
        self.assertNotIn('container="lab-greenmail"', result)

    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(stats, "OUTPUT", Path(directory) / "container.prom"):
                stats.write_atomic("metric 123\n")
                self.assertEqual(stats.OUTPUT.read_text(), "metric 123\n")
                self.assertEqual(list(Path(directory).glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
