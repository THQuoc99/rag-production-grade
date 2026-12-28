"""Versioned native extraction contract. Machine output is never an approval record."""

import hashlib
from itertools import pairwise
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.types import Slug
from app.ingest.document_formats import MAX_TEXT

Positive = Annotated[int, Field(strict=True, ge=1)]


class CanonicalModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, hide_input_in_errors=True
    )


class TableCell(CanonicalModel):
    row: Positive
    column: Positive
    row_span: Positive
    column_span: Positive
    origin_row: Positive
    origin_column: Positive
    continuation: bool
    original_text: str | None = Field(default=None, max_length=MAX_TEXT)


class ListNumbering(CanonicalModel):
    num_id: str = Field(min_length=1, max_length=40)
    level: int = Field(ge=0, le=8)
    format: str | None = Field(default=None, max_length=80)
    pattern: str | None = Field(default=None, max_length=256)


class Hyperlink(CanonicalModel):
    label: str = Field(max_length=16384)
    target: str = Field(min_length=1, max_length=8192)
    external: bool


class CachedField(CanonicalModel):
    kind: str = Field(min_length=1, max_length=32)
    instruction_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    cache_present: bool
    element_path: str = Field(min_length=1, max_length=4096)


class FormulaProjection(CanonicalModel):
    element_path: str = Field(min_length=1, max_length=2048)
    projection: Literal["omml-linear-v1", "omml-linear-v2"]


class SectionReference(CanonicalModel):
    section: Positive
    variant: Literal["default", "first", "even"]
    inherited_from_section: Positive | None = None
    enabled_by_settings: bool | None = None

    @model_validator(mode="after")
    def earlier_origin(self):
        if (
            self.inherited_from_section is not None
            and self.inherited_from_section >= self.section
        ):
            raise ValueError("inherited section must precede current section")
        return self


class PictureReference(CanonicalModel):
    profile: Literal["docx-picture-raster-v1", "docx-picture-raster-v2"] = (
        "docx-picture-raster-v2"
    )
    image_part: str = Field(
        pattern=r"^word/media/[A-Za-z0-9_. -]+\.(?i:png|jpe?g|tiff?|webp)$",
        max_length=512,
    )
    relationship_id: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_.-]{0,127}$")
    image_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_width: Positive = Field(le=16000)
    source_height: Positive = Field(le=16000)
    crop_box: list[Annotated[int, Field(strict=True, ge=-16000, le=32000)]] = Field(
        min_length=4, max_length=4
    )
    rotation_degrees: (
        Annotated[int, Field(strict=True, ge=0, lt=360)]
        | Annotated[float, Field(strict=True, ge=0, lt=360, allow_inf_nan=False)]
    )
    flip_horizontal: bool
    flip_vertical: bool
    layout: Literal["inline", "anchor"]

    @model_validator(mode="after")
    def bounds(self):
        if self.profile == "docx-picture-raster-v1" and self.rotation_degrees not in {
            0,
            90,
            180,
            270,
        }:
            raise ValueError("unsupported legacy picture rotation")
        left, top, right, bottom = self.crop_box
        if (
            not -self.source_width <= left < right <= 2 * self.source_width
            or not -self.source_height <= top < bottom <= 2 * self.source_height
            or not 0 < right - left <= 16000
            or not 0 < bottom - top <= 16000
            or (right - left) * (bottom - top) > 8_000_000
        ):
            raise ValueError("invalid picture crop")
        return self


class PixelNormalization(CanonicalModel):
    profile: Literal["uint16-full-range-v1"]
    source_mode: Literal["I;16", "I;16L", "I;16B"]
    photometric: Literal["black-is-zero", "white-is-zero"]


class SourceLocation(CanonicalModel):
    kind: Literal[
        "page",
        "paragraph",
        "table",
        "line",
        "image_region",
        "pdf_region",
        "docx_image_region",
    ]
    picture: PictureReference | None = None
    pixel_normalization: PixelNormalization | None = None
    paragraph_segment: Positive | None = Field(default=None, le=3000)
    column: Positive | None = None
    frame: Positive | None = Field(default=None, le=8)
    width: Positive | None = Field(default=None, le=16000)
    height: Positive | None = Field(default=None, le=16000)
    original_orientation: int | None = Field(default=None, ge=1, le=8)
    coordinate_space: (
        Literal["exif_oriented_pixels", "pdf_render_pixels", "docx_picture_pixels"]
        | None
    ) = None
    pdf_transform: list[list[Annotated[float, Field(allow_inf_nan=False)]]] | None = (
        Field(default=None, min_length=3, max_length=3)
    )
    alpha_background: Literal["white"] | None = None
    polygon: list[list[Annotated[float, Field(allow_inf_nan=False)]]] | None = Field(
        default=None, min_length=4, max_length=4
    )
    page: Positive | None = Field(default=None, le=300)
    paragraph: Positive | None = None
    table: Positive | None = None
    row: Positive | None = None
    line_start: Positive | None = None
    line_end: Positive | None = None
    header_line: Positive | None = None
    document_start: int | None = Field(default=None, ge=0)
    columns: list[str] | None = None
    part: str | None = Field(default=None, max_length=512)
    element_path: str | None = Field(default=None, max_length=4096)
    role: Literal["body", "header", "footer", "footnote", "endnote"] | None = None
    numbering: ListNumbering | None = None
    note_refs: list[str] | None = Field(default=None, max_length=1000)
    note_id: str | None = Field(default=None, max_length=40)
    cells: list[TableCell] | None = Field(default=None, max_length=1000)
    header_present: bool | None = None
    header_rows: list[Positive] | None = Field(default=None, max_length=3000)
    section: Positive | None = None
    style_id: str | None = Field(default=None, max_length=256)
    semantic_role: Literal["title", "caption"] | None = None
    page_breaks: int | None = Field(default=None, ge=0, le=3000)
    page_break_before: bool | None = None
    hyperlinks: list[Hyperlink] | None = Field(default=None, max_length=1000)
    fields: list[CachedField] | None = Field(default=None, max_length=1000)
    formulas: list[FormulaProjection] | None = Field(default=None, max_length=128)
    section_refs: list[SectionReference] | None = Field(default=None, max_length=3000)

    @model_validator(mode="after")
    def complete(self):
        required = {
            "page": ("page",),
            "paragraph": ("paragraph",),
            "table": ("table", "row", "columns"),
            "line": ("line_start", "line_end"),
            "image_region": (
                "frame",
                "width",
                "height",
                "original_orientation",
                "coordinate_space",
                "alpha_background",
                "polygon",
            ),
            "pdf_region": (
                "page",
                "width",
                "height",
                "polygon",
                "coordinate_space",
                "pdf_transform",
                "alpha_background",
            ),
            "docx_image_region": (
                "part",
                "element_path",
                "picture",
                "frame",
                "width",
                "height",
                "original_orientation",
                "coordinate_space",
                "alpha_background",
                "polygon",
            ),
        }
        if any(getattr(self, key) is None for key in required[self.kind]):
            raise ValueError("incomplete source location")
        if self.kind in {"image_region", "pdf_region", "docx_image_region"} and any(
            len(p) != 2 or not 0 <= p[0] <= self.width or not 0 <= p[1] <= self.height
            for p in self.polygon
        ):
            raise ValueError("invalid image polygon")
        if self.kind == "pdf_region" and (
            self.coordinate_space != "pdf_render_pixels"
            or any(len(point) != 2 for point in self.pdf_transform)
            or self.frame is not None
            or self.original_orientation is not None
        ):
            raise ValueError("invalid PDF transform")
        if self.kind != "pdf_region" and self.pdf_transform is not None:
            raise ValueError("PDF transform on non-PDF source")
        if (
            self.kind == "image_region"
            and self.coordinate_space != "exif_oriented_pixels"
        ):
            raise ValueError("invalid image coordinate space")
        if (
            self.kind == "docx_image_region"
            and self.coordinate_space != "docx_picture_pixels"
        ):
            raise ValueError("invalid picture coordinates")
        if self.kind != "docx_image_region" and self.picture is not None:
            raise ValueError("picture metadata on non-picture source")
        if self.column is not None and self.kind not in {"docx_image_region", "table"}:
            raise ValueError("table column on unrelated source")
        if self.pixel_normalization is not None and self.kind not in {
            "image_region",
            "docx_image_region",
        }:
            raise ValueError("pixel normalization on non-bitmap source")
        if self.paragraph_segment is not None and self.kind not in {
            "paragraph",
            "table",
        }:
            raise ValueError("segment on non-paragraph source")
        if self.kind not in {"image_region", "pdf_region", "docx_image_region"} and any(
            v is not None
            for v in (
                self.frame,
                self.width,
                self.height,
                self.polygon,
                self.coordinate_space,
                self.original_orientation,
                self.alpha_background,
            )
        ):
            raise ValueError("image coordinates on non-image source")
        if self.line_start is not None and (
            self.line_end is None or self.line_end < self.line_start
        ):
            raise ValueError("invalid source lines")
        if (
            self.kind == "table"
            and self.header_present is None
            and (not self.columns or any(not cell.strip() for cell in self.columns))
        ):
            raise ValueError("missing table headers")
        return self


class VisualEvidence(CanonicalModel):
    provider: Literal["local", "gemini"]
    model: str = Field(min_length=1, max_length=128)
    image_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    uncertainties: list[Annotated[str, Field(min_length=1, max_length=512)]] = Field(
        max_length=16
    )


class Provenance(CanonicalModel):
    method: Literal["native", "converted", "ocr", "vlm"] = "native"
    visual: VisualEvidence | None = None
    model_hashes: dict[str, Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]] | None = (
        Field(default=None, max_length=8)
    )
    engine: str = Field(min_length=1, max_length=80)
    engine_version: str = Field(min_length=1, max_length=80)
    reader_version: str = Field(min_length=1, max_length=80)

    @model_validator(mode="after")
    def visual_source(self):
        if (self.method == "vlm") != (self.visual is not None):
            raise ValueError("visual provenance required only for VLM")
        return self


class SourceReference(CanonicalModel):
    asset_id: str = Field(min_length=1, max_length=160)
    location: SourceLocation


class DerivedAsset(CanonicalModel):
    asset_id: str = Field(min_length=1, max_length=160)
    role: Literal["derived"] = "derived"
    format: Literal["docx"]
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: Positive = Field(le=6 * 1024**2)
    conversion_profile: str = Field(min_length=1, max_length=160)
    warnings: list[str] = Field(max_length=64)


class TextSpan(CanonicalModel):
    start: int = Field(ge=0)
    end: Positive

    @model_validator(mode="after")
    def ordered(self):
        if self.end <= self.start:
            raise ValueError("empty span")
        return self


class ListMarker(TextSpan):
    marker: str = Field(min_length=1, max_length=32)
    indent: str = Field(max_length=256)


class TextStructure(CanonicalModel):
    method: Literal["txt-markers-v1"]
    inferred: bool = False
    sentences: list[TextSpan] = Field(max_length=10000)
    list_items: list[ListMarker] = Field(max_length=3000)


class CanonicalBlock(CanonicalModel):
    engine_score: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    block_id: Slug
    block_type: Literal[
        "paragraph",
        "heading",
        "page",
        "code",
        "table_row",
        "list",
        "blockquote",
        "front_matter",
        "footnote",
        "math",
        "reference",
        "html",
        "image",
    ]
    reading_order: int = Field(ge=0)
    heading_path: list[str] = Field(max_length=32)
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    source_refs: list[SourceReference] = Field(min_length=1, max_length=1)
    provenance: Provenance
    structure: TextStructure | None = None

    @model_validator(mode="after")
    def meaningful(self):
        if not self.text.strip() or "\x00" in self.text or "\ufffd" in self.text:
            raise ValueError("invalid canonical text")
        if any(
            not heading.strip() or "\x00" in heading for heading in self.heading_path
        ):
            raise ValueError("invalid heading context")
        if self.structure:
            for values in (self.structure.sentences, self.structure.list_items):
                if any(s.end > len(self.text) for s in values) or any(
                    a.end > b.start for a, b in pairwise(values)
                ):
                    raise ValueError("invalid text span")
        return self


class DocumentMetadata(CanonicalModel):
    source_part: str = Field(min_length=1, max_length=512)
    title: str | None = Field(default=None, max_length=4096)
    creator: str | None = Field(default=None, max_length=4096)
    subject: str | None = Field(default=None, max_length=4096)
    description: str | None = Field(default=None, max_length=16384)
    language: str | None = Field(default=None, max_length=256)
    keywords: str | None = Field(default=None, max_length=4096)
    created: str | None = Field(default=None, max_length=256)
    modified: str | None = Field(default=None, max_length=256)
    last_modified_by: str | None = Field(default=None, max_length=4096)


class PendingVisual(CanonicalModel):
    page: int = Field(ge=1, le=300)
    state: Literal["waiting_for_vlm"] = "waiting_for_vlm"
    reason: Literal["no_text_detected", "text_unreadable"]


class CanonicalDocument(CanonicalModel):
    schema_version: Literal["1.0"] = "1.0"
    chunking_mode: Literal["token-aware-v1"] | None = None
    tenant_id: Slug
    kb_id: Slug
    document_id: Slug
    document_version: Positive
    source_format: Literal["txt", "md", "pdf", "docx", "image"]
    original_format: Literal["doc"] | None = None
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_asset_id: str
    title: str = Field(min_length=1, max_length=240)
    reader_version: str
    text_encoding: Literal["utf-8", "utf-16le", "utf-16be", "windows-1258"] | None = (
        None
    )
    metadata: DocumentMetadata | None = None
    pending_visual: list[PendingVisual] | None = Field(default=None, max_length=300)
    derived_assets: list[DerivedAsset] = Field(default_factory=list, max_length=8)
    review_status: Literal["not_started"] = "not_started"
    blocks: list[CanonicalBlock] = Field(min_length=1, max_length=3000)

    @model_validator(mode="after")
    def coherent(self):
        if (
            self.source_format in {"pdf", "docx", "image"}
            and self.text_encoding is not None
        ):
            raise ValueError("encoding on binary format")
        if self.pending_visual and self.source_format != "pdf":
            raise ValueError("PDF visual work on non-PDF document")
        if self.source_format == "md" and self.text_encoding not in {None, "utf-8"}:
            raise ValueError("Markdown requires UTF-8")
        ids = [block.block_id for block in self.blocks]
        if len(ids) != len(set(ids)) or [b.reading_order for b in self.blocks] != list(
            range(len(ids))
        ):
            raise ValueError("duplicate or unordered canonical blocks")
        derived_ids = [asset.asset_id for asset in self.derived_assets]
        if (
            len(derived_ids) != len(set(derived_ids))
            or self.original_asset_id in derived_ids
        ):
            raise ValueError("invalid derived asset identity")
        valid_assets = {self.original_asset_id, *derived_ids}
        if self.original_format == "doc" and (
            self.source_format != "docx"
            or not derived_ids
            or any(
                block.source_refs[0].asset_id == self.original_asset_id
                for block in self.blocks
            )
        ):
            raise ValueError(
                "converted DOC sources must reference a derived DOCX asset"
            )
        if sum(len(b.text) for b in self.blocks) > MAX_TEXT:
            raise ValueError("canonical character limit")
        for block in self.blocks:
            ref = block.source_refs[0]
            if (
                ref.asset_id not in valid_assets
                or block.provenance.reader_version != self.reader_version
            ):
                raise ValueError("source identity mismatch")
            loc = ref.location
            allowed = {
                "pdf": {"page", "table", "pdf_region"},
                "docx": {"paragraph", "table", "docx_image_region"},
                "txt": {"line"},
                "md": {"line"},
                "image": {"image_region"},
            }
            if loc.kind not in allowed[self.source_format] or (
                self.source_format == "pdf" and loc.page is None
            ):
                raise ValueError("source format mismatch")
            if loc.kind in {"image_region", "pdf_region", "docx_image_region"} and (
                (block.provenance.method != "ocr" or not block.provenance.model_hashes)
                and block.provenance.method != "vlm"
            ):
                raise ValueError("image OCR provenance required")
            if block.provenance.method == "vlm" and (
                loc.kind != "image_region" or block.block_type != "image"
            ):
                raise ValueError("unsupported visual source")
            if loc.part is not None and self.source_format != "docx":
                raise ValueError("package part on non-DOCX source")
            if self.source_format != "pdf" and loc.page is not None:
                raise ValueError("invented page")
        return self

    def reader_payload(self):
        return {
            "reader": self.reader_version,
            "text_encoding": self.text_encoding,
            "format": self.source_format,
            **(
                {"original_format": self.original_format}
                if self.original_format
                else {}
            ),
            "sources": [
                {
                    "source_id": b.block_id,
                    "asset_id": b.source_refs[0].asset_id,
                    "kind": b.block_type,
                    "text": b.text,
                    "path": b.heading_path,
                    "locator": b.source_refs[0].location.model_dump(exclude_none=True),
                    **(
                        {"engine_score": b.engine_score}
                        if b.engine_score is not None
                        else {}
                    ),
                    **(
                        {"structure": b.structure.model_dump(exclude_none=True)}
                        if b.structure
                        else {}
                    ),
                }
                for b in self.blocks
            ],
        }


def from_extraction(parsed, version, scope):
    asset = (
        "original:"
        + hashlib.sha256(("/".join(map(str, scope))).encode()).hexdigest()[:32]
    )
    provenance = parsed["provenance"]
    conversion = parsed.get("conversion")
    derived_assets = []
    source_asset = asset
    if conversion:
        source_asset = (
            "derived:"
            + hashlib.sha256(
                ("/".join(map(str, scope)) + "/" + conversion["output_sha256"]).encode()
            ).hexdigest()[:32]
        )
        derived_assets.append(
            DerivedAsset(
                asset_id=source_asset,
                format="docx",
                sha256=conversion["output_sha256"],
                size_bytes=conversion["output_bytes"],
                conversion_profile=conversion["profile"],
                warnings=conversion.get("warnings", []),
            )
        )
    return CanonicalDocument(
        tenant_id=scope[0],
        kb_id=scope[1],
        document_id=scope[2],
        document_version=scope[3],
        source_format=parsed["format"],
        original_format=parsed.get("original_format"),
        source_sha256=version["sha256"],
        original_asset_id=asset,
        title=version["title"],
        reader_version=parsed["reader"],
        text_encoding=parsed.get("text_encoding"),
        metadata=(
            DocumentMetadata.model_validate(parsed["metadata"])
            if parsed.get("metadata")
            else None
        ),
        pending_visual=parsed.get("pending_visual"),
        derived_assets=derived_assets,
        blocks=[
            CanonicalBlock(
                engine_score=source.get("engine_score"),
                block_id=source["source_id"],
                block_type=source["kind"],
                reading_order=index,
                heading_path=source["path"],
                text=source["text"],
                source_refs=[
                    SourceReference(
                        asset_id=source_asset,
                        location=SourceLocation.model_validate(source["locator"]),
                    )
                ],
                provenance=Provenance.model_validate(
                    source.get("provenance", provenance)
                ),
                structure=(
                    TextStructure.model_validate(source["structure"])
                    if source.get("structure")
                    else None
                ),
            )
            for index, source in enumerate(parsed["sources"])
        ],
    )
