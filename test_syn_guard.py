import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from syn_guard import ChecklistError, blockers, format_report, main, parse_checklist


def row(identifier="build", status="pass", required=True):
    return {"id": identifier, "title": "Verify build", "status": status, "required": required}


class ChecklistTests(unittest.TestCase):
    def test_distinguishes_failed_required_and_optional_checks(self):
        checklist = parse_checklist({"release": "v1", "checks": [
            row(), row("smoke", "pending"), row("docs", "fail", False)
        ]})
        self.assertEqual([item.id for item in blockers(checklist)], ["smoke"])
        report = format_report(checklist)
        self.assertIn("v1: BLOCKED", report)
        self.assertIn("docs: Verify build (fail; optional)", report)

    def test_rejects_duplicate_ids_and_invalid_values(self):
        for entries in ([row(), row()], [row(status="unknown")], [row(required="false")], []):
            with self.subTest(entries=entries), self.assertRaises(ChecklistError):
                parse_checklist({"release": "v1", "checks": entries})

    def test_cli_readiness_and_invalid_input_use_different_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "release.json"
            cases = (
                (json.dumps({"release": "v1", "checks": [row()]}), 0),
                (json.dumps({"release": "v1", "checks": [row(status="fail")]}), 1),
                ("{", 2),
            )
            for payload, code in cases:
                with self.subTest(code=code):
                    path.write_text(payload, encoding="utf-8")
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(main([str(path)]), code)


if __name__ == "__main__":
    unittest.main()
