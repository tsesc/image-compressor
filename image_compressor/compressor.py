from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image


@dataclass
class CompressResult:
    original_size: int
    compressed_size: int
    quality: int
    scale: float
    output_path: Path


def parse_size(size_str: str) -> int:
    """Parse human-readable size string to bytes. e.g. '5MB', '500KB'."""
    size_str = size_str.strip().upper()
    units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
    for unit, multiplier in sorted(units.items(), key=lambda x: -len(x[0])):
        if size_str.endswith(unit):
            number = size_str[: -len(unit)].strip()
            return int(float(number) * multiplier)
    return int(size_str)


def _estimate_size(img: Image.Image, quality: int) -> int:
    """Encode image to JPEG in memory and return the byte size."""
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.tell()


def _search_quality(img: Image.Image, target_bytes: int) -> int | None:
    """Binary search for the highest JPEG quality that fits within target_bytes.

    Returns None if even quality=1 exceeds the target.
    """
    lo, hi = 1, 95
    best: int | None = None

    while lo <= hi:
        mid = (lo + hi) // 2
        size = _estimate_size(img, mid)
        if size <= target_bytes:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1

    return best


def compress(
    input_path: str | Path,
    target_bytes: int,
    output_path: str | Path | None = None,
    min_quality: int = 20,
    min_scale: float = 0.3,
) -> CompressResult:
    """Compress an image to fit within target_bytes.

    Strategy:
    1. Try binary search on JPEG quality (95 -> min_quality).
    2. If quality alone isn't enough, progressively scale down resolution
       (in 10% steps) while re-searching quality each time.

    Args:
        input_path: Path to source image.
        target_bytes: Target file size in bytes.
        output_path: Where to save. Defaults to <name>_compressed.jpg.
        min_quality: Lowest acceptable JPEG quality.
        min_scale: Smallest acceptable scale factor (0.3 = 30% of original).

    Raises:
        ValueError: If the image cannot be compressed to target size
                    within the given constraints.
    """
    input_path = Path(input_path)
    original_size = input_path.stat().st_size

    if output_path is None:
        output_path = input_path.with_stem(f"{input_path.stem}_compressed").with_suffix(
            ".jpg"
        )
    output_path = Path(output_path)

    img = Image.open(input_path)
    if img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")

    original_width, original_height = img.size

    # Already under target?
    if original_size <= target_bytes:
        img.save(output_path, format="JPEG", quality=95, optimize=True)
        return CompressResult(
            original_size=original_size,
            compressed_size=output_path.stat().st_size,
            quality=95,
            scale=1.0,
            output_path=output_path,
        )

    # Phase 1: try quality-only compression at full resolution
    quality = _search_quality(img, target_bytes)
    if quality is not None and quality >= min_quality:
        img.save(output_path, format="JPEG", quality=quality, optimize=True)
        return CompressResult(
            original_size=original_size,
            compressed_size=output_path.stat().st_size,
            quality=quality,
            scale=1.0,
            output_path=output_path,
        )

    # Phase 2: scale down resolution + re-search quality
    scale = 0.9
    while scale >= min_scale:
        new_w = int(original_width * scale)
        new_h = int(original_height * scale)
        resized = img.resize((new_w, new_h), Image.LANCZOS)

        quality = _search_quality(resized, target_bytes)
        if quality is not None and quality >= min_quality:
            resized.save(output_path, format="JPEG", quality=quality, optimize=True)
            return CompressResult(
                original_size=original_size,
                compressed_size=output_path.stat().st_size,
                quality=quality,
                scale=scale,
                output_path=output_path,
            )

        scale -= 0.1

    raise ValueError(
        f"Cannot compress {input_path.name} to {target_bytes} bytes "
        f"within constraints (min_quality={min_quality}, min_scale={min_scale}). "
        f"Try a larger target size or relax constraints."
    )
