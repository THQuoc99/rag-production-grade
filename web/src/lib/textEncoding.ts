/** Strict native-text validation; the API validates the original bytes independently. */
export const encodingLabels = {
  auto: "Tự nhận diện BOM · mặc định UTF-8",
  "utf-8": "UTF-8",
  "utf-16le": "UTF-16 LE",
  "utf-16be": "UTF-16 BE",
  "windows-1258": "Windows-1258 · tiếng Việt",
};
export type TextEncoding = keyof typeof encodingLabels;

export function decodeUpload(raw: ArrayBuffer, requested: TextEncoding, markdown = false) {
  const bytes = new Uint8Array(raw);
  const starts = (...signature: number[]) => signature.every((n, i) => bytes[i] === n);
  if (starts(255, 254, 0, 0) || starts(0, 0, 254, 255))
    throw new Error("Chưa hỗ trợ UTF-32. Hãy lưu tệp bằng UTF-8 hoặc UTF-16.");
  let bom: TextEncoding | undefined;
  let skip = 0;
  if (starts(239, 187, 191)) {
    bom = "utf-8";
    skip = 3;
  } else if (starts(255, 254)) {
    bom = "utf-16le";
    skip = 2;
  } else if (starts(254, 255)) {
    bom = "utf-16be";
    skip = 2;
  }
  if (bom && requested !== "auto" && requested !== bom)
    throw new Error("Bảng mã đã chọn khác BOM trong tệp. Hãy chọn lại bảng mã.");
  const encoding = bom || (requested === "auto" ? "utf-8" : requested);
  if (markdown && encoding !== "utf-8") throw new Error("Markdown cần dùng UTF-8.");
  let text: string;
  try {
    text = new TextDecoder(encoding, { fatal: true, ignoreBOM: true }).decode(bytes.subarray(skip));
  } catch {
    throw new Error("Không đọc được tệp theo bảng mã đã chọn. Hãy kiểm tra hoặc lưu lại bằng UTF-8.");
  }
  if (/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\ufffd]/u.test(text))
    throw new Error("Tệp có ký tự không hợp lệ. Nếu TXT không có BOM, hãy chọn đúng bảng mã.");
  if (Array.from(text).length > 1000000) throw new Error("Tối đa 1 triệu ký tự.");
  text = text.replace(/\r\n?/g, "\n").normalize("NFC");
  if (!text.trim() || Array.from(text).length > 1000000)
    throw new Error("Cần văn bản hợp lệ từ 1 đến 1 triệu ký tự.");
  return { text, encoding };
}
