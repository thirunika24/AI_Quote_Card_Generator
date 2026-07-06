"""Image export utilities for quote card images."""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image

from config import (
    DEFAULT_EXPORT_FORMAT,
    DEFAULT_OUTPUT_FILENAME,
    OUTPUTS_DIR,
    SUPPORTED_EXPORT_FORMATS,
)


class ImageExporter:
    """Exports PIL images to supported file formats.

    This class is responsible only for image export. It does not render text,
    run Stable Diffusion, or create any user interface.
    """

    _SAFE_FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]*$")
    _JPEG_FORMATS = {"JPG", "JPEG"}

    def __init__(
        self,
        output_dir: Path = OUTPUTS_DIR,
        jpeg_quality: int = 95,
    ) -> None:
        """Initialize the image exporter.

        Args:
            output_dir: Directory where exported images are written.
            jpeg_quality: JPEG quality from 1 to 100.

        Raises:
            ValueError: If the output directory or JPEG quality is invalid.
            PermissionError: If the output directory cannot be created.
        """

        self.output_dir = self._validate_output_dir(output_dir)
        self.jpeg_quality = self._validate_jpeg_quality(jpeg_quality)

    def export_png(
        self,
        image: Image.Image,
        filename: str = DEFAULT_OUTPUT_FILENAME,
    ) -> Path:
        """Export an image as PNG.

        Args:
            image: PIL Image object to export.
            filename: Output file name with or without extension.

        Returns:
            Full path to the exported PNG image.

        Raises:
            ValueError: If the image or filename is invalid.
            PermissionError: If the image cannot be written due to permissions.
            RuntimeError: If an unexpected export error occurs.
        """

        return self.export_image(
            image=image,
            filename=filename,
            export_format="PNG",
        )

    def export_jpg(
        self,
        image: Image.Image,
        filename: str = DEFAULT_OUTPUT_FILENAME,
        *,
        quality: int | None = None,
    ) -> Path:
        """Export an image as JPG.

        Args:
            image: PIL Image object to export.
            filename: Output file name with or without extension.
            quality: Optional JPEG quality override from 1 to 100.

        Returns:
            Full path to the exported JPG image.

        Raises:
            ValueError: If the image, filename, format, or quality is invalid.
            PermissionError: If the image cannot be written due to permissions.
            RuntimeError: If an unexpected export error occurs.
        """

        return self.export_image(
            image=image,
            filename=filename,
            export_format="JPG",
            quality=quality,
        )

    def export_image(
        self,
        image: Image.Image,
        filename: str = DEFAULT_OUTPUT_FILENAME,
        export_format: str = DEFAULT_EXPORT_FORMAT,
        *,
        quality: int | None = None,
    ) -> Path:
        """Export an image using a supported format.

        Args:
            image: PIL Image object to export.
            filename: Output file name with or without extension.
            export_format: Export format: PNG, JPG, or JPEG.
            quality: Optional JPEG quality override from 1 to 100.

        Returns:
            Full path to the exported image.

        Raises:
            ValueError: If the image, filename, format, or quality is invalid.
            PermissionError: If the image cannot be written due to permissions.
            RuntimeError: If an unexpected export error occurs.
        """

        self._validate_image(image)
        normalized_format = self._validate_export_format(export_format)
        output_path = self._build_output_path(filename, normalized_format)

        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            if normalized_format in self._JPEG_FORMATS:
                image_to_save = self._prepare_image_for_jpeg(image)
                image_to_save.save(
                    output_path,
                    format="JPEG",
                    quality=self._validate_jpeg_quality(
                        quality if quality is not None else self.jpeg_quality
                    ),
                    optimize=True,
                )
            else:
                image.save(output_path, format="PNG", optimize=True)
        except PermissionError as error:
            raise PermissionError(
                f"Permission denied while exporting image to '{output_path}'."
            ) from error
        except OSError as error:
            raise RuntimeError(
                f"Failed to export image to '{output_path}': {error}"
            ) from error
        except Exception as error:
            raise RuntimeError(
                f"Unexpected error while exporting image to '{output_path}'."
            ) from error

        return output_path.resolve()

    @classmethod
    def supported_formats(cls) -> tuple[str, ...]:
        """Return the supported export formats.

        Returns:
            Supported export format names.
        """

        return SUPPORTED_EXPORT_FORMATS

    def _build_output_path(self, filename: str, export_format: str) -> Path:
        """Build a validated output path for the requested format."""

        safe_filename = self._validate_filename(filename)
        requested_path = Path(safe_filename)
        extension = self._extension_for_format(export_format)

        output_filename = requested_path.with_suffix(extension).name
        return self.output_dir / output_filename

    @staticmethod
    def _validate_image(image: Image.Image) -> None:
        """Validate the image object before export."""

        if image is None:
            raise ValueError("Image is required for export.")

        if not isinstance(image, Image.Image):
            raise ValueError("Image must be a PIL Image object.")

    @classmethod
    def _validate_export_format(cls, export_format: str) -> str:
        """Validate and normalize an export format."""

        if not isinstance(export_format, str) or not export_format.strip():
            raise ValueError("Export format cannot be empty.")

        normalized_format = export_format.strip().upper()
        if normalized_format not in SUPPORTED_EXPORT_FORMATS:
            supported = ", ".join(SUPPORTED_EXPORT_FORMATS)
            raise ValueError(
                f"Unsupported export format '{export_format}'. "
                f"Supported formats: {supported}."
            )

        return normalized_format

    @classmethod
    def _validate_filename(cls, filename: str) -> str:
        """Validate a safe output filename."""

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Output filename cannot be empty.")

        normalized_filename = filename.strip()
        path = Path(normalized_filename)
        if path.name != normalized_filename:
            raise ValueError("Output filename must not include a directory path.")

        if normalized_filename in {".", ".."}:
            raise ValueError("Output filename is invalid.")

        if not cls._SAFE_FILENAME_PATTERN.fullmatch(normalized_filename):
            raise ValueError(
                "Output filename may contain only letters, numbers, spaces, "
                "periods, underscores, and hyphens."
            )

        if Path(normalized_filename).stem.strip(". ") == "":
            raise ValueError("Output filename must include a valid name.")

        return normalized_filename

    @staticmethod
    def _validate_output_dir(output_dir: Path) -> Path:
        """Validate and create the output directory."""

        if output_dir is None:
            raise ValueError("Output directory cannot be empty.")

        path = Path(output_dir)
        if path.exists() and not path.is_dir():
            raise ValueError(f"Output path is not a directory: '{path}'.")

        try:
            path.mkdir(parents=True, exist_ok=True)
        except PermissionError as error:
            raise PermissionError(
                f"Permission denied while creating output directory '{path}'."
            ) from error
        except OSError as error:
            raise ValueError(
                f"Invalid output directory '{path}': {error}"
            ) from error

        return path

    @staticmethod
    def _validate_jpeg_quality(quality: int) -> int:
        """Validate JPEG quality."""

        if not isinstance(quality, int):
            raise ValueError("JPEG quality must be an integer.")

        if not 1 <= quality <= 100:
            raise ValueError("JPEG quality must be between 1 and 100.")

        return quality

    @classmethod
    def _extension_for_format(cls, export_format: str) -> str:
        """Return the file extension for a validated export format."""

        if export_format in cls._JPEG_FORMATS:
            return ".jpg"

        return ".png"

    @staticmethod
    def _prepare_image_for_jpeg(image: Image.Image) -> Image.Image:
        """Return an RGB image compatible with JPEG export."""

        if image.mode == "RGB":
            return image

        if image.mode in {"RGBA", "LA"}:
            background = Image.new("RGB", image.size, (255, 255, 255))
            alpha_channel = image.getchannel("A")
            background.paste(image.convert("RGB"), mask=alpha_channel)
            return background

        return image.convert("RGB")
