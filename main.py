from pathlib import Path

import click

from image_compressor.compressor import CompressResult, compress, parse_size


def _format_size(size_bytes: int) -> str:
    if size_bytes >= 1024**2:
        return f"{size_bytes / 1024**2:.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes} B"


def _print_result(result: CompressResult) -> None:
    ratio = result.compressed_size / result.original_size * 100
    click.echo(f"  Original:   {_format_size(result.original_size)}")
    click.echo(f"  Compressed: {_format_size(result.compressed_size)} ({ratio:.1f}%)")
    click.echo(f"  Quality:    {result.quality}")
    if result.scale < 1.0:
        click.echo(f"  Scale:      {result.scale:.0%}")
    click.echo(f"  Output:     {result.output_path}")


@click.command()
@click.argument("input_files", nargs=-1, required=True, type=click.Path(exists=True))
@click.option(
    "-t",
    "--target-size",
    required=True,
    help="Target file size, e.g. '5MB', '500KB', '2000000'.",
)
@click.option(
    "-o",
    "--output-dir",
    default=None,
    type=click.Path(),
    help="Output directory. Defaults to same directory as input.",
)
@click.option(
    "--min-quality",
    default=20,
    type=click.IntRange(1, 95),
    help="Minimum acceptable JPEG quality (default: 20).",
)
@click.option(
    "--min-scale",
    default=0.3,
    type=click.FloatRange(0.1, 1.0),
    help="Minimum scale factor for resolution (default: 0.3).",
)
@click.option(
    "--suffix",
    default="_compressed",
    help="Suffix for output filename (default: '_compressed').",
)
def main(
    input_files: tuple[str, ...],
    target_size: str,
    output_dir: str | None,
    min_quality: int,
    min_scale: float,
    suffix: str,
) -> None:
    """Compress images to a target file size while preserving visual quality."""
    target_bytes = parse_size(target_size)
    click.echo(f"Target size: {_format_size(target_bytes)}")
    click.echo()

    out_dir = Path(output_dir) if output_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    for file_str in input_files:
        input_path = Path(file_str)
        click.echo(f"Processing: {input_path.name}")

        if out_dir:
            output_path = out_dir / f"{input_path.stem}{suffix}.jpg"
        else:
            output_path = input_path.with_stem(f"{input_path.stem}{suffix}").with_suffix(
                ".jpg"
            )

        try:
            result = compress(
                input_path=input_path,
                target_bytes=target_bytes,
                output_path=output_path,
                min_quality=min_quality,
                min_scale=min_scale,
            )
            _print_result(result)
        except ValueError as e:
            click.echo(f"  Error: {e}", err=True)
        except Exception as e:
            click.echo(f"  Error: {e}", err=True)

        click.echo()


if __name__ == "__main__":
    main()
