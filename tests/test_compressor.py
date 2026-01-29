from pathlib import Path

import pytest
from PIL import Image

from image_compressor.compressor import CompressResult, compress, parse_size


@pytest.fixture()
def sample_image(tmp_path: Path) -> Path:
    """Create a large-ish JPEG for testing (~500KB+)."""
    img = Image.new("RGB", (3000, 2000), color="red")
    # Add some variation so JPEG doesn't compress it to almost nothing
    pixels = img.load()
    for x in range(0, 3000, 3):
        for y in range(0, 2000, 3):
            pixels[x, y] = ((x * 7) % 256, (y * 13) % 256, (x + y) % 256)

    path = tmp_path / "sample.jpg"
    img.save(path, format="JPEG", quality=95)
    return path


class TestParseSize:
    def test_bytes(self):
        assert parse_size("1024") == 1024

    def test_kb(self):
        assert parse_size("500KB") == 500 * 1024

    def test_mb(self):
        assert parse_size("5MB") == 5 * 1024 * 1024

    def test_gb(self):
        assert parse_size("1GB") == 1024**3

    def test_lowercase(self):
        assert parse_size("5mb") == 5 * 1024 * 1024

    def test_with_decimal(self):
        assert parse_size("1.5MB") == int(1.5 * 1024 * 1024)

    def test_with_spaces(self):
        assert parse_size("  5MB  ") == 5 * 1024 * 1024


class TestCompress:
    def test_compress_to_target(self, sample_image: Path, tmp_path: Path):
        target = 100 * 1024  # 100KB
        output = tmp_path / "out.jpg"

        result = compress(sample_image, target_bytes=target, output_path=output)

        assert isinstance(result, CompressResult)
        assert result.compressed_size <= target
        assert result.output_path == output
        assert output.exists()

    def test_already_under_target(self, sample_image: Path, tmp_path: Path):
        original_size = sample_image.stat().st_size
        target = original_size + 1024 * 1024  # well above original
        output = tmp_path / "out.jpg"

        result = compress(sample_image, target_bytes=target, output_path=output)

        assert result.quality == 95
        assert result.scale == 1.0

    def test_default_output_path(self, sample_image: Path):
        target = 100 * 1024
        result = compress(sample_image, target_bytes=target)

        expected = sample_image.with_stem("sample_compressed").with_suffix(".jpg")
        assert result.output_path == expected
        assert expected.exists()

    def test_rgba_image(self, tmp_path: Path):
        """RGBA images should be converted to RGB."""
        img = Image.new("RGBA", (1000, 1000), color=(255, 0, 0, 128))
        path = tmp_path / "rgba.png"
        img.save(path, format="PNG")

        output = tmp_path / "out.jpg"
        result = compress(path, target_bytes=500 * 1024, output_path=output)

        assert output.exists()
        assert result.compressed_size <= 500 * 1024

    def test_impossible_target_raises(self, sample_image: Path, tmp_path: Path):
        output = tmp_path / "out.jpg"

        with pytest.raises(ValueError, match="Cannot compress"):
            compress(
                sample_image,
                target_bytes=100,  # 100 bytes is impossible
                output_path=output,
                min_quality=50,
                min_scale=0.5,
            )

    def test_scale_down_when_quality_not_enough(self, sample_image: Path, tmp_path: Path):
        """If target is very small, it should scale down."""
        target = 10 * 1024  # 10KB — likely needs resize
        output = tmp_path / "out.jpg"

        result = compress(
            sample_image,
            target_bytes=target,
            output_path=output,
            min_quality=20,
            min_scale=0.1,
        )

        assert result.compressed_size <= target
        assert result.scale < 1.0
