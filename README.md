# BinLabeler

CLI tool for labeling storage bins with QR codes, tracking contents, generating inventory reports, and suggesting product names for eBay/Poshmark resale inventory. Built for resellers by Asdale Dynamics, LLC.

## Features

- **QR Labels**: Generate printable QR code labels for each storage bin
- **Content Tracking**: Store item manifests linked to bin IDs
- **Inventory Reports**: Export CSV reports for taxes and sales tracking
- **Bin Scanning**: Quickly locate items across all bins
- **AI Product Suggestions**: Uses local Ollama (or any OpenAI-compatible endpoint) to suggest listing titles

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

Or install from PyPI when published:
```bash
pip install binlabeler
```

## Usage

### Label a new bin

```bash
binlabeler label --bin-id BIN01 --contents "Vintage Levi's Jacket, Old Hardcover Book, Ceramic Mug"
```

This creates:
- `bin_BIN01/label_BIN01.png` — QR code label (print and tape to bin)
- `bin_BIN01/manifest.json` — Machine-readable contents list

### Scan all bins

```bash
binlabeler scan
```

Output:
```
Bin BIN01: Vintage Levi's Jacket, Old Hardcover Book, Ceramic Mug
Bin BIN02: Nintendo Switch Game, Charging Cable
```

### Generate inventory report

```bash
binlabeler report
```

Creates `inventory_report.csv`:
```csv
Bin ID,Items
BIN01,"Vintage Levi's Jacket; Old Hardcover Book; Ceramic Mug"
BIN02,"Nintendo Switch Game; Charging Cable"
```

### Get AI product-name suggestions (uses local Ollama by default)

```bash
binlabeler suggest --bin-id BIN01
```

With custom endpoint/model:
```bash
binlabeler suggest --bin-id BIN01 --api-endpoint http://localhost:11434/v1 --model mistral
```

## Requirements

- Python 3.8+
- For AI suggestions: Ollama running locally (`ollama serve`) or any OpenAI-compatible API endpoint

## Project Structure

```
src/binlabeler/
  cli.py       # Main CLI commands
  __main__.py  # Entry point
tests/         # pytest test suite
LICENSE        # MIT License
```

## License

MIT License — Copyright (c) 2026 Asdale Dynamics, LLC

See [LICENSE](LICENSE) for details.

## Credits

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io/) — beginner-friendly AI education, books, and practical tools.