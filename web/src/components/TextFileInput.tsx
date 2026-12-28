"use client";
import { useId, useState } from "react";
import { encodingLabels, type TextEncoding } from "@/lib/textEncoding";

export function TextFileInput({
  formats,
  maxBytes,
  encodings,
  disabled,
  required = true,
}: {
  formats: string[];
  maxBytes: number;
  encodings: TextEncoding[];
  disabled: boolean;
  required?: boolean;
}) {
  const [extension, setExtension] = useState("");
  const [encoding, setEncoding] = useState<TextEncoding>("auto");
  const hint = useId();
  const selected = encodings.includes(encoding) ? encoding : encodings[0];
  return (
    <>
      <label>
        {formats.length
          ? formats.map((f) => f.toUpperCase()).join(", ") + " · Tối đa " + maxBytes / 1024 ** 2 + " MiB"
          : "Đang xác minh định dạng được hỗ trợ…"}
        <input
          type="file"
          accept={formats.map((f) => "." + f).join(",")}
          name="file"
          required={required}
          disabled={disabled}
          aria-describedby={hint}
          onChange={(e) => {
            const ext = e.target.files?.[0]?.name.split(".").at(-1)?.toLowerCase() || "";
            setExtension(ext);
            e.target.setCustomValidity(ext === "doc" ? "Tệp Word .doc cũ chưa được hỗ trợ. Hãy mở tệp và lưu thành .docx rồi tải lại." : "");
            setEncoding("auto");
          }}
        />
      </label>
      {extension === "txt" && encodings.length > 1 && (
        <label>
          Bảng mã TXT
          <select
            name="text_encoding"
            value={selected}
            disabled={disabled}
            aria-describedby={hint}
            onChange={(e) => setEncoding(e.target.value as TextEncoding)}
          >
            {encodings.map((value) => (
              <option key={value} value={value}>
                {encodingLabels[value]}
              </option>
            ))}
          </select>
        </label>
      )}
      <small id={hint}>
        {extension === "doc"
          ? "Tệp Word .doc cũ chưa được hỗ trợ. Hãy mở tệp và lưu thành .docx rồi tải lại."
          : extension === "txt" && encodings.length > 1
          ? "BOM nhận diện UTF-8 hoặc UTF-16. TXT không có BOM mặc định UTF-8; hãy chọn bảng mã nếu tệp dùng UTF-16 hoặc Windows-1258. Bản gốc được giữ nguyên."
          : extension === "md"
            ? "Markdown dùng UTF-8. Liên kết, HTML và mã trong tệp chỉ được hiển thị như văn bản."
            : formats.includes("png")
              ? "Ảnh và vùng PDF thiếu chữ được OCR trong môi trường thử nghiệm. Phải đối chiếu bản gốc và duyệt nội dung trước khi tra cứu. DOCX không chứa macro."
              : "PDF cần có lớp chữ; DOCX không chứa macro. TXT và Markdown dùng UTF-8 nếu chưa bật hỗ trợ bảng mã."}
      </small>
    </>
  );
}
