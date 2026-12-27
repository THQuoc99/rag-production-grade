import assert from "node:assert/strict";
import test from "node:test";
import { decodeUpload } from "../src/lib/textEncoding.ts";

const bytes = (...values) => Uint8Array.from(values).buffer;
test("Native text decoding keeps accents, normalizes NFC/LF, and recognizes UTF16 BOM", () => {
  assert.deepEqual(decodeUpload(bytes(255,254,71,0,105,0,239,30,32,0,100,0,165,30,117,0,13,0,10,0), "auto"),
    { encoding: "utf-16le", text: "Giữ dấu\n" });
  assert.deepEqual(decodeUpload(bytes(254,255,0,65,0,13,0,10,0,66), "auto"),
    {encoding: "utf-16be", text: "A\nB"});
  assert.equal(decodeUpload(new TextEncoder().encode("Chi\u0301nh sa\u0301ch\r\n").buffer, "utf-8").text,
    "Chính sách\n");
  assert.equal(decodeUpload(bytes(71,105,97,210,109,32,103,105,97,236,32,97,236,111), "windows-1258").text,
    "Giảm giá áo");
});
test("Ambiguous and malformed bytes fail without replacement; Markdown only accepts UTF8", () => {
  for (const [raw, encoding, md] of [
    [bytes(0, 216), "utf-16le", false],
    [bytes(255, 254, 0, 0), "auto", false],
    [bytes(255,254,65,0), "utf-16be", false],
    [bytes(65,0,66,0), "auto", false],
    [bytes(255,254,65,0), "auto", true],
    [bytes(65,255), "utf-8", false],
    [bytes(65,129), "windows-1258", false],
  ]) assert.throws(() => decodeUpload(raw, encoding, md));
  assert.equal(decodeUpload(bytes(239,187,191,65), "auto", true).text, "A");
});
