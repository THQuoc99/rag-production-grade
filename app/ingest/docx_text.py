"""Plain-text projection of Word run leaves; shared by field visibility and extraction."""

from app.ingest.docx_package import W

# Preserve the nonbreaking/optional distinction instead of silently joining identifiers.
# These are text representations, not rendered pagination or font-glyph interpretation.
TEXT_LEAVES = {
    W + "t": None,
    W + "tab": "\t",
    W + "br": "\n",
    W + "cr": "\n",
    W + "noBreakHyphen": "\u2011",
    W + "softHyphen": "\u00ad",
}
