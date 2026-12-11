"""Tests for GitHub Actions SAST/DAST metrics without making network requests."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ship-ci-status.py"
spec = importlib.util.spec_from_file_location("ship_ci_status", SCRIPT)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class CIStatusTests(unittest.TestCase):
    def test_completed_job_outcomes(self):
        self.assertEqual(collector.interpret_job({"status": "completed", "conclusion": "success"}, "completed"), collector.PASSED)
        self.assertEqual(collector.interpret_job({"status": "completed", "conclusion": "failure"}, "completed"), collector.FAILED)
        self.assertEqual(collector.interpret_job({"status": "completed", "conclusion": "timed_out"}, "completed"), collector.FAILED)
        self.assertEqual(collector.interpret_job({"status": "completed", "conclusion": "skipped"}, "completed"), collector.OTHER)
        self.assertEqual(collector.interpret_job({"status": "completed", "conclusion": "cancelled"}, "completed"), collector.OTHER)

    def test_queued_and_running_statuses(self):
        self.assertEqual(collector.interpret_job({"status": "in_progress"}, "in_progress"), collector.RUNNING)
        self.assertEqual(collector.interpret_job({"status": "queued"}, "in_progress"), collector.QUEUED)
        self.assertEqual(collector.interpret_job(None, "in_progress"), collector.QUEUED)
        self.assertEqual(collector.interpret_job(None, "completed"), collector.OTHER)

    @mock.patch.object(collector, "github_api")
    def test_latest_main_workflow_run_and_jobs(self, api):
        api.side_effect = [
            {"workflow_runs": [{
                "id": 48700012345, "head_branch": "main",
                "status": "in_progress", "created_at": "2026-12-11T07:00:00Z",
            }]},
            {"jobs": [
                {"name": "Semgrep SAST", "status": "completed", "conclusion": "success"},
                {"name": "ZAP Passive Baseline", "status": "in_progress", "conclusion": None},
                {"name": "Gitleaks Secret Scanning", "status": "completed", "conclusion": "success"},
            ]},
        ]
        run_id, run_time, states = collector.collect_status()
        self.assertEqual(run_id, 48700012345)
        self.assertEqual(states, {"sast": 1, "dast": 2})
        self.assertGreater(run_time, 1700000000)
        self.assertIn("branch=main", api.call_args_list[0].args[0])
        self.assertIn("48700012345/jobs", api.call_args_list[1].args[0])

    @mock.patch.object(collector, "github_api")
    def test_rejects_unexpected_branch(self, api):
        api.return_value = {"workflow_runs": [{
            "id": 10, "head_branch": "other", "status": "completed",
            "created_at": "2026-12-11T07:00:00Z",
        }]}
        with self.assertRaisesRegex(ValueError, "branch"):
            collector.collect_status()

    def test_render_metrics_and_freshness(self):
        content = collector.render_metrics(
            48700012345, 1796972400.0, {"sast": 1, "dast": 0}, 1796972460.0
        )
        self.assertIn('devsecops_ci_job_status{check="sast"} 1', content)
        self.assertIn('devsecops_ci_job_status{check="dast"} 0', content)
        self.assertIn("devsecops_ci_collector_last_poll_timestamp_seconds 1796972460.000", content)
        self.assertIn("devsecops_ci_workflow_run_id 48700012345", content)
        with self.assertRaises(ValueError):
            collector.render_metrics(1, 1, {"sast": 9, "dast": 1}, 1)

    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ci-status.prom"
            with mock.patch.object(collector, "OUTPUT", path):
                collector.write_atomic("test_metric 1\n")
                self.assertEqual(path.read_text(), "test_metric 1\n")
                self.assertEqual(list(Path(directory).glob("*.tmp")), [])

    @mock.patch.object(collector.subprocess, "run")
    def test_gh_cli_without_shell_or_tokens(self, run):
        run.return_value.stdout = '{"jobs":[]}'
        data = collector.github_api("repos/mimos123/devsecops-observability/actions/runs/12/jobs")
        self.assertEqual(data, {"jobs": []})
        args = run.call_args.args[0]
        self.assertEqual(args[:2], ["gh", "api"])
        self.assertNotIn("shell", run.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
