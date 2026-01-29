# image-compressor

CLI tool to compress images to a target file size while preserving visual quality.

## Install

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
# Install globally
uv tool install -e .

# Or run directly without installing
uv run python main.py <image> -t <target-size>
```

## Usage

```bash
# Compress to 5MB
image-compressor photo.jpg -t 5MB

# Batch compress
image-compressor *.JPG -t 2MB

# Output to a specific directory
image-compressor photo.jpg -t 1MB -o output/

# Custom suffix
image-compressor photo.jpg -t 3MB --suffix _small
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `-t, --target-size` | (required) | Target file size, e.g. `5MB`, `500KB` |
| `-o, --output-dir` | same as input | Output directory |
| `--min-quality` | 20 | Minimum JPEG quality (1-95) |
| `--min-scale` | 0.3 | Minimum resolution scale factor (0.1-1.0) |
| `--suffix` | `_compressed` | Output filename suffix |

## How It Works

1. **Quality search** — Binary search for the highest JPEG quality that fits within the target size (at full resolution).
2. **Resolution fallback** — If quality alone isn't enough, progressively scale down resolution in 10% steps and re-search quality at each step.

This prioritises keeping the original resolution whenever possible.

## Development

```bash
uv sync                    # Install dependencies
uv run pytest tests/ -v    # Run tests
```
