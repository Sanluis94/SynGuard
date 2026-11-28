import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from syn_guard import ChecklistError, as_report, blockers, format_report, load_checklist, main, parse_checklist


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

    def test_json_report_preserves_order_and_readiness(self):
        report = as_report(parse_checklist({"release": "v2", "checks": [
            row("build"), row("smoke", "fail"), row("release-notes", "pending", False),
            row("review", "pending"),
        ]}))
        self.assertEqual(report["report_version"], 1)
        self.assertFalse(report["ready"])
        self.assertEqual(report["counts"], {"total": 4, "passed": 1, "blockers": 2, "advisories": 1})
        self.assertEqual([item["id"] for item in report["blockers"]], ["smoke", "review"])
        self.assertEqual([item["id"] for item in report["advisories"]], ["release-notes"])

    def test_bom_and_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "release.json"
            source.write_text(json.dumps({"release": "valid", "checks": [row()]}), encoding="utf-8-sig")
            self.assertEqual(load_checklist(source).release, "valid")
            source.write_text('{"release":"a","release":"b","checks":[]}', encoding="utf-8")
            with self.assertRaisesRegex(ChecklistError, "duplicate JSON key"):
                load_checklist(source)
            source.write_text('{"release":NaN,"checks":[]}', encoding="utf-8")
            with self.assertRaisesRegex(ChecklistError, "not valid JSON"):
                load_checklist(source)

    def test_cli_outputs_machine_readable_report_while_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "release.json"
            source.write_text(json.dumps({"release": "v1", "checks": [row(status="pending")]}), encoding="utf-8")
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                self.assertEqual(main(["--format", "json", str(source)]), 1)
            self.assertFalse(json.loads(output.getvalue())["ready"])
            self.assertEqual(errors.getvalue(), "")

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
