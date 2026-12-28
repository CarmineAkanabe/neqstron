from datetime import datetime

import pytest

from neqstron.cli import main
from neqstron.core.models import CheckResult, Status
from neqstron.reporting import report

NOW = datetime(2026, 12, 28, 21, 0, 0)


def _results():
    return [
        CheckResult(
            name="Disk space",
            status=Status.CRITICAL,
            summary="Low free space: C:\\ 95% used",
            suggestion="Free up space.",
        ),
        CheckResult(name="Memory", status=Status.OK, summary="40% in use"),
        CheckResult(name="System information", status=Status.INFO, summary="Windows 11"),
    ]


def test_text_report_has_overall_status_and_actions():
    text = report.render_text(_results(), NOW)
    assert "Overall:   CRITICAL" in text
    assert "RECOMMENDED ACTIONS" in text
    assert "-> Free up space." in text
    assert "2026-12-28 21:00:00" in text


def test_clean_run_reports_no_issues_and_info_does_not_affect_overall():
    results = [
        CheckResult(name="System information", status=Status.INFO, summary="Windows 11"),
        CheckResult(name="Memory", status=Status.OK, summary="40% in use"),
    ]
    text = report.render_text(results, NOW)
    assert "Overall:   OK" in text
    assert "No issues detected." in text


def test_html_report_escapes_untrusted_values():
    results = [CheckResult(name="Top processes", status=Status.INFO, summary="Most memory: <script>alert(1)</script>")]
    page = report.render_html(results, NOW)
    assert "<script>" not in page
    assert "&lt;script&gt;" in page


def test_save_report_writes_file_and_creates_folders(tmp_path):
    target = tmp_path / "nested" / "out.html"
    saved = report.save_report(_results(), target, NOW)
    assert saved.exists()
    assert "Neqstron diagnostic report" in saved.read_text(encoding="utf-8")


def test_unsupported_extension_is_rejected():
    with pytest.raises(ValueError):
        report.detect_format(report.Path("report.pdf"))


def test_cli_report_flag(tmp_path):
    target = tmp_path / "run.txt"
    main(["--only", "system", "--report", str(target)])
    assert "NEQSTRON DIAGNOSTIC REPORT" in target.read_text(encoding="utf-8")


def test_cli_rejects_bad_report_extension_before_running_checks():
    with pytest.raises(SystemExit):
        main(["--report", "run.pdf"])