# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
uv sync

# Run all tests
uv run pytest tests/ -v

# Run a single test
uv run pytest tests/test_compressor.py::TestCompress::test_compress_to_target -v

# Run CLI locally
uv run python main.py <image> -t <target-size>

# Install globally (editable — code changes take effect immediately)
uv tool install -e . --force
```

## Architecture

Two-module Python CLI tool that compresses images to a specified file size while maximising visual quality.

**`image_compressor/compressor.py`** — Core logic. Two-phase compression strategy:
1. Binary search on JPEG quality (95→min_quality) at full resolution
2. If quality alone can't hit the target, progressively scale down resolution in 10% steps and re-search quality at each scale

Uses `BytesIO` to estimate JPEG size in memory without disk writes. Only the final result is written to disk.

**`image_compressor/cli.py`** — Click-based CLI. Accepts multiple input files, parses human-readable size strings (e.g. `5MB`), and handles per-file errors gracefully.

**`main.py`** — Standalone entry point (same as cli.py). The installed CLI command uses `image_compressor.cli:main` via pyproject.toml `[project.scripts]`.

## Key Types

- `CompressResult` — dataclass returned by `compress()` containing original_size, compressed_size, quality, scale, output_path
- `parse_size(str) -> int` — converts "5MB", "500KB" etc. to bytes

## Design Decisions

- RGBA/P/LA images are auto-converted to RGB before JPEG encoding
- Binary search runs ~7 iterations max (quality range 1-95)
- Scale-down uses `Image.LANCZOS` for best downscale quality
- `min_quality` (default 20) and `min_scale` (default 0.3) prevent unusable output; `compress()` raises `ValueError` if constraints can't be met
