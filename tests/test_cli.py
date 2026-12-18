"""Tests for BinLabeler."""
import json
import subprocess
import tempfile
from pathlib import Path


def _run_binlabeler(args, cwd):
    """Run binlabeler as a module."""
    result = subprocess.run(
        ["/workspace/opencode-lab/reseller-storage-bin-labeler-cli/venv/bin/python", "-m", "binlabeler"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    return result


def test_label_command():
    """Test the label command generates QR and manifest."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = _run_binlabeler(
            ["label", "--bin-id", "TEST01", "--contents", "Vintage Jacket,Old Book"],
            cwd=tmpdir,
        )
        assert result.returncode == 0, f"Command failed: {result.stderr}"
        # Check QR label was created
        qr_path = Path(tmpdir) / "bin_TEST01" / "label_TEST01.png"
        assert qr_path.exists(), f"QR label not found at {qr_path}"
        # Check manifest
        manifest_path = Path(tmpdir) / "bin_TEST01" / "manifest.json"
        assert manifest_path.exists()
        manifest = json.loads(manifest_path.read_text())
        assert manifest["bin_id"] == "TEST01"
        assert "Vintage Jacket" in manifest["contents"]
        assert "Old Book" in manifest["contents"]


def test_scan_command():
    """Test the scan command reads bin manifests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a bin folder with manifest
        bin_dir = Path(tmpdir) / "bin_BIN01"
        bin_dir.mkdir()
        (bin_dir / "manifest.json").write_text(json.dumps({"bin_id": "BIN01", "contents": ["Item A", "Item B"]}))

        result = _run_binlabeler(["scan"], cwd=tmpdir)
        assert result.returncode == 0, f"Command failed: {result.stderr}"
        assert "BIN01" in result.stdout
        assert "Item A" in result.stdout
        assert "Item B" in result.stdout


def test_report_command():
    """Test the report command generates CSV."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create two bin folders
        for bid in ["BIN01", "BIN02"]:
            bin_dir = Path(tmpdir) / f"bin_{bid}"
            bin_dir.mkdir()
            (bin_dir / "manifest.json").write_text(json.dumps({"bin_id": bid, "contents": [f"Item {bid}-1", f"Item {bid}-2"]}))

        result = _run_binlabeler(["report"], cwd=tmpdir)
        assert result.returncode == 0, f"Command failed: {result.stderr}"
        report_path = Path(tmpdir) / "inventory_report.csv"
        assert report_path.exists()
        content = report_path.read_text()
        assert "BIN01" in content
        assert "BIN02" in content