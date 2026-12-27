"""Bounded byte-only image decoding; call only inside a resource-limited child."""

import warnings
from contextlib import contextmanager
from io import BytesIO
from threading import RLock

from app.core.errors import Problem

MAX_BYTES = 6 * 1024**2
MAX_PIXELS = 8_000_000
MAX_TOTAL_PIXELS = 12_000_000
MAX_FRAMES = 8
FORMATS = {"PNG", "JPEG", "TIFF", "WEBP"}
MODES = {"1", "L", "LA", "P", "RGB", "RGBA", "CMYK"}
UINT16_MODES = {"I;16", "I;16L", "I;16B"}
_CODEC_LOCK = RLock()


@contextmanager
def _tiff16_mapping():
    """Narrow compatibility entry for the approved Pillow13 in the private child.

    Its table has little-endian WhiteIsZero and big-endian BlackIsZero, but no
    big-endian WhiteIsZero. Both use the existing unsigned16 raw decoder; this
    module handles photometric inversion explicitly after decoding. The entry is
    process-local, locked, and restored in finally; installed packages and input
    headers are never rewritten. Production calls belong in the private child.
    """
    from PIL import TiffImagePlugin, __version__

    key = (b"MM", 0, (1,), 1, (16,), ())
    white_le = (b"II", 0, (1,), 1, (16,), ())
    black_be = (b"MM", 1, (1,), 1, (16,), ())
    table = TiffImagePlugin.OPEN_INFO
    value = ("I;16B", "I;16B")
    with _CODEC_LOCK:
        added = (
            __version__ == "13.0.0"
            and key not in table
            and table.get(white_le) == ("I;16", "I;16")
            and table.get(black_be) == value
        )
        if added:
            table[key] = value
        try:
            yield
        finally:
            if added and table.get(key) == value:
                del table[key]


def _uint16_metadata(image):
    if image.mode not in UINT16_MODES:
        return None
    photometric = 1
    if image.format == "TIFF":
        tags = image.tag_v2

        def scalar(key, default):
            value = tags.get(key, default)
            if isinstance(value, tuple):
                if len(value) != 1:
                    raise Problem(422, "unsupported_image_mode")
                value = value[0]
            return value

        photometric = scalar(262, None)
        if (
            scalar(258, 0) != 16
            or scalar(277, 1) != 1
            or scalar(339, 1) != 1
            or photometric not in {0, 1}
            or any(key in tags for key in (280, 281, 290, 291, 301, 340, 341))
        ):
            raise Problem(422, "unsupported_image_mode")
    elif image.format != "PNG":
        raise Problem(422, "unsupported_image_mode")
    return {
        "profile": "uint16-full-range-v1",
        "source_mode": image.mode,
        "photometric": "white-is-zero" if photometric == 0 else "black-is-zero",
    }


def _uint16_rgb(image, metadata):
    import numpy as np
    from PIL import Image

    values = np.asarray(image)
    if values.dtype.kind != "u" or values.dtype.itemsize != 2 or values.ndim != 2:
        raise Problem(422, "unsupported_image_mode")
    values = values.astype(np.uint32)
    if metadata["photometric"] == "white-is-zero":
        np.subtract(65535, values, out=values)
    # Fixed full-range mapping, rounded to nearest. No clipping to the low byte,
    # image-dependent contrast stretch, or guessed interpretation of signed data.
    values += 128
    values //= 257
    with Image.fromarray(values.astype(np.uint8)) as gray:
        return gray.convert("RGB")


def preview(raw, frame):
    import base64

    from PIL import Image

    if not 1 <= frame <= MAX_FRAMES:
        raise Problem(422, "invalid_image_frame")
    frames = decode(raw)
    if frame > len(frames):
        raise Problem(404, "image_frame_not_found")
    item = frames[frame - 1]
    with Image.fromarray(item["pixels"][:, :, ::-1]) as image:
        image.thumbnail((1600, 1600))
        output = BytesIO()
        image.save(output, format="PNG")
    data = output.getvalue()
    if len(data) > MAX_BYTES:
        raise Problem(413, "image_preview_limit")
    return {
        "content_base64": base64.b64encode(data).decode("ascii"),
        "width": item["width"],
        "height": item["height"],
        "frame": frame,
        "media_type": "image/png",
    }


def decode(raw):
    if not isinstance(raw, bytes):
        raise Problem(422, "image_bytes_required")
    if not raw or len(raw) > MAX_BYTES:
        raise Problem(413, "image_size_limit")
    import numpy as np
    from PIL import Image, ImageOps, UnidentifiedImageError

    def bounds(image):
        if image.mode not in MODES | UINT16_MODES:
            raise Problem(422, "unsupported_image_mode")
        _uint16_metadata(image)
        w, h = image.size
        if w < 1 or h < 1 or w * h > MAX_PIXELS or max(w, h) > 16000:
            raise Problem(413, "image_pixel_limit")
        return w * h

    try:
        with warnings.catch_warnings(), _tiff16_mapping():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as image:
                if image.format not in FORMATS:
                    raise Problem(415, "unsupported_image_format")
                bounds(image)
                image.verify()
            frames = []
            total = 0
            with Image.open(BytesIO(raw)) as image:
                count = getattr(image, "n_frames", 1)
                if count > MAX_FRAMES:
                    raise Problem(413, "image_frame_limit")
                # Preflight every frame before constructing pixel arrays.
                for index in range(count):
                    image.seek(index)
                    total += bounds(image)
                    if total > MAX_TOTAL_PIXELS:
                        raise Problem(413, "image_total_pixel_limit")
                for index in range(count):
                    image.seek(index)
                    orientation = int(image.getexif().get(274, 1))
                    normalization = _uint16_metadata(image)
                    with ImageOps.exif_transpose(image) as oriented:
                        if normalization is not None:
                            rgb = _uint16_rgb(oriented, normalization)
                        elif (
                            oriented.mode in {"RGBA", "LA"}
                            or "transparency" in oriented.info
                        ):
                            rgba = oriented.convert("RGBA")
                            background = Image.new("RGBA", rgba.size, "white")
                            try:
                                composited = Image.alpha_composite(background, rgba)
                                try:
                                    rgb = composited.convert("RGB")
                                finally:
                                    composited.close()
                            finally:
                                rgba.close()
                                background.close()
                        else:
                            rgb = oriented.convert("RGB")
                        try:
                            array = np.asarray(rgb, dtype=np.uint8)[:, :, ::-1].copy()
                        finally:
                            rgb.close()
                    frames.append(
                        {
                            "frame": index + 1,
                            "width": int(array.shape[1]),
                            "height": int(array.shape[0]),
                            "original_orientation": orientation,
                            "coordinate_space": "exif_oriented_pixels",
                            "alpha_background": "white",
                            "pixels": array,
                        }
                    )
                    if normalization is not None:
                        frames[-1]["pixel_normalization"] = normalization
            return frames
    except Problem:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise Problem(413, "image_pixel_limit") from None
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, EOFError):
        raise Problem(422, "invalid_image") from None
