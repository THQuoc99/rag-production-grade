export type SourceLocator = {
  kind?: string;
  start: number;
  end: number;
  page?: number;
  frame?: number;
  width?: number;
  height?: number;
  polygon?: number[][];
  coordinate_space?: "exif_oriented_pixels" | "pdf_render_pixels" | "docx_picture_pixels";
  picture?: { image_part: string; crop_box: number[]; rotation_degrees: number };
  pixel_normalization?: {
    profile: "uint16-full-range-v1";
    source_mode: "I;16" | "I;16L" | "I;16B";
    photometric: "black-is-zero" | "white-is-zero";
  } | null;
  paragraph?: number;
  table?: number;
  row?: number;
  part?: string;
  role?: "body" | "header" | "footer" | "footnote" | "endnote";
  note_id?: string;
  line_start?: number;
  line_end?: number;
  section_path?: string[];
};
export function sourceLabel(loc: SourceLocator) {
  const parts: string[] = [];
  const roles = {
    body: "",
    header: "Đầu trang",
    footer: "Chân trang",
    footnote: "Chú thích",
    endnote: "Chú thích cuối",
  };
  if (loc.role && roles[loc.role]) parts.push(roles[loc.role] + (loc.note_id ? " " + loc.note_id : ""));
  if (loc.page) parts.push("Trang " + loc.page);
  if (loc.kind === "docx_image_region") parts.push("Ảnh nhúng");
  if (loc.frame) parts.push("Khung ảnh " + loc.frame);
  if (loc.table) parts.push("Bảng " + loc.table + (loc.row ? ", hàng " + loc.row : ""));
  else if (loc.paragraph) parts.push("Đoạn " + loc.paragraph);
  else if (loc.line_start)
    parts.push(
      "Dòng " +
        loc.line_start +
        (loc.line_end && loc.line_end !== loc.line_start ? "–" + loc.line_end : ""),
    );
  if (loc.section_path?.length) parts.push(loc.section_path.join(" › "));
  return parts.join(" · ") || "Ký tự " + loc.start + " – " + loc.end;
}
