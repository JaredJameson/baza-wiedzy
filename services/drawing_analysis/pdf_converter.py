"""
PDF to Image Conversion Service.

Converts PDF technical drawings to high-quality PNG images with adaptive DPI
based on detected paper format (A0-A4).

Ported from GRAFORM_OCR project.
"""

import logging
from pathlib import Path
from typing import List, Tuple, Optional
from dataclasses import dataclass

from pdf2image import convert_from_path
from PIL import Image

from argus.config import settings

logger = logging.getLogger(__name__)

# Increase PIL limit for large format drawings (A0/A1)
# A0 at 200 DPI is ~15000x10000 = 150M pixels
# Default limit is ~178M pixels, we need ~300M for A0 at 250 DPI
Image.MAX_IMAGE_PIXELS = 350_000_000  # 350 megapixels


@dataclass
class ConversionResult:
    """Result of PDF to image conversion."""
    image_paths: List[Path]
    detected_format: str
    dpi_used: int
    page_count: int
    total_size_bytes: int


class PDFConverter:
    """
    Convert PDF files to images with adaptive DPI based on detected format.

    DPI settings:
    - A4/A3: 600 DPI (high detail for smaller formats)
    - A2: 400 DPI (balanced)
    - A1/A0: 300 DPI (manageable file size for large formats)
    """

    # DPI settings by format
    # Balanced for quality vs. file size and API limits
    DPI_HIGH = 400      # A4, A3 - smaller format, more detail possible
    DPI_MEDIUM = 300    # A2 - balanced
    DPI_LOW = 200       # A1 - reduced for manageability
    DPI_XLARGE = 150    # A0 - large format, sufficient for OCR

    # Format detection thresholds (pixels at detection DPI 150)
    FORMAT_THRESHOLDS = {
        "A4": 5000,
        "A3": 7000,
        "A2": 10000,
        "A1": 14000,
        # Anything larger is A0
    }

    def __init__(self):
        """Initialize PDF converter."""
        self.upload_dir = Path(settings.upload_dir)

    def detect_format(self, image: Image.Image) -> str:
        """
        Detect paper format based on image dimensions.

        A-series formats have aspect ratio ~1.414 (sqrt(2)).
        Classification based on longer dimension.

        Args:
            image: PIL Image from first page

        Returns:
            Format string: "A4", "A3", "A2", "A1", or "A0"
        """
        width, height = image.size
        longer = max(width, height)
        shorter = min(width, height)

        aspect_ratio = longer / shorter if shorter > 0 else 1

        # A-series should be ~1.414
        if abs(aspect_ratio - 1.414) > 0.3:
            logger.warning(f"Non-standard aspect ratio: {aspect_ratio:.2f}")

        # Classify based on longer dimension
        if longer < self.FORMAT_THRESHOLDS["A4"]:
            return "A4"
        elif longer < self.FORMAT_THRESHOLDS["A3"]:
            return "A3"
        elif longer < self.FORMAT_THRESHOLDS["A2"]:
            return "A2"
        elif longer < self.FORMAT_THRESHOLDS["A1"]:
            return "A1"
        else:
            return "A0"

    def get_dpi_for_format(self, format: str) -> int:
        """
        Get appropriate DPI for paper format.

        Args:
            format: Paper format (A0-A4)

        Returns:
            DPI value
        """
        if format in ("A4", "A3"):
            return self.DPI_HIGH
        elif format == "A2":
            return self.DPI_MEDIUM
        elif format == "A1":
            return self.DPI_LOW
        else:  # A0
            return self.DPI_XLARGE

    async def convert_pdf(
        self,
        pdf_path: Path,
        output_dir: Path,
        custom_dpi: Optional[int] = None,
        force_format: Optional[str] = None
    ) -> ConversionResult:
        """
        Convert PDF to PNG images with adaptive DPI.

        Args:
            pdf_path: Path to PDF file
            output_dir: Directory to save PNG images
            custom_dpi: Override automatic DPI selection
            force_format: Override format detection

        Returns:
            ConversionResult with paths, format, and metadata

        Raises:
            FileNotFoundError: If PDF doesn't exist
            ValueError: If PDF conversion fails
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        output_dir.mkdir(parents=True, exist_ok=True)

        # Detect format from first page at low DPI
        detected_format = force_format
        if not detected_format and not custom_dpi:
            logger.info("Detecting paper format from first page...")
            try:
                sample_images = convert_from_path(
                    pdf_path,
                    dpi=150,  # Low DPI for detection
                    first_page=1,
                    last_page=1
                )
                if sample_images:
                    detected_format = self.detect_format(sample_images[0])
                    logger.info(f"Detected format: {detected_format}")
            except Exception as e:
                logger.warning(f"Format detection failed: {e}, using A3 default")
                detected_format = "A3"

        detected_format = detected_format or "A3"

        # Determine DPI
        if custom_dpi:
            dpi = custom_dpi
            logger.info(f"Using custom DPI: {dpi}")
        else:
            dpi = self.get_dpi_for_format(detected_format)
            logger.info(f"Using {dpi} DPI for {detected_format} format")

        # Convert all pages
        logger.info(f"Converting PDF to images at {dpi} DPI...")
        try:
            images = convert_from_path(pdf_path, dpi=dpi)
        except Exception as e:
            raise ValueError(f"PDF conversion failed: {e}")

        # Save images
        image_paths = []
        total_size = 0

        for i, image in enumerate(images, 1):
            image_path = output_dir / f"page_{i:03d}.png"
            image.save(image_path, "PNG", optimize=True)
            image_paths.append(image_path)
            total_size += image_path.stat().st_size
            logger.info(f"Saved page {i}/{len(images)}: {image_path.name}")

        logger.info(
            f"Converted {len(images)} pages, "
            f"total size: {total_size / (1024*1024):.1f} MB"
        )

        return ConversionResult(
            image_paths=image_paths,
            detected_format=detected_format,
            dpi_used=dpi,
            page_count=len(images),
            total_size_bytes=total_size
        )

    async def get_page_image(
        self,
        pdf_path: Path,
        page_number: int,
        output_path: Path,
        dpi: int = 300
    ) -> Path:
        """
        Convert single page from PDF.

        Args:
            pdf_path: Path to PDF file
            page_number: Page to convert (1-indexed)
            output_path: Where to save PNG
            dpi: Resolution

        Returns:
            Path to saved image
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        images = convert_from_path(
            pdf_path,
            dpi=dpi,
            first_page=page_number,
            last_page=page_number
        )

        if not images:
            raise ValueError(f"Could not convert page {page_number}")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        images[0].save(output_path, "PNG", optimize=True)

        return output_path


# Singleton instance
_pdf_converter: Optional[PDFConverter] = None


def get_pdf_converter() -> PDFConverter:
    """Get singleton PDF converter instance."""
    global _pdf_converter
    if _pdf_converter is None:
        _pdf_converter = PDFConverter()
    return _pdf_converter
