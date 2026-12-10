"""Unit tests for Loki forwarding without needing Docker, Loki or credentials."""

import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ship-container-logs.py"
spec = importlib.util.spec_from_file_location("ship_container_logs", SCRIPT)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class LogCollectorTests(unittest.TestCase):
    def test_redact_known_greenmail_startup_secrets(self):
        raw = (
            "Launching java -Dgreenmail.users="
            "alice:alicepass@example.com,bob:bobpass@example.com now"
        )
        scrubbed = collector.redact_log_line(raw)
        self.assertIn("-Dgreenmail.users=[REDACTED]", scrubbed)
        self.assertNotIn("alicepass", scrubbed)
        self.assertNotIn("bobpass", scrubbed)

    def test_ordinary_log_line_is_preserved(self):
        self.assertEqual(
            collector.redact_log_line("  GET / HTTP/1.1 200\n"),
            "GET / HTTP/1.1 200",
        )

    @mock.patch.object(collector.http.client, "HTTPConnection")
    def test_ship_line_to_fixed_loopback_only(self, connection_type):
        response = connection_type.return_value.getresponse.return_value
        response.status = 204

        self.assertTrue(collector.ship_line("lab-roundcube", "GET / HTTP/1.1 200"))
        connection_type.assert_called_once_with("127.0.0.1", 3100, timeout=5)
        args, kwargs = connection_type.return_value.request.call_args
        self.assertEqual(args[:2], ("POST", "/loki/api/v1/push"))
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")

        payload = json.loads(kwargs["body"])
        self.assertEqual(payload["streams"][0]["stream"]["job"], "docker")
        self.assertEqual(payload["streams"][0]["stream"]["container"], "lab-roundcube")
        self.assertEqual(payload["streams"][0]["values"][0][1], "GET / HTTP/1.1 200")
        response.close.assert_called_once()
        connection_type.return_value.close.assert_called_once()

    @mock.patch.object(collector.http.client, "HTTPConnection")
    def test_secret_is_redacted_before_post(self, connection_type):
        response = connection_type.return_value.getresponse.return_value
        response.status = 204
        collector.ship_line(
            "lab-greenmail",
            "java -Dgreenmail.users=alice:secret@example.com",
        )
        encoded = connection_type.return_value.request.call_args.kwargs["body"]
        self.assertIn(b"[REDACTED]", encoded)
        self.assertNotIn(b"secret@example.com", encoded)

    @mock.patch.object(collector.http.client, "HTTPConnection")
    def test_empty_lines_are_skipped(self, connection_type):
        self.assertFalse(collector.ship_line("lab-greenmail", "   \n"))
        connection_type.assert_not_called()

    @mock.patch.object(collector.http.client, "HTTPConnection")
    def test_unrecognized_containers_are_rejected(self, connection_type):
        with self.assertRaises(ValueError):
            collector.ship_line("user-controlled-container", "message")
        connection_type.assert_not_called()

    @mock.patch.object(collector.http.client, "HTTPConnection")
    def test_non_204_response_raises(self, connection_type):
        response = connection_type.return_value.getresponse.return_value
        response.status = 401
        with self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            collector.ship_line("lab-greenmail", "message")
        connection_type.return_value.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
