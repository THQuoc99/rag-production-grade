"""Small original documents generated locally, containing no third-party content."""

from io import BytesIO


def picture_docx(image_bytes, before="Native-before", after="Native-after"):
    from docx import Document
    from docx.shared import Inches

    document = Document()
    paragraph = document.add_paragraph(before)
    paragraph.add_run().add_picture(BytesIO(image_bytes), width=Inches(6))
    paragraph.add_run(after)
    target = BytesIO()
    document.save(target)
    return target.getvalue()


def uint16_image(
    image_bytes, format="PNG", frames=1, big_endian=False, white_zero=False
):
    """Original fixture, exact 8-bit gray samples expanded to unsigned 16-bit."""
    import numpy as np
    from PIL import Image, TiffImagePlugin

    with Image.open(BytesIO(image_bytes)) as source, source.convert("L") as gray:
        pixels = np.asarray(gray).astype(np.uint16) * 257
    if white_zero:
        pixels = 65535 - pixels
    pixels = pixels.astype(">u2" if big_endian else "<u2")
    pictures = [Image.fromarray(pixels) for _ in range(frames)]
    try:
        options = {}
        if format == "TIFF":
            tags = TiffImagePlugin.ImageFileDirectory_v2()
            tags[262] = 0 if white_zero else 1
            options = {
                "tiffinfo": tags,
                "compression": "raw" if big_endian else "tiff_adobe_deflate",
            }
        with BytesIO() as output:
            pictures[0].save(
                output,
                format=format,
                save_all=frames > 1,
                append_images=pictures[1:],
                **options,
            )
            return output.getvalue()
    finally:
        for image in pictures:
            image.close()


def invisible_text_pdf(image_bytes=None, mode=3, nested=False, visibility=None):
    """Text extracts as a canary but never paints; optional visible image below."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (
        ArrayObject,
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
    )

    raw = (
        image_pdf(image_bytes, "HIDDEN-CANARY-999")
        if image_bytes is not None
        else pdf(["HIDDEN-CANARY-999"])
    )
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(raw)))
    page = writer.pages[0]
    prefix = f"q BT {mode} Tr /F1".encode("ascii")
    suffix = b"ET Q"
    if visibility == "alpha":
        from pypdf.generic import FloatObject

        state = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/ExtGState"),
                NameObject("/ca"): FloatObject(0),
                NameObject("/CA"): FloatObject(0),
            }
        )
        page["/Resources"][NameObject("/ExtGState")] = DictionaryObject(
            {NameObject("/Fade"): writer._add_object(state)}
        )
        prefix = b"q /Fade gs BT /F1"
    elif visibility == "white":
        prefix = b"q 1 1 1 rg BT /F1"
    elif visibility == "nearwhite":
        prefix = b"q 0.999 0.999 0.999 rg BT /F1"
    elif visibility == "optional":
        from pypdf.generic import TextStringObject

        group = writer._add_object(
            DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/OCG"),
                    NameObject("/Name"): TextStringObject("Synthetic hidden layer"),
                }
            )
        )
        page["/Resources"][NameObject("/Properties")] = DictionaryObject(
            {NameObject("/Hidden"): group}
        )
        writer._root_object[NameObject("/OCProperties")] = DictionaryObject(
            {
                NameObject("/OCGs"): ArrayObject([group]),
                NameObject("/D"): DictionaryObject(
                    {
                        NameObject("/BaseState"): NameObject("/ON"),
                        NameObject("/OFF"): ArrayObject([group]),
                    }
                ),
            }
        )
        prefix = b"q /OC /Hidden BDC BT /F1"
        suffix = b"ET EMC Q"
    elif visibility == "occlusion":
        # Ordinary visible text is painted first, then covered by opaque white
        # paint. Text extraction still returns the canary; rendering must not.
        prefix = b"q BT /F1"
        suffix = b"ET Q q 1 g 0 700 612 92 re f Q"
    elif visibility == "image_occlusion":
        # A white raster is painted over the ordinary text after its show op.
        cover = DecodedStreamObject()
        cover.set_data(b"\xff")
        cover.update(
            {
                NameObject("/Type"): NameObject("/XObject"),
                NameObject("/Subtype"): NameObject("/Image"),
                NameObject("/Width"): NumberObject(1),
                NameObject("/Height"): NumberObject(1),
                NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                NameObject("/BitsPerComponent"): NumberObject(8),
            }
        )
        xobjects = page["/Resources"].get("/XObject", DictionaryObject())
        xobjects[NameObject("/Occlude")] = writer._add_object(cover)
        page["/Resources"][NameObject("/XObject")] = xobjects
        prefix = b"q BT /F1"
        suffix = b"ET Q q 612 0 0 92 0 700 cm /Occlude Do Q"
    elif visibility is not None:
        raise ValueError("unknown synthetic visibility")
    stream = DecodedStreamObject()
    stream.set_data(
        page.get_contents()
        .get_data()
        .replace(b"BT /F1", prefix)
        .replace(b"ET", suffix, 1)
    )
    if nested:
        stream.update(
            {
                NameObject("/Type"): NameObject("/XObject"),
                NameObject("/Subtype"): NameObject("/Form"),
                NameObject("/BBox"): ArrayObject(
                    [NumberObject(n) for n in (0, 0, 612, 792)]
                ),
                NameObject("/Resources"): page["/Resources"],
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {
                NameObject("/XObject"): DictionaryObject(
                    {NameObject("/Fm0"): writer._add_object(stream)}
                )
            }
        )
        stream = DecodedStreamObject()
        stream.set_data(b"q /Fm0 Do Q")
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def image_pdf(image_bytes, native_text="", rotation=0):
    """Original raster image painted below independent native text, no external URLs."""
    from PIL import Image
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import (
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
    )

    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(pdf([native_text]))))
    page = writer.pages[0]
    with Image.open(BytesIO(image_bytes)) as source:
        image = source.convert("RGB")
        obj = DecodedStreamObject()
        obj.set_data(image.tobytes())
        obj.update(
            {
                NameObject("/Type"): NameObject("/XObject"),
                NameObject("/Subtype"): NameObject("/Image"),
                NameObject("/Width"): NumberObject(image.width),
                NameObject("/Height"): NumberObject(image.height),
                NameObject("/ColorSpace"): NameObject("/DeviceRGB"),
                NameObject("/BitsPerComponent"): NumberObject(8),
            }
        )
        image.close()
    page["/Resources"][NameObject("/XObject")] = DictionaryObject(
        {NameObject("/Im0"): writer._add_object(obj)}
    )
    old = page.get_contents()
    content = old.get_data() if old is not None else b""
    stream = DecodedStreamObject()
    stream.set_data(content + b"\nq 575 0 0 90 20 400 cm /Im0 Do Q")
    page[NameObject("/Contents")] = writer._add_object(stream)
    if rotation:
        page.rotate(rotation)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def cropped_pdf(text, top, resize_media=False, image_bytes=None):
    """Native PDF text above a synthetic visible crop boundary, with optional pixels."""
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter()
    source = image_pdf(image_bytes, text) if image_bytes is not None else pdf([text])
    writer.append(PdfReader(BytesIO(source)))
    writer.pages[0].cropbox.upper_right = (612, top)
    if resize_media:
        writer.pages[0].mediabox.upper_right = (612, top)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def duplicate_text_pdf(text):
    """Paint the same native text twice at the same page coordinates."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(pdf([text]))))
    page = writer.pages[0]
    content = page.get_contents().get_data()
    stream = DecodedStreamObject()
    stream.set_data(content + b"\n" + content)
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def clipped_text_pdf(text, image_bytes=None):
    """Extractable clipped text, optionally followed by an unclipped image."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    writer = PdfWriter()
    source = image_pdf(image_bytes, text) if image_bytes is not None else pdf([text])
    writer.append(PdfReader(BytesIO(source)))
    page = writer.pages[0]
    stream = DecodedStreamObject()
    content = page.get_contents().get_data()
    if image_bytes is None:
        stream.set_data(b"q 0 0 1 1 re W n\n" + content + b"\nQ")
    else:
        marker = b"\nq 575 0 0 90 20 400 cm /Im0 Do Q"
        native, separator, painted = content.partition(marker)
        if not separator:
            raise ValueError("synthetic image marker missing")
        stream.set_data(b"q 0 0 1 1 re W n\n" + native + b"\nQ" + separator + painted)
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def edge_spill_pdf(text, image_bytes=None):
    """Text begins inside the page but extends beyond its visible right edge."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    source = image_pdf(image_bytes, text) if image_bytes is not None else pdf([text])
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(source)))
    page = writer.pages[0]
    content = page.get_contents().get_data()
    marker = b"\nq 575 0 0 90 20 400 cm /Im0 Do Q"
    if image_bytes is None:
        native, separator, painted = content, b"", b""
    else:
        native, separator, painted = content.partition(marker)
        if not separator:
            raise ValueError("synthetic image marker missing")
    stream = DecodedStreamObject()
    stream.set_data(b"q 1 0 0 1 520 0 cm\n" + native + b"\nQ" + separator + painted)
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def pdf(pages, images=(), encrypted=False):
    from pypdf import PdfWriter
    from pypdf.generic import (
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
    )

    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for n, text in enumerate(pages, 1):
        page = writer.add_blank_page(width=612, height=792)
        resources = DictionaryObject(
            {
                NameObject("/Font"): DictionaryObject(
                    {NameObject("/F1"): writer._add_object(font)}
                )
            }
        )
        page[NameObject("/Resources")] = resources
        commands = []
        if text:
            commands = ["BT /F1 12 Tf 50 750 Td"]
            for index, line in enumerate(text.split("\n")):
                if index:
                    commands.append("0 -18 Td")
                escaped = (
                    line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
                )
                commands.append("(" + escaped + ") Tj")
            commands.append("ET")
        if n in images:
            image = DecodedStreamObject()
            image.set_data(b"\x80")
            image.update(
                {
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Image"),
                    NameObject("/Width"): NumberObject(1),
                    NameObject("/Height"): NumberObject(1),
                    NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                    NameObject("/BitsPerComponent"): NumberObject(8),
                }
            )
            resources[NameObject("/XObject")] = DictionaryObject(
                {NameObject("/Im0"): writer._add_object(image)}
            )
            commands.append("q 100 0 0 100 0 0 cm /Im0 Do Q")
        if commands:
            stream = DecodedStreamObject()
            stream.set_data("\n".join(commands).encode("ascii"))
            page[NameObject("/Contents")] = writer._add_object(stream)
    if encrypted:
        writer.encrypt("fixture-password")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def docx_table():
    from docx import Document

    document = Document()
    document.add_heading("Kich thuoc", 1)
    table = document.add_table(rows=1, cols=3)
    from docx.oxml import OxmlElement

    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for cell, value in zip(table.rows[0].cells, ["Ma", "Co", "Rong (cm)"]):
        cell.text = value
    for values in [["MX-17", "L", "50"], ["MX-71", "L", "54"]]:
        for cell, value in zip(table.add_row().cells, values):
            cell.text = value
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def pdf_table():
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {NameObject("/F1"): writer._add_object(font)}
            )
        }
    )
    commands = []
    for row, values in enumerate(
        [["Ma", "Co", "Rong (cm)"], ["MX-17", "L", "50"], ["MX-71", "L", "54"]]
    ):
        for x, value in zip([50, 180, 280], values):
            value = value.replace("(", "\\(").replace(")", "\\)")
            commands.append(f"BT /F1 12 Tf 1 0 0 1 {x} {750-row*20} Tm ({value}) Tj ET")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands).encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
