"""Bounded, conservative text-visibility audit for the development PDF reader.

This does not prove that a page is visible or semantically correct. It records
known reasons to prefer rendered OCR, never changes the renderer or fetches data.
"""

import math

from app.core.errors import Problem

_INITIAL = {
    "/DeviceGray": (0.0,),
    "/DeviceRGB": (0.0, 0.0, 0.0),
    "/DeviceCMYK": (0.0, 0.0, 0.0, 1.0),
}
_WHITE = {
    "/DeviceGray": (1.0,),
    "/DeviceRGB": (1.0, 1.0, 1.0),
    "/DeviceCMYK": (0.0, 0.0, 0.0, 0.0),
}
# Colors closer than roughly half an 8-bit output step to white can disappear
# on the white preview canvas even though text extraction still returns them.
_NEAR_WHITE = 0.998
_NEAR_ZERO_INK = 0.002
_SHOW = {b"Tj", b"TJ", b"'", b'"'}
_FILLS = {b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*", b"sh"}


def _numbers(values, count):
    if len(values) != count:
        raise Problem(422, "invalid_pdf_graphics_state")
    result = []
    for value in values:
        if hasattr(value, "get_object"):
            value = value.get_object()
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise Problem(422, "invalid_pdf_graphics_state")
        number = float(value)
        if not math.isfinite(number) or not 0 <= number <= 1:
            raise Problem(422, "invalid_pdf_graphics_state")
        result.append(number)
    return tuple(result)


class TextTrust:
    def __init__(
        self,
        risks,
        color=("/DeviceGray", (0.0,)),
        history=None,
        candidates=None,
        clip_active=False,
    ):
        self.risks = risks
        self.color = color
        self.stack = []
        # Paint chronology is page-wide. q/Q restores graphics state, never
        # removes marks, and Form painting remains part of the caller's page.
        self.history = history if history is not None else [False]
        self.candidates = (
            candidates if candidates is not None else {"image": 0, "stroke": 0}
        )
        self.clip_active = clip_active

    def fork(self):
        # Forms inherit graphics state, but have their own save/restore stack.
        return TextTrust(
            self.risks,
            self.color,
            self.history,
            self.candidates,
            self.clip_active,
        )

    def graphics(self, args, resources):
        if len(args) != 1 or "/ExtGState" not in resources:
            raise Problem(422, "invalid_pdf_graphics_state")
        states = resources["/ExtGState"]
        if args[0] not in states:
            raise Problem(422, "invalid_pdf_graphics_state")
        state = states[args[0]]
        for key in ("/ca", "/CA"):
            if key in state and _numbers([state[key]], 1) != (1.0,):
                self.risks.add("transparency_graphics_state")
        if "/SMask" in state and state["/SMask"] != "/None":
            self.risks.add("transparency_graphics_state")
        if "/BM" in state:
            modes = state["/BM"]
            if not isinstance(modes, list):
                modes = [modes]
            if not modes or any(
                mode not in ("/Normal", "/Compatible") for mode in modes
            ):
                self.risks.add("nondefault_blend_mode")
        for key in ("/TR", "/TR2"):
            if key in state and state[key] not in ("/Identity", "/Default"):
                self.risks.add("nondefault_transfer_function")

    def step(self, op, args, resources):
        if self.history[0]:
            if op in {b"S", b"s"}:
                self.candidates["stroke"] += 1
            elif op in {b"BI", b"INLINE IMAGE"}:
                self.candidates["image"] += 1
        if op in _FILLS and self.history[0]:
            # No geometry/occlusion proof is claimed. Later filled paths or
            # shading can cover previous glyphs; prefer bounded rendered OCR.
            self.risks.add("paint_after_text")
        if op == b"q":
            if len(self.stack) >= 128:
                raise Problem(413, "pdf_graphics_stack_limit")
            self.stack.append((self.color, self.clip_active))
        elif op == b"Q":
            if not self.stack:
                raise Problem(422, "invalid_pdf_graphics_state")
            self.color, self.clip_active = self.stack.pop()
        elif op in {b"W", b"W*"}:
            # A clipping path can hide glyphs while extract_text still returns
            # them. q/Q restores the clip; a Form inherits but cannot leak it.
            self.clip_active = True
        elif op == b"Tr":
            if len(args) != 1 or args[0] not in range(8):
                raise Problem(422, "invalid_pdf_text_rendering")
            if args[0] != 0:
                self.risks.add("nondefault_text_rendering")
        elif op == b"gs":
            # Conservative even if restored before text. Alpha/blend/transfer
            # may affect groups and backgrounds, so the whole page is audited.
            self.graphics(args, resources)
        elif op == b"cs":
            if len(args) != 1:
                raise Problem(422, "invalid_pdf_graphics_state")
            space = str(args[0])
            self.color = (space, _INITIAL.get(space))
        elif op in {b"g", b"rg", b"k"}:
            space = {b"g": "/DeviceGray", b"rg": "/DeviceRGB", b"k": "/DeviceCMYK"}[op]
            self.color = (space, _numbers(args, len(_INITIAL[space])))
        elif op in {b"sc", b"scn"}:
            space = self.color[0]
            values = _numbers(args, len(_INITIAL[space])) if space in _INITIAL else None
            self.color = (space, values)
        elif op in _SHOW:
            self.history[0] = True
            if self.clip_active:
                self.risks.add("clipped_text")
            space, values = self.color
            if values is None:
                self.risks.add("unsupported_text_color_space")
            elif values == _WHITE[space]:
                # White may be visible on a dark background; rendered OCR is
                # deliberately preferred over assuming a white page background.
                self.risks.add("white_text")
            elif (
                (space == "/DeviceGray" and values[0] >= _NEAR_WHITE)
                or (space == "/DeviceRGB" and min(values) >= _NEAR_WHITE)
                or (space == "/DeviceCMYK" and max(values) <= _NEAR_ZERO_INK)
            ):
                self.risks.add("near_white_text")
        elif op in {b"BDC", b"BMC"} and args and args[0] == "/OC":
            self.risks.add("optional_content")
