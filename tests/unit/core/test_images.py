"""Tests for core.images module."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

import core.images
from core.constants import IMAGE_COPYRIGHT_NOTICE, IMAGE_CREDIT_TEXT, IMAGE_LICENSE_PAGE_URL
from core.images import (
    RIGHTS_XMP,
    create_responsive_variants,
    create_thumbnail,
    embed_png_xmp,
    optimize_png,
    process_plot_image,
)


@pytest.fixture(autouse=True)
def no_font_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Draw with the cached or the fallback font: without a cached one, `core.images` fetches the brand font from Cloud
    Storage. Patched at the client, because the CLI tests run the module anew."""
    monkeypatch.setattr("google.cloud.storage.Client", MagicMock(side_effect=RuntimeError("no download in tests")))


@pytest.fixture
def sample_image(tmp_path: Path) -> Path:
    """Create a sample test image."""
    img_path = tmp_path / "test_image.png"
    img = Image.new("RGB", (800, 600), color=(100, 150, 200))
    img.save(img_path)
    return img_path


def _xmp_of(path: Path) -> str:
    """Return the XMP packet Pillow reads from a PNG or WebP, or an empty string."""
    with Image.open(path) as img:
        img.load()
        xmp = img.info.get("xmp") or img.info.get("XML:com.adobe.xmp") or b""
    return xmp.decode("utf-8") if isinstance(xmp, bytes) else xmp


class TestRightsXmp:
    """The rights statement travels inside every published file."""

    def test_packet_is_well_formed_and_carries_the_rights(self) -> None:
        import xml.etree.ElementTree as ET

        text = RIGHTS_XMP.decode("utf-8")
        start, end = text.index("<x:xmpmeta"), text.index("</x:xmpmeta>") + len("</x:xmpmeta>")
        root = ET.fromstring(text[start:end])
        ns = {
            "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
            "dc": "http://purl.org/dc/elements/1.1/",
            "photoshop": "http://ns.adobe.com/photoshop/1.0/",
            "xmpRights": "http://ns.adobe.com/xap/1.0/rights/",
            "plus": "http://ns.useplus.org/ldf/xmp/1.0/",
        }
        desc = root.find("rdf:RDF/rdf:Description", ns)
        assert desc is not None
        assert desc.get(f"{{{ns['photoshop']}}}Credit") == IMAGE_CREDIT_TEXT
        assert desc.get(f"{{{ns['xmpRights']}}}WebStatement") == IMAGE_LICENSE_PAGE_URL
        assert desc.findtext("dc:rights/rdf:Alt/rdf:li", namespaces=ns) == IMAGE_COPYRIGHT_NOTICE
        assert desc.findtext("dc:creator/rdf:Seq/rdf:li", namespaces=ns) == "anyplot"
        licensor = desc.findtext("plus:Licensor/rdf:Seq/rdf:li/plus:LicensorURL", namespaces=ns)
        assert licensor == IMAGE_LICENSE_PAGE_URL

    def test_embed_keeps_pixels_and_is_idempotent(self, sample_image: Path) -> None:
        with Image.open(sample_image) as img:
            before = img.tobytes()

        embed_png_xmp(sample_image)
        once = sample_image.read_bytes()
        embed_png_xmp(sample_image)

        assert sample_image.read_bytes() == once
        assert once.count(b"XML:com.adobe.xmp") == 1
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(sample_image)
        with Image.open(sample_image) as img:
            assert img.tobytes() == before

    def test_embed_survives_pngquant(self, sample_image: Path) -> None:
        optimize_png(sample_image)
        embed_png_xmp(sample_image)
        assert IMAGE_CREDIT_TEXT in _xmp_of(sample_image)

    def test_embed_drops_bytes_after_iend(self, sample_image: Path) -> None:
        sample_image.write_bytes(sample_image.read_bytes() + b"\x00\x00trailing")
        embed_png_xmp(sample_image)
        assert sample_image.read_bytes().endswith(b"IEND\xaeB`\x82")
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(sample_image)

    def test_embed_keeps_other_itxt_chunks(self, tmp_path: Path) -> None:
        from PIL.PngImagePlugin import PngInfo

        path = tmp_path / "note.png"
        info = PngInfo()
        info.add_itxt("Comment", "kept")
        Image.new("RGB", (40, 30)).save(path, pnginfo=info)
        embed_png_xmp(path)
        with Image.open(path) as img:
            img.load()
            assert img.info.get("Comment") == "kept"
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(path)

    def test_process_to_non_png_output_does_not_raise(self, sample_image: Path, tmp_path: Path) -> None:
        output, thumb = tmp_path / "plot.webp", tmp_path / "thumb.webp"
        process_plot_image(sample_image, output, thumb, thumb_width=400, optimize=False)
        assert output.exists()
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(thumb)

    def test_embed_refuses_non_png(self, tmp_path: Path) -> None:
        path = tmp_path / "not.png"
        path.write_bytes(b"GIF89a")
        with pytest.raises(ValueError, match="not a PNG"):
            embed_png_xmp(path)

    def test_process_plot_image_embeds_in_output_and_thumbnail(self, sample_image: Path, tmp_path: Path) -> None:
        output, thumb = tmp_path / "plot.png", tmp_path / "thumb.png"
        process_plot_image(sample_image, output, thumb, thumb_width=400)
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(output)
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(thumb)

    def test_create_thumbnail_embeds_for_direct_callers(self, sample_image: Path, tmp_path: Path) -> None:
        png, webp = tmp_path / "thumb.png", tmp_path / "thumb.webp"
        create_thumbnail(sample_image, png, width=400)
        create_thumbnail(sample_image, webp, width=400)
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(png)
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(webp)

    def test_process_in_place_embeds(self, sample_image: Path) -> None:
        process_plot_image(sample_image, sample_image)
        assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(sample_image)

    def test_responsive_variants_all_carry_xmp(self, tmp_path: Path) -> None:
        src = tmp_path / "plot-light.png"
        Image.new("RGB", (1600, 900), color=(250, 248, 241)).save(src)
        variants = create_responsive_variants(src, tmp_path / "out")
        assert {v["format"] for v in variants} == {"png", "webp"}
        for variant in variants:
            assert IMAGE_COPYRIGHT_NOTICE in _xmp_of(Path(str(variant["path"]))), variant["path"]


class TestCreateThumbnail:
    """Tests for create_thumbnail function."""

    def test_creates_thumbnail_with_correct_width(self, sample_image: Path, tmp_path: Path) -> None:
        """Thumbnail should have the specified width."""
        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(sample_image, output_path, width=400)

        assert width == 400
        assert output_path.exists()

        # Verify the actual image dimensions
        result_img = Image.open(output_path)
        assert result_img.width == 400

    def test_maintains_aspect_ratio(self, sample_image: Path, tmp_path: Path) -> None:
        """Thumbnail should maintain the original aspect ratio."""
        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(sample_image, output_path, width=400)

        # Original is 800x600 (4:3), so 400 width should give 300 height
        assert height == 300

        result_img = Image.open(output_path)
        assert result_img.height == 300

    def test_custom_width(self, sample_image: Path, tmp_path: Path) -> None:
        """Thumbnail should respect custom width parameter."""
        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(sample_image, output_path, width=200)

        assert width == 200
        assert height == 150  # Maintains 4:3 ratio

    def test_handles_path_objects(self, sample_image: Path, tmp_path: Path) -> None:
        """Function should accept Path objects."""
        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(Path(sample_image), Path(output_path), width=400)

        assert width == 400
        assert output_path.exists()

    def test_default_width(self, sample_image: Path, tmp_path: Path) -> None:
        """Should use default width of 1200 if not specified."""
        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(sample_image, output_path)

        assert width == 1200  # Default width is 1200
        assert height == 900  # Original 800x600 scaled to 1200x900 (4:3 ratio)

    def test_portrait_image(self, tmp_path: Path) -> None:
        """Should handle portrait orientation images."""
        # Create portrait image (600x800)
        img_path = tmp_path / "portrait.png"
        img = Image.new("RGB", (600, 800), color=(100, 150, 200))
        img.save(img_path)

        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(img_path, output_path, width=300)

        assert width == 300
        assert height == 400  # Maintains 3:4 ratio

    def test_square_image(self, tmp_path: Path) -> None:
        """Should handle square images."""
        # Create square image
        img_path = tmp_path / "square.png"
        img = Image.new("RGB", (500, 500), color=(100, 150, 200))
        img.save(img_path)

        output_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(img_path, output_path, width=250)

        assert width == 250
        assert height == 250

    def test_very_small_width(self, sample_image: Path, tmp_path: Path) -> None:
        """Should handle very small thumbnail widths."""
        output_path = tmp_path / "tiny.png"
        width, height = create_thumbnail(sample_image, output_path, width=50)

        assert width == 50
        result_img = Image.open(output_path)
        assert result_img.width == 50


class TestProcessPlotImage:
    """Tests for process_plot_image function."""

    def test_creates_optimized_image_and_thumbnail(self, sample_image: Path, tmp_path: Path) -> None:
        """Should create both optimized image and thumbnail."""
        output_path = tmp_path / "output.png"
        thumb_path = tmp_path / "thumb.png"

        result = process_plot_image(sample_image, output_path, thumb_path)

        assert output_path.exists()
        assert thumb_path.exists()
        assert result["output"] == str(output_path)
        assert result["thumbnail"] == str(thumb_path)
        assert result["thumb_size"][0] == 1200  # Default width is 1200
        assert result["thumb_size"][1] == 900  # Original 800x600 scaled to 1200x900

    def test_without_thumbnail(self, sample_image: Path, tmp_path: Path) -> None:
        """Should work without creating a thumbnail."""
        output_path = tmp_path / "output.png"

        result = process_plot_image(sample_image, output_path, thumb_path=None)

        assert output_path.exists()
        assert "thumbnail" not in result

    def test_without_optimization(self, sample_image: Path, tmp_path: Path) -> None:
        """Should work without PNG optimization."""
        output_path = tmp_path / "output.png"

        result = process_plot_image(sample_image, output_path, optimize=False)

        assert output_path.exists()
        assert "bytes_saved" not in result

    def test_custom_thumb_width(self, sample_image: Path, tmp_path: Path) -> None:
        """Should respect custom thumbnail width."""
        output_path = tmp_path / "output.png"
        thumb_path = tmp_path / "thumb.png"

        result = process_plot_image(sample_image, output_path, thumb_path, thumb_width=300)

        assert result["thumb_size"][0] == 300


class TestOptimizePng:
    """Tests for optimize_png function."""

    def test_optimizes_image(self, sample_image: Path, tmp_path: Path) -> None:
        """Should optimize PNG file."""
        output_path = tmp_path / "optimized.png"
        bytes_saved = optimize_png(sample_image, output_path)

        assert output_path.exists()
        # bytes_saved can be negative if optimized is larger (rare for simple images)
        assert isinstance(bytes_saved, int)

    def test_overwrites_input_when_no_output(self, tmp_path: Path) -> None:
        """Should overwrite input file when output_path is None."""
        # Create a larger image for better optimization potential
        img_path = tmp_path / "to_optimize.png"
        img = Image.new("RGB", (1000, 1000), color=(100, 150, 200))
        img.save(img_path)

        bytes_saved = optimize_png(img_path, output_path=None)

        # File should still exist and function should return bytes saved
        assert img_path.exists()
        assert isinstance(bytes_saved, int)

    def test_accepts_path_objects(self, sample_image: Path, tmp_path: Path) -> None:
        """Should accept Path objects."""
        output_path = tmp_path / "optimized.png"
        bytes_saved = optimize_png(Path(sample_image), Path(output_path))

        assert output_path.exists()
        assert isinstance(bytes_saved, int)

    def test_accepts_string_paths(self, sample_image: Path, tmp_path: Path) -> None:
        """Should accept string paths."""
        output_path = tmp_path / "optimized.png"
        optimize_png(str(sample_image), str(output_path))

        assert output_path.exists()


class TestPictureWithTooManyColors:
    """A filled color field doesn't fit into 256 colors: pngquant gives up with status 99 and writes nothing."""

    @pytest.fixture
    def color_field(self, tmp_path: Path) -> Path:
        """Every red and green value once, each with a blue one of its own: 65,536 colors."""
        path = tmp_path / "field.png"
        field = Image.new("RGB", (256, 256))
        field.putdata([(x, y, (x * 7 + y * 13) % 256) for y in range(256) for x in range(256)])
        field.save(path)
        return path

    @staticmethod
    def _pngquant_ends_with(status: int, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("core.images._HAS_PNGQUANT", True)
        monkeypatch.setattr("subprocess.run", lambda args, **_: subprocess.CompletedProcess(args, status))

    def test_the_picture_is_kept_in_place(self, color_field: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        before = color_field.read_bytes()
        self._pngquant_ends_with(99, monkeypatch)
        assert optimize_png(color_field) == 0
        assert color_field.read_bytes() == before

    def test_the_picture_reaches_another_output(
        self, color_field: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._pngquant_ends_with(99, monkeypatch)
        assert optimize_png(color_field, tmp_path / "out.png") == 0
        assert (tmp_path / "out.png").read_bytes() == color_field.read_bytes()

    def test_another_spelling_of_the_same_file_is_kept_too(
        self, color_field: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        monkeypatch.chdir(color_field.parent)
        self._pngquant_ends_with(99, monkeypatch)
        with caplog.at_level("WARNING"):
            assert optimize_png(color_field.name, color_field) == 0
        assert "can't keep quality" in caplog.text

    def test_any_other_failure_still_stops(self, color_field: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self._pngquant_ends_with(2, monkeypatch)
        with pytest.raises(subprocess.CalledProcessError):
            optimize_png(color_field)

    @pytest.mark.skipif(not core.images._HAS_PNGQUANT, reason="needs the pngquant binary")
    def test_the_real_pngquant_leaves_such_a_picture_publishable(self, color_field: Path, tmp_path: Path) -> None:
        out, thumb = tmp_path / "plot.png", tmp_path / "thumb.png"
        assert process_plot_image(color_field, out, thumb, thumb_width=128)["bytes_saved"] == 0
        with Image.open(color_field) as before, Image.open(out) as after:
            assert before.convert("RGB").tobytes() == after.convert("RGB").tobytes()
        assert thumb.exists()
        assert IMAGE_CREDIT_TEXT in _xmp_of(out)


class TestErrorCases:
    """Tests for error handling."""

    def test_thumbnail_file_not_found(self, tmp_path: Path) -> None:
        """Should raise FileNotFoundError for missing input."""
        with pytest.raises(FileNotFoundError):
            create_thumbnail(tmp_path / "nonexistent.png", tmp_path / "out.png")

    def test_optimize_file_not_found(self, tmp_path: Path) -> None:
        """Should raise FileNotFoundError for missing input."""
        with pytest.raises(FileNotFoundError):
            optimize_png(tmp_path / "nonexistent.png", tmp_path / "out.png")


class TestPngquantFallback:
    """Tests for pngquant fallback behavior."""

    def test_pillow_fallback_when_no_pngquant(self, sample_image: Path, tmp_path: Path) -> None:
        """Should use Pillow fallback when pngquant is not available."""
        import core.images

        # Save original value
        original_has_pngquant = core.images._HAS_PNGQUANT
        try:
            # Mock pngquant not being available
            core.images._HAS_PNGQUANT = False

            output_path = tmp_path / "optimized.png"
            bytes_saved = optimize_png(sample_image, output_path)

            assert output_path.exists()
            assert isinstance(bytes_saved, int)
        finally:
            # Restore original value
            core.images._HAS_PNGQUANT = original_has_pngquant

    def test_optimize_png_with_pillow_fallback_inplace(self, tmp_path: Path) -> None:
        """Should optimize in-place with Pillow fallback."""
        import core.images

        # Create a test image
        img_path = tmp_path / "to_optimize.png"
        img = Image.new("RGB", (800, 600), color=(100, 150, 200))
        img.save(img_path)

        original_has_pngquant = core.images._HAS_PNGQUANT
        try:
            core.images._HAS_PNGQUANT = False
            bytes_saved = optimize_png(img_path, output_path=None)
            assert img_path.exists()
            assert isinstance(bytes_saved, int)
        finally:
            core.images._HAS_PNGQUANT = original_has_pngquant


class TestImageFormats:
    """Tests for different image formats and edge cases."""

    def test_rgba_image(self, tmp_path: Path) -> None:
        """Should handle RGBA images with transparency."""
        img_path = tmp_path / "rgba.png"
        img = Image.new("RGBA", (400, 300), color=(100, 150, 200, 128))
        img.save(img_path)

        output_path = tmp_path / "processed.png"
        process_plot_image(img_path, output_path)

        assert output_path.exists()

    def test_grayscale_image(self, tmp_path: Path) -> None:
        """Should handle grayscale images."""
        img_path = tmp_path / "gray.png"
        img = Image.new("L", (400, 300), color=128)
        img.save(img_path)

        # Thumbnail should work
        thumb_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(img_path, thumb_path, width=200)

        assert thumb_path.exists()
        assert width == 200

    def test_large_image(self, tmp_path: Path) -> None:
        """Should handle large images."""
        img_path = tmp_path / "large.png"
        img = Image.new("RGB", (4000, 3000), color=(100, 150, 200))
        img.save(img_path)

        thumb_path = tmp_path / "thumb.png"
        width, height = create_thumbnail(img_path, thumb_path, width=400)

        assert width == 400
        assert height == 300  # Maintains 4:3 ratio


class TestCreateResponsiveVariants:
    """Tests for create_responsive_variants function."""

    def test_creates_all_variants(self, sample_image: Path, tmp_path: Path) -> None:
        """Should create all 7 responsive variants.

        Phase C: output basename follows the input stem, so sample_image
        (test_image.png) produces test_image_*.{png,webp} + test_image.webp.
        """
        output_dir = tmp_path / "variants"
        results = create_responsive_variants(sample_image, output_dir, optimize=False)

        # 800px source: only 400px sized variant is smaller (800/1200 are skipped).
        expected_files = {"test_image_400.png", "test_image_400.webp", "test_image.webp"}
        actual_files = {f.name for f in output_dir.iterdir()}
        assert actual_files == expected_files
        assert len(results) == 3

    def test_creates_all_sizes_for_large_image(self, tmp_path: Path) -> None:
        """Should create all sized variants when source is large enough."""
        img_path = tmp_path / "large.png"
        Image.new("RGB", (4000, 3000), color=(100, 150, 200)).save(img_path)

        output_dir = tmp_path / "variants"
        results = create_responsive_variants(img_path, output_dir, optimize=False)

        expected_files = {
            "large_1200.png",
            "large_1200.webp",
            "large_800.png",
            "large_800.webp",
            "large_400.png",
            "large_400.webp",
            "large.webp",
        }
        actual_files = {f.name for f in output_dir.iterdir()}
        assert actual_files == expected_files
        assert len(results) == 7

    @pytest.mark.parametrize(
        ("stem", "surface"), [("plot-light", (0xFA, 0xF8, 0xF1)), ("plot-dark", (0x1A, 0x1A, 0x17))]
    )
    def test_transparent_pixels_take_the_theme_surface(self, tmp_path: Path, stem: str, surface: tuple) -> None:
        """A transparent margin must not turn black in the variants: it takes the theme's card surface."""
        img_path = tmp_path / f"{stem}.png"
        img = Image.new("RGBA", (2000, 1000), (0, 0, 0, 0))
        img.paste((0, 158, 115, 255), (800, 0, 1200, 1000))
        img.save(img_path)

        create_responsive_variants(img_path, tmp_path / "variants", optimize=False)

        for name in (f"{stem}_800.png", f"{stem}_800.webp"):
            with Image.open(tmp_path / "variants" / name) as out:
                rgb = out.convert("RGB")
                corner = rgb.getpixel((5, 5))
                # Lossy WebP shifts a near-grey a few levels (chroma subsampling); black would be 26 levels off.
                assert all(abs(a - b) <= 4 for a, b in zip(corner, surface, strict=True)), (name, corner)
                center = rgb.getpixel((400, 200))
                assert all(abs(a - b) <= 4 for a, b in zip(center, (0, 158, 115), strict=True)), (name, center)

    def test_correct_dimensions(self, tmp_path: Path) -> None:
        """Resized variants should have correct width and maintained aspect ratio."""
        img_path = tmp_path / "plot.png"
        Image.new("RGB", (2000, 1000), color=(50, 100, 150)).save(img_path)

        output_dir = tmp_path / "variants"
        create_responsive_variants(img_path, output_dir, optimize=False)

        img_800 = Image.open(output_dir / "plot_800.png")
        assert img_800.width == 800
        assert img_800.height == 400  # 2:1 ratio maintained

        img_400 = Image.open(output_dir / "plot_400.png")
        assert img_400.width == 400
        assert img_400.height == 200

    def test_webp_variants_created(self, tmp_path: Path) -> None:
        """WebP variants should be valid WebP files."""
        img_path = tmp_path / "plot.png"
        Image.new("RGB", (2000, 1000), color=(50, 100, 150)).save(img_path)

        output_dir = tmp_path / "variants"
        create_responsive_variants(img_path, output_dir, optimize=False)

        webp = Image.open(output_dir / "plot_800.webp")
        assert webp.format == "WEBP"
        assert webp.width == 800

        full_webp = Image.open(output_dir / "plot.webp")
        assert full_webp.format == "WEBP"
        assert full_webp.width == 2000

    def test_skips_sizes_larger_than_source(self, tmp_path: Path) -> None:
        """Should not create variants larger than the source image."""
        img_path = tmp_path / "small.png"
        Image.new("RGB", (500, 300), color=(100, 100, 100)).save(img_path)

        output_dir = tmp_path / "variants"
        create_responsive_variants(img_path, output_dir, optimize=False)

        # 500px source: only 400 < 500, so 400 variants + full webp.
        # Basename derived from input stem: small.png → small_*.{png,webp} + small.webp
        filenames = {f.name for f in output_dir.iterdir()}
        assert "small_1200.png" not in filenames
        assert "small_800.png" not in filenames
        assert "small_400.png" in filenames
        assert "small.webp" in filenames

    def test_handles_rgba_input(self, tmp_path: Path) -> None:
        """Should convert RGBA images to RGB."""
        img_path = tmp_path / "rgba.png"
        Image.new("RGBA", (2000, 1000), color=(100, 150, 200, 128)).save(img_path)

        output_dir = tmp_path / "variants"
        results = create_responsive_variants(img_path, output_dir, optimize=False)

        assert len(results) > 0
        img = Image.open(output_dir / "rgba_800.png")
        assert img.mode == "RGB"

    def test_creates_output_dir(self, sample_image: Path, tmp_path: Path) -> None:
        """Should create output directory if it doesn't exist."""
        output_dir = tmp_path / "new" / "nested" / "dir"
        create_responsive_variants(sample_image, output_dir, optimize=False)
        assert output_dir.exists()


class TestCLI:
    """Tests for command-line interface."""

    @pytest.fixture(autouse=True)
    def clean_module_cache(self):
        """Remove core.images from sys.modules to avoid runpy warning."""
        import sys

        # Remove module before test to allow clean runpy execution
        sys.modules.pop("core.images", None)
        yield
        # Clean up after test as well
        sys.modules.pop("core.images", None)

    def test_cli_thumbnail_command(self, sample_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should run thumbnail command from CLI."""
        import sys

        output_path = tmp_path / "thumb.png"

        # Mock sys.argv for CLI
        monkeypatch.setattr(sys, "argv", ["images", "thumbnail", str(sample_image), str(output_path), "300"])

        # Run the module
        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass  # Expected if print_usage was called

        # Check output was created
        assert output_path.exists()
        captured = capsys.readouterr()
        assert "300x" in captured.out  # Should print dimensions

    def test_cli_thumbnail_default_width(self, sample_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should use default width of 1200 for thumbnail."""
        import sys

        output_path = tmp_path / "thumb.png"

        monkeypatch.setattr(sys, "argv", ["images", "thumbnail", str(sample_image), str(output_path)])

        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass

        assert output_path.exists()
        result_img = Image.open(output_path)
        assert result_img.width == 1200

    def test_cli_process_command(self, sample_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should run process command from CLI."""
        import sys

        output_path = tmp_path / "output.png"
        thumb_path = tmp_path / "thumb.png"

        monkeypatch.setattr(sys, "argv", ["images", "process", str(sample_image), str(output_path), str(thumb_path)])

        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass

        assert output_path.exists()
        assert thumb_path.exists()
        captured = capsys.readouterr()
        assert "Processed:" in captured.out

    def test_cli_process_without_thumbnail(self, sample_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should run process command without thumbnail."""
        import sys

        output_path = tmp_path / "output.png"

        monkeypatch.setattr(sys, "argv", ["images", "process", str(sample_image), str(output_path)])

        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass

        assert output_path.exists()
        captured = capsys.readouterr()
        assert "Processed:" in captured.out

    def test_cli_unknown_command(self, monkeypatch, capsys) -> None:
        """Should print usage for unknown command."""
        import sys

        monkeypatch.setattr(sys, "argv", ["images", "unknown"])

        import runpy

        with pytest.raises(SystemExit):
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)

        captured = capsys.readouterr()
        assert "Unknown command: unknown" in captured.out

    def test_cli_no_args(self, monkeypatch, capsys) -> None:
        """Should print usage when no arguments given."""
        import sys

        monkeypatch.setattr(sys, "argv", ["images"])

        import runpy

        with pytest.raises(SystemExit):
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)

        captured = capsys.readouterr()
        assert "Usage:" in captured.out

    def test_cli_thumbnail_missing_args(self, monkeypatch, capsys) -> None:
        """Should print usage when thumbnail args are missing."""
        import sys

        monkeypatch.setattr(sys, "argv", ["images", "thumbnail", "input.png"])

        import runpy

        with pytest.raises(SystemExit):
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)

        captured = capsys.readouterr()
        assert "Usage:" in captured.out

    def test_cli_process_missing_args(self, monkeypatch, capsys) -> None:
        """Should print usage when process args are missing."""
        import sys

        monkeypatch.setattr(sys, "argv", ["images", "process", "input.png"])

        import runpy

        with pytest.raises(SystemExit):
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)

        captured = capsys.readouterr()
        assert "Usage:" in captured.out


class TestBrandingFunctions:
    """Tests for OG image branding functions."""

    @pytest.fixture
    def sample_plot_image(self, tmp_path: Path) -> Path:
        """Create a sample plot image for branding tests."""
        img_path = tmp_path / "plot.png"
        img = Image.new("RGB", (800, 600), color=(100, 150, 200))
        img.save(img_path)
        return img_path

    def test_get_font_fallback(self) -> None:
        """Should return a font (fallback if MonoLisa not available)."""
        from core.images import _get_font

        font = _get_font(32)
        assert font is not None

    def test_get_font_with_weight(self) -> None:
        """Should accept weight parameter."""
        from core.images import _get_font

        font = _get_font(24, weight=400)
        assert font is not None

    def test_draw_anyplot_wordmark(self, tmp_path: Path) -> None:
        """Should draw the wordmark with correct colors."""
        from PIL import ImageDraw

        from core.images import _draw_anyplot_wordmark

        img = Image.new("RGB", (400, 100), color="#f8f9fa")
        draw = ImageDraw.Draw(img)
        width = _draw_anyplot_wordmark(draw, 50, 30, font_size=32)

        assert width > 0
        # Save to verify visually if needed
        img.save(tmp_path / "wordmark_test.png")
        assert (tmp_path / "wordmark_test.png").exists()

    def test_draw_rounded_card(self, tmp_path: Path) -> None:
        """Should draw rounded card with shadow."""
        from core.images import _draw_rounded_card

        base = Image.new("RGBA", (400, 300), "#f8f9fa")
        content = Image.new("RGB", (200, 150), "#ffffff")

        _draw_rounded_card(base, content, x=50, y=50, padding=10, radius=12)

        # Verify image was modified (not just background color)
        base.save(tmp_path / "card_test.png")
        assert (tmp_path / "card_test.png").exists()

    def test_create_branded_og_image_from_path(self, sample_plot_image: Path, tmp_path: Path) -> None:
        """Should create branded OG image from file path."""
        from core.images import create_branded_og_image

        output_path = tmp_path / "branded.png"
        create_branded_og_image(sample_plot_image, output_path, spec_id="test-spec", library="matplotlib")

        assert output_path.exists()
        img = Image.open(output_path)
        assert img.width == 1200
        assert img.height == 630

    def test_create_branded_og_image_from_bytes(self, sample_plot_image: Path) -> None:
        """Should create branded OG image from bytes and return bytes."""
        from io import BytesIO

        from core.images import create_branded_og_image

        with open(sample_plot_image, "rb") as f:
            image_bytes = f.read()

        result = create_branded_og_image(image_bytes, spec_id="test-spec", library="matplotlib")

        assert isinstance(result, bytes)
        # Verify it's a valid PNG
        img = Image.open(BytesIO(result))
        assert img.width == 1200
        assert img.height == 630

    def test_create_branded_og_image_from_pil_image(self, tmp_path: Path) -> None:
        """Should create branded OG image from PIL Image."""
        from io import BytesIO

        from core.images import create_branded_og_image

        pil_img = Image.new("RGB", (800, 600), color=(100, 150, 200))
        result = create_branded_og_image(pil_img, spec_id="test-spec")

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == 1200

    def test_create_branded_og_image_rgba(self, tmp_path: Path) -> None:
        """Should handle RGBA images."""
        from core.images import create_branded_og_image

        rgba_img = Image.new("RGBA", (800, 600), color=(100, 150, 200, 128))
        result = create_branded_og_image(rgba_img)

        assert isinstance(result, bytes)

    def test_create_og_collage_single_image(self, sample_plot_image: Path) -> None:
        """Should create collage with single image."""
        from io import BytesIO

        from core.images import create_og_collage

        with open(sample_plot_image, "rb") as f:
            image_bytes = f.read()

        result = create_og_collage([image_bytes], labels=["test · matplotlib"])

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == 1200
        assert img.height == 630

    def test_create_og_collage_multiple_images(self, tmp_path: Path) -> None:
        """Should create collage with multiple images."""
        from io import BytesIO

        from core.images import create_og_collage

        # Create multiple test images
        images = []
        labels = []
        for i in range(6):
            img = Image.new("RGB", (400, 300), color=(100 + i * 20, 150, 200))
            buf = BytesIO()
            img.save(buf, "PNG")
            images.append(buf.getvalue())
            labels.append(f"test · lib{i}")

        result = create_og_collage(images, labels=labels)

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == 1200
        assert img.height == 630

    def test_create_og_collage_to_file(self, sample_plot_image: Path, tmp_path: Path) -> None:
        """Should save collage to file."""
        from core.images import create_og_collage

        output_path = tmp_path / "collage.png"
        create_og_collage([sample_plot_image], output_path=output_path)

        assert output_path.exists()
        img = Image.open(output_path)
        assert img.width == 1200

    def test_create_og_collage_empty_raises(self) -> None:
        """Should raise ValueError for empty image list."""
        from core.images import create_og_collage

        with pytest.raises(ValueError, match="At least one image"):
            create_og_collage([])

    def test_create_og_collage_without_labels(self, sample_plot_image: Path) -> None:
        """Should work without labels."""

        from core.images import create_og_collage

        result = create_og_collage([sample_plot_image])

        assert isinstance(result, bytes)

    def test_create_home_og_image_light(self) -> None:
        """create_home_og_image renders a 1200x630 PNG in light theme."""
        from io import BytesIO

        from core.images import OG_HEIGHT, OG_WIDTH, create_home_og_image

        result = create_home_og_image(theme="light")

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == OG_WIDTH
        assert img.height == OG_HEIGHT

    def test_create_home_og_image_dark(self) -> None:
        """create_home_og_image renders a 1200x630 PNG in dark theme."""
        from io import BytesIO

        from core.images import OG_HEIGHT, OG_WIDTH, create_home_og_image

        result = create_home_og_image(theme="dark")

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == OG_WIDTH
        assert img.height == OG_HEIGHT

    def test_create_home_og_image_to_file(self, tmp_path: Path) -> None:
        """create_home_og_image writes to disk when output_path is given."""
        from core.images import OG_HEIGHT, OG_WIDTH, create_home_og_image

        output_path = tmp_path / "home.png"
        create_home_og_image(output_path=output_path, theme="light")

        assert output_path.exists()
        img = Image.open(output_path)
        assert img.width == OG_WIDTH
        assert img.height == OG_HEIGHT

    def test_create_comparison_image_before_and_after(self, sample_plot_image: Path, tmp_path: Path) -> None:
        """create_comparison_image writes a 2400x800 PNG with both panels."""
        from core.images import COMPARE_HEIGHT, COMPARE_WIDTH, create_comparison_image

        output_path = tmp_path / "compare.png"
        create_comparison_image(
            sample_plot_image, sample_plot_image, output_path, spec_id="area-basic", library="matplotlib"
        )

        assert output_path.exists()
        img = Image.open(output_path)
        assert img.width == COMPARE_WIDTH
        assert img.height == COMPARE_HEIGHT

    def test_create_comparison_image_no_before(self, sample_plot_image: Path, tmp_path: Path) -> None:
        """create_comparison_image handles the 'first version' case (before=None)."""
        from core.images import COMPARE_HEIGHT, COMPARE_WIDTH, create_comparison_image

        output_path = tmp_path / "compare.png"
        create_comparison_image(None, sample_plot_image, output_path, spec_id="area-basic", library="matplotlib")

        assert output_path.exists()
        img = Image.open(output_path)
        assert img.width == COMPARE_WIDTH
        assert img.height == COMPARE_HEIGHT

    def test_create_comparison_image_dark_theme(self, sample_plot_image: Path, tmp_path: Path) -> None:
        """create_comparison_image honors theme='dark'."""
        from core.images import create_comparison_image

        output_path = tmp_path / "compare.png"
        create_comparison_image(
            sample_plot_image, sample_plot_image, output_path, spec_id="x", library="seaborn", theme="dark"
        )

        assert output_path.exists()

    def test_create_branded_og_image_unknown_library_falls_back(self, sample_plot_image: Path) -> None:
        """Unknown library names should still render (chip falls back to brand green)."""
        from io import BytesIO

        from core.images import create_branded_og_image

        result = create_branded_og_image(sample_plot_image, spec_id="x", library="not-a-real-lib")

        assert isinstance(result, bytes)
        img = Image.open(BytesIO(result))
        assert img.width == 1200

    def test_create_branded_og_image_dark_theme(self, sample_plot_image: Path) -> None:
        """create_branded_og_image renders correctly in dark theme."""
        from core.images import create_branded_og_image

        result = create_branded_og_image(sample_plot_image, spec_id="x", library="bokeh", theme="dark")

        assert isinstance(result, bytes)

    def test_create_og_collage_dark_theme(self, sample_plot_image: Path) -> None:
        """create_og_collage honors theme='dark'."""
        from core.images import create_og_collage

        result = create_og_collage([sample_plot_image], labels=["x · matplotlib"], theme="dark")

        assert isinstance(result, bytes)


class TestGetMonolisaFontPath:
    """Tests for _get_monolisa_font_path GCS font download."""

    @pytest.fixture(autouse=True)
    def _forget_download_failures(self):
        """The download cooldown is process-wide state; no test inherits another's failure."""
        import core.images

        core.images._font_download_failed_at.clear()
        yield
        core.images._font_download_failed_at.clear()

    def test_empty_cached_file_counts_as_missing(self, tmp_path: Path) -> None:
        """A 0-byte leftover of a failed download is not the font."""
        from unittest.mock import patch

        import core.images

        (tmp_path / "MonoLisaCodeUpright.ttf").touch()

        with patch("core.images.FONT_CACHE_DIR", tmp_path):
            assert core.images._get_monolisa_font_path(local_only=True) is None

    def test_failed_download_leaves_no_file_and_is_not_retried_at_once(self, tmp_path: Path) -> None:
        """A failed download must not leave a 0-byte file behind (PIL would fail
        on it for the life of the instance) and must not be retried on the very
        next render — one attempt per cooldown."""
        from unittest.mock import MagicMock, patch

        import core.images

        target = tmp_path / "MonoLisaCodeUpright.ttf"

        def leave_empty_file(filename: str) -> None:
            Path(filename).touch()  # what download_to_filename does before it fails
            raise RuntimeError("403 Forbidden")

        mock_client = MagicMock()
        mock_client.bucket.return_value.blob.return_value.download_to_filename.side_effect = leave_empty_file

        with (
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", return_value=mock_client) as client_cls,
        ):
            assert core.images._get_monolisa_font_path() is None
            assert not target.exists()
            assert not list(tmp_path.glob("*.part"))
            assert core.images._get_monolisa_font_path() is None

        assert client_cls.call_count == 1

    def test_returns_cached_font_without_gcs_call(self, tmp_path: Path) -> None:
        """Should return cached font path without calling GCS when file exists."""
        from unittest.mock import patch

        import core.images

        # Create fake cached font in tmp_path
        fake_font = tmp_path / "MonoLisaCodeUpright.ttf"
        fake_font.write_bytes(b"fake font data")

        with patch("core.images.FONT_CACHE_DIR", tmp_path):
            result = core.images._get_monolisa_font_path()

        assert result == fake_font

    @pytest.mark.parametrize(
        ("italic", "filename"), [(False, "MonoLisaCodeUpright.ttf"), (True, "MonoLisaCodeItalic.ttf")]
    )
    def test_downloads_from_gcs_on_cache_miss(self, tmp_path: Path, italic: bool, filename: str) -> None:
        """Each face comes from GCS, under its own object name, when it is not cached."""
        from unittest.mock import MagicMock, patch

        import core.images

        mock_blob = MagicMock()
        # The client writes into a `.part` file that is then renamed into place.
        mock_blob.download_to_filename.side_effect = lambda filename: Path(filename).write_bytes(b"font bytes")
        mock_bucket = MagicMock()
        mock_bucket.blob.return_value = mock_blob
        mock_client = MagicMock()
        mock_client.bucket.return_value = mock_bucket

        with (
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", return_value=mock_client),
        ):
            result = core.images._get_monolisa_font_path(italic=italic)

        # Verify GCS interactions
        mock_client.bucket.assert_called_once_with("anyplot-static")
        mock_bucket.blob.assert_called_once_with(f"fonts/v3/desktop/{filename}")
        mock_blob.download_to_filename.assert_called_once()
        assert result == tmp_path / filename
        assert result.read_bytes() == b"font bytes"
        assert not list(tmp_path.glob("*.part"))

    def test_each_process_downloads_into_its_own_partial_file(self, tmp_path: Path) -> None:
        """The lock serializes one process's threads only, and the cache directory
        is shared by every process on the host (pytest-xdist workers in CI). A
        `.part` named after the process keeps a peer's download from truncating
        this one's file, and this process never touches the peer's."""
        import os
        from unittest.mock import MagicMock, patch

        import core.images

        peer = tmp_path / f"MonoLisaCodeUpright.ttf.{os.getpid() + 1}.part"
        peer.write_bytes(b"half of a peer's download")
        written: list[str] = []

        def download(filename: str) -> None:
            written.append(Path(filename).name)
            Path(filename).write_bytes(b"font bytes")

        mock_client = MagicMock()
        mock_client.bucket.return_value.blob.return_value.download_to_filename.side_effect = download

        with (
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", return_value=mock_client),
        ):
            assert core.images._get_monolisa_font_path() == tmp_path / "MonoLisaCodeUpright.ttf"

        assert written == [f"MonoLisaCodeUpright.ttf.{os.getpid()}.part"]
        assert (tmp_path / "MonoLisaCodeUpright.ttf").read_bytes() == b"font bytes"
        assert peer.read_bytes() == b"half of a peer's download"

    def test_concurrent_misses_download_once_and_never_lose_the_font(self, tmp_path: Path) -> None:
        """Renders run in worker threads, two at a time. Two threads that miss the
        cache in the same instant must end up with ONE download and a usable
        font — the second waits on the lock and then finds the cache — and a
        failing peer must never delete a font a successful one published."""
        import threading
        import time
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import MagicMock, patch

        import core.images

        started = threading.Event()

        def slow_download(filename: str) -> None:
            started.set()
            time.sleep(0.05)  # long enough for the second thread to queue on the lock
            Path(filename).write_bytes(b"font bytes")

        mock_blob = MagicMock()
        mock_blob.download_to_filename.side_effect = slow_download
        mock_client = MagicMock()
        mock_client.bucket.return_value.blob.return_value = mock_blob

        with (
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", return_value=mock_client),
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            first = pool.submit(core.images._get_monolisa_font_path)
            started.wait(timeout=1)
            second = pool.submit(core.images._get_monolisa_font_path)
            results = {first.result(timeout=5), second.result(timeout=5)}

        assert results == {tmp_path / "MonoLisaCodeUpright.ttf"}
        assert mock_blob.download_to_filename.call_count == 1
        assert (tmp_path / "MonoLisaCodeUpright.ttf").read_bytes() == b"font bytes"

        # A later failure (cooldown expired, GCS down) must not touch the
        # published file: only its own `.part` is removed.
        core.images._font_download_failed_at.clear()
        (tmp_path / "MonoLisaCodeUpright.ttf").unlink()
        (tmp_path / "MonoLisaCodeItalic.ttf").write_bytes(b"italic bytes")

        def fail_after_opening(filename: str) -> None:
            Path(filename).touch()
            raise RuntimeError("403 Forbidden")

        mock_blob.download_to_filename.side_effect = fail_after_opening
        with (
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", return_value=mock_client),
        ):
            assert core.images._get_monolisa_font_path() is None

        assert (tmp_path / "MonoLisaCodeItalic.ttf").read_bytes() == b"italic bytes"
        assert not list(tmp_path.glob("*.part"))

    def test_returns_none_on_gcs_exception(self, tmp_path: Path) -> None:
        """Should return None gracefully when GCS download fails."""
        from unittest.mock import patch

        import core.images

        with (
            patch.object(type(tmp_path / "MonoLisaCodeUpright.ttf"), "exists", return_value=False),
            patch("core.images.FONT_CACHE_DIR", tmp_path),
            patch("google.cloud.storage.Client", side_effect=Exception("GCS unavailable")),
        ):
            result = core.images._get_monolisa_font_path()

        assert result is None

    def test_creates_cache_dir_on_download(self, tmp_path: Path) -> None:
        """Should create cache directory if it doesn't exist before downloading."""
        from unittest.mock import MagicMock, patch

        import core.images

        cache_dir = tmp_path / "nonexistent" / "subdir"
        mock_client = MagicMock()
        mock_client.bucket.return_value.blob.return_value = MagicMock()

        with (
            patch("core.images.FONT_CACHE_DIR", cache_dir),
            patch("google.cloud.storage.Client", return_value=mock_client),
        ):
            core.images._get_monolisa_font_path()

        assert cache_dir.exists()


class TestSetVariableWeight:
    """Tests for _set_variable_weight — the `wght` axis on a one- or two-axis variable font."""

    def test_sets_weight_and_keeps_other_axes_at_default(self) -> None:
        """MonoLisa v3 has `wght` + `GRAD`; only `wght` moves, GRAD stays at its default."""
        from unittest.mock import MagicMock

        import core.images

        font = MagicMock()
        font.get_variation_axes.return_value = [
            {"name": b"Weight", "minimum": 1, "default": 400, "maximum": 1000},
            {"name": b"Grade", "minimum": -50, "default": 0, "maximum": 50},
        ]

        core.images._set_variable_weight(font, 700)

        font.set_variation_by_axes.assert_called_once_with([700, 0])

    def test_single_axis_font_still_works(self) -> None:
        """A v2-style single `wght` axis gets exactly one value."""
        from unittest.mock import MagicMock

        import core.images

        font = MagicMock()
        font.get_variation_axes.return_value = [{"name": b"Weight", "minimum": 100, "default": 400, "maximum": 900}]

        core.images._set_variable_weight(font, 300)

        font.set_variation_by_axes.assert_called_once_with([300])

    def test_non_variable_font_is_left_alone(self) -> None:
        """Static fonts raise on the axes query; that must not propagate."""
        from unittest.mock import MagicMock

        import core.images

        font = MagicMock()
        font.get_variation_axes.side_effect = OSError("not a variable font")

        core.images._set_variable_weight(font, 700)

        font.set_variation_by_axes.assert_not_called()


class TestTextShaping:
    """Tests for libraqm text shaping detection and the feature-drawing helper."""

    @pytest.fixture(autouse=True)
    def reset_warn_flag(self):
        """Reset the once-per-process warning latch so each test can observe it."""
        import core.images

        core.images._SHAPING_WARNED = False
        yield
        core.images._SHAPING_WARNED = False

    def test_environment_has_text_shaping(self) -> None:
        """The rendering environment must have libraqm.

        Without it every OG card silently loses MonoLisa's italic `ss01`
        swashes and all kerning — exactly the production regression this
        module guards against. A red test here means the Pillow wheel (or the
        container image) lost libraqm, not that the test is wrong.
        """
        from core.images import has_text_shaping

        assert has_text_shaping(), "Pillow has no libraqm support — OG images would render unkerned"

    def test_draws_with_features_when_shaping_available(self) -> None:
        """Should pass the requested OpenType features through to Pillow."""
        from unittest.mock import MagicMock, patch

        import core.images

        draw = MagicMock()
        with patch("core.images.has_text_shaping", return_value=True):
            core.images._draw_text_with_features(
                draw, (0, 0), "— any library.", font=None, fill="#000000", features=["ss01"]
            )

        assert draw.text.call_args.kwargs["features"] == ["ss01"]

    def test_warns_once_when_shaping_unavailable(self, caplog) -> None:
        """Should fall back to plain text AND log the degradation exactly once."""
        import logging
        from unittest.mock import MagicMock, patch

        import core.images

        draw = MagicMock()
        with patch("core.images.has_text_shaping", return_value=False), caplog.at_level(logging.WARNING):
            core.images._draw_text_with_features(
                draw, (0, 0), "— any library.", font=None, fill="#000000", features=["ss01"]
            )
            core.images._draw_text_with_features(
                draw, (0, 40), "— any library.", font=None, fill="#000000", features=["ss01"]
            )

        # Features dropped, text still drawn
        assert "features" not in draw.text.call_args.kwargs
        assert draw.text.call_count == 2
        # Warned once, not per text run
        warnings = [r for r in caplog.records if "libraqm" in r.getMessage()]
        assert len(warnings) == 1

    def test_warns_when_font_lacks_feature(self, caplog) -> None:
        """Should fall back and log when Pillow rejects the feature for this font."""
        import logging
        from unittest.mock import MagicMock, patch

        import core.images

        draw = MagicMock()
        draw.text.side_effect = [KeyError("unsupported"), None]
        with patch("core.images.has_text_shaping", return_value=True), caplog.at_level(logging.WARNING):
            core.images._draw_text_with_features(
                draw, (0, 0), "— any library.", font=None, fill="#000000", features=["ss01"]
            )

        assert draw.text.call_count == 2  # feature attempt + plain fallback
        assert any("not applied" in r.getMessage() for r in caplog.records)

    def test_no_features_draws_plain_text(self) -> None:
        """Should not touch the features kwarg when no features are requested."""
        from unittest.mock import MagicMock

        import core.images

        draw = MagicMock()
        core.images._draw_text_with_features(draw, (0, 0), "plain", font=None, fill="#000000")

        assert "features" not in draw.text.call_args.kwargs

    def test_home_og_image_renders_swashes(self) -> None:
        """The home card must differ with and without `ss01` — proof the swashes land.

        Guards the production regression directly: when the feature is dropped
        the card still renders, so only a pixel comparison catches it. Skipped
        where MonoLisa is not cached locally (no GCS access): the DejaVu
        fallback has no `ss01`, so both renders would legitimately match.
        """
        from io import BytesIO
        from unittest.mock import patch

        from PIL import ImageChops

        from core.images import FONT_CACHE_DIR, _is_cached_font, create_home_og_image

        # `_is_cached_font`, not `exists()`: a 0-byte leftover of an interrupted
        # download would pass the skip and then fail the pixel comparison.
        if not _is_cached_font(FONT_CACHE_DIR / "MonoLisaCodeItalic.ttf"):
            pytest.skip("MonoLisa italic not cached locally — swash rendering cannot be verified")

        with_features = create_home_og_image(theme="light")
        with patch("core.images.has_text_shaping", return_value=False):
            without_features = create_home_og_image(theme="light")

        assert isinstance(with_features, bytes)
        assert isinstance(without_features, bytes)

        # Compare pixels, not encoded bytes: a PNG encoder change would make a
        # byte comparison pass while the swashes are gone.
        swashed = Image.open(BytesIO(with_features)).convert("RGB")
        plain = Image.open(BytesIO(without_features)).convert("RGB")
        diff_box = ImageChops.difference(swashed, plain).getbbox()

        assert diff_box is not None, "`ss01` changed no pixel — the swashes are not being applied"
        # The tagline is the only line drawn with features, so the diff must sit
        # in the headline block and nowhere else (eyebrow row ends at y≈100).
        assert diff_box[1] > 100, f"unexpected diff outside the tagline block: {diff_box}"


class TestBrandingCLI:
    """Tests for branding CLI commands."""

    @pytest.fixture(autouse=True)
    def clean_module_cache(self):
        """Remove core.images from sys.modules to avoid runpy warning."""
        import sys

        sys.modules.pop("core.images", None)
        yield
        sys.modules.pop("core.images", None)

    @pytest.fixture
    def sample_plot_image(self, tmp_path: Path) -> Path:
        """Create a sample plot image."""
        img_path = tmp_path / "plot.png"
        img = Image.new("RGB", (800, 600), color=(100, 150, 200))
        img.save(img_path)
        return img_path

    def test_cli_brand_command(self, sample_plot_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should run brand command from CLI."""
        import sys

        output_path = tmp_path / "branded.png"

        monkeypatch.setattr(
            sys, "argv", ["images", "brand", str(sample_plot_image), str(output_path), "test-spec", "matplotlib"]
        )

        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass

        assert output_path.exists()
        captured = capsys.readouterr()
        assert "1200x630" in captured.out

    def test_cli_collage_command(self, sample_plot_image: Path, tmp_path: Path, monkeypatch, capsys) -> None:
        """Should run collage command from CLI."""
        import sys

        output_path = tmp_path / "collage.png"

        monkeypatch.setattr(sys, "argv", ["images", "collage", str(output_path), str(sample_plot_image)])

        import runpy

        try:
            runpy.run_module("core.images", run_name="__main__", alter_sys=True)
        except SystemExit:
            pass

        assert output_path.exists()
        captured = capsys.readouterr()
        assert "Collage" in captured.out
