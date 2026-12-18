import click
import qrcode
import json
import os
import requests
from pathlib import Path


def decode_qr_from_image(image_path: Path) -> str | None:
    """Decode QR code from image file. Returns decoded data or None if failed."""
    try:
        from pyzbar.pyzbar import decode
        from PIL import Image
    except ImportError:
        return None

    try:
        img = Image.open(image_path)
        results = decode(img)
        if results:
            return results[0].data.decode("utf-8")
    except Exception:
        pass
    return None


def parse_bin_qr(qr_data: str) -> tuple[str, list[str]] | None:
    """Parse QR data in format 'BIN:bin_id:contents' into (bin_id, contents_list)."""
    if not qr_data.startswith("BIN:"):
        return None
    parts = qr_data.split(":", 2)
    if len(parts) != 3:
        return None
    bin_id = parts[1]
    contents = [c.strip() for c in parts[2].split(",")]
    return bin_id, contents


@click.group()
def cli():
    """BinLabeler - Label storage bins with QR codes, track contents, generate inventory reports."""
    pass


@cli.command()
@click.option("--bin-id", required=True, help="Unique bin identifier")
@click.option("--contents", required=True, help="Comma-separated list of item descriptions in this bin")
@click.option("--output-dir", type=Path, default=Path("."), help="Directory to write QR label files")
def label(bin_id, contents, output_dir):
    """Generate QR code labels for a storage bin."""
    bin_path = output_dir / f"bin_{bin_id}"
    bin_path.mkdir(parents=True, exist_ok=True)

    # Generate QR code linking to bin info
    qr_data = f"BIN:{bin_id}:{contents}"
    qr = qrcode.make(qr_data)
    qr_path = bin_path / f"label_{bin_id}.png"
    qr.save(qr_path)

    # Write bin manifest
    manifest_path = bin_path / "manifest.json"
    manifest = {"bin_id": bin_id, "contents": [c.strip() for c in contents.split(",")]}
    manifest_path.write_text(json.dumps(manifest, indent=2))

    click.echo(f"✓ Bin {bin_id} labeled at {qr_path}")


@cli.command()
@click.option("--input-dir", type=Path, default=Path("."), help="Directory containing bin folders")
@click.option("--from-qr", is_flag=True, help="Scan QR codes from label PNGs instead of manifests")
def scan(input_dir, from_qr):
    """Scan bin QR codes and report contents."""
    from pathlib import Path
    import json

    if from_qr:
        # Scan QR codes from label PNGs
        for bin_folder in sorted(input_dir.glob("bin_*")):
            label_files = list(bin_folder.glob("label_*.png"))
            if not label_files:
                click.echo(f"Bin {bin_folder.name}: no label PNG found")
                continue
            qr_data = decode_qr_from_image(label_files[0])
            if qr_data:
                parsed = parse_bin_qr(qr_data)
                if parsed:
                    bin_id, contents = parsed
                    click.echo(f"Bin {bin_id}: {', '.join(contents)}")
                else:
                    click.echo(f"Bin {bin_folder.name}: QR format not recognized")
            else:
                click.echo(f"Bin {bin_folder.name}: could not decode QR")
    else:
        # Read from manifests (default)
        for bin_folder in sorted(input_dir.glob("bin_*")):
            manifest_path = bin_folder / "manifest.json"
            if manifest_path.exists():
                manifest = json.loads(manifest_path.read_text())
                click.echo(f"Bin {manifest['bin_id']}: {', '.join(manifest['contents'])}")
            else:
                click.echo(f"Bin {bin_folder.name}: no manifest found")


@cli.command()
@click.option("--input-dir", type=Path, default=Path("."), help="Directory containing bin folders")
def report(input_dir):
    """Generate inventory report for all bins."""
    from pathlib import Path
    import json
    import csv

    bins = []
    for bin_folder in sorted(input_dir.glob("bin_*")):
        manifest_path = bin_folder / "manifest.json"
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text())
            bins.append(manifest)

    # Summary table
    total_items = sum(len(b["contents"]) for b in bins)
    click.echo(f"BinLabeler Inventory Report")
    click.echo(f"===========================")
    click.echo(f"Total bins: {len(bins)}")
    click.echo(f"Total items: {total_items}")
    click.echo("")

    # Detailed per-bin listing
    with open(input_dir / "inventory_report.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Bin ID", "Items"])
        for b in bins:
            writer.writerow([b["bin_id"], "; ".join(b["contents"])])

    click.echo(f"Report written to {input_dir / 'inventory_report.csv'}")


@cli.command()
@click.option("--bin-id", required=True, help="Bin ID to suggest product names for")
@click.option("--api-endpoint", default="http://localhost:11434/v1", help="OpenAI-compatible API endpoint (default: localhost Ollama)")
@click.option("--model", default="llama3", help="Model name to use (default: llama3)")
def suggest(bin_id, api_endpoint, model):
    """Suggest product names for bin contents using OpenAI-compatible endpoint."""
    from pathlib import Path
    import json

    manifest_path = Path(f"bin_{bin_id}") / "manifest.json"
    if not manifest_path.exists():
        click.echo(f"✗ No manifest found for bin {bin_id}. Run `binlabeler label` first.", err=True)
        return

    manifest = json.loads(manifest_path.read_text())
    contents_str = "; ".join(manifest["contents"])

    # Build the chat completion request
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant for resellers. Suggest concise, descriptive product names for items. Keep responses short and practical for eBay/Poshmark listings."},
            {"role": "user", "content": f"Given these bin contents: {contents_str}, suggest 3 product names suitable for eBay/Poshmark listings. Format as a simple bulleted list."}
        ],
        "temperature": 0.7,
    }

    try:
        response = requests.post(f"{api_endpoint}/chat/completions", json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        suggestion = data["choices"][0]["message"]["content"]
        click.echo(f"Product suggestions for bin {bin_id}:")
        click.echo(suggestion)
    except requests.exceptions.ConnectionError:
        click.echo(f"✗ Could not connect to API endpoint {api_endpoint}. Is Ollama running?", err=True)
    except requests.exceptions.Timeout:
        click.echo(f"✗ Request timed out after 30 seconds.", err=True)
    except requests.exceptions.HTTPError as e:
        click.echo(f"✗ API error: {e}", err=True)
    except KeyError:
        click.echo(f"✗ Unexpected API response format.", err=True)


main = cli