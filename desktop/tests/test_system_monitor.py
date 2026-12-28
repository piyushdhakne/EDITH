import unittest
from unittest.mock import patch, Mock

from edith.core.system_monitor import SystemMonitor


class SystemMonitorTests(unittest.TestCase):
    @patch("edith.core.system_monitor.psutil.boot_time", return_value=1000.0)
    @patch("edith.core.system_monitor.psutil.disk_usage")
    @patch("edith.core.system_monitor.psutil.virtual_memory")
    @patch("edith.core.system_monitor.psutil.cpu_percent", return_value=37.5)
    @patch.object(SystemMonitor, "_gpu", return_value=("NVIDIA GeForce RTX 3050", 42.0))
    def test_sample_returns_real_metric_values(self, _gpu, cpu, memory, disk, _boot):
        memory.return_value = Mock(percent=60.0, used=8 * 1024**3, total=16 * 1024**3)
        disk.return_value = Mock(percent=50.0, free=100 * 1024**3)
        with patch("edith.core.system_monitor.time.time", return_value=1600.0):
            snapshot = SystemMonitor(root="/").sample()
        self.assertEqual(snapshot.cpu_percent, 37.5)
        self.assertEqual(snapshot.memory_percent, 60.0)
        self.assertEqual(snapshot.memory_used_gb, 8.0)
        self.assertEqual(snapshot.memory_total_gb, 16.0)
        self.assertEqual(snapshot.disk_percent, 50.0)
        self.assertEqual(snapshot.gpu_name, "NVIDIA GeForce RTX 3050")
        self.assertEqual(snapshot.gpu_percent, 42.0)
        self.assertEqual(snapshot.uptime_seconds, 600.0)

    @patch("edith.core.system_monitor.shutil.which", return_value=None)
    def test_missing_nvidia_tool_reports_gpu_as_unavailable(self, _which):
        name, usage = SystemMonitor()._gpu()
        self.assertIsNone(name)
        self.assertIsNone(usage)


if __name__ == "__main__":
    unittest.main()
