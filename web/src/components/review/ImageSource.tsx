"use client";
import { useEffect, useId, useState } from "react";
import { API_BASE } from "@/lib/api";
import type { SourceLocator } from "@/lib/citations";

export function ImageSource({ path, location, sourceId }: { path: string; location: Omit<SourceLocator, "start" | "end">; sourceId: string }) {
  const title = useId();
  const [image, setImage] = useState("");
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [zoom, setZoom] = useState(1);
  const resource = location.kind === "docx_image_region"
    ? `sources/${encodeURIComponent(sourceId)}/image-frames/${location.frame}`
    : location.kind === "pdf_region" ? `pdf-pages/${location.page}` : `image-frames/${location.frame}`;
  useEffect(() => {
    const controller = new AbortController();
    let objectUrl = "";
    setImage(""); setError("");
    void (async () => {
      try {
        const response = await fetch(`${API_BASE}/v1/${path}/${resource}`, {
          credentials: "same-origin", cache: "no-store", signal: controller.signal,
        });
        if (!response.ok) throw new Error("Không tải được khung ảnh. Kiểm tra phiên và quyền truy cập.");
        const blob = await response.blob();
        if (blob.type !== "image/png" || blob.size > 6 * 1024 ** 2) throw new Error("Khung ảnh không hợp lệ.");
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setImage(objectUrl);
      } catch (e) {
        if (!controller.signal.aborted) setError(e instanceof Error ? e.message : "Không đọc được ảnh.");
      }
    })();
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [path, resource, retry]);
  if (error) return <div role="alert">{error} <button type="button" onClick={() => setRetry(n => n + 1)}>Tải lại ảnh</button></div>;
  if (!image) return <p role="status">Đang tải khung ảnh…</p>;
  return <div className="stack">
    <div className="row" aria-label="Điều chỉnh ảnh nguồn">
      <button type="button" disabled={zoom <= 1} onClick={() => setZoom(n => Math.max(1, n - .5))}>Thu nhỏ</button>
      <span aria-live="polite">{zoom * 100}%</span>
      <button type="button" disabled={zoom >= 3} onClick={() => setZoom(n => Math.min(3, n + .5))}>Phóng to</button>
    </div>
    <div className="review-source-scroll" tabIndex={0} aria-label="Ảnh nguồn, có thể cuộn khi phóng to">
      <svg className="review-source-image" role="img" aria-labelledby={title} viewBox={`0 0 ${location.width} ${location.height}`} style={{ width: `${zoom * 100}%` }}>
        <title id={title}>{location.kind === "pdf_region" ? `Trang PDF ${location.page}` : `Khung ảnh ${location.frame}`}, vùng nguồn được chọn có đường viền</title>
        <image href={image} width={location.width} height={location.height} />
        <polygon className="review-source-region" points={location.polygon?.map(point => point.join(",")).join(" ")} vectorEffect="non-scaling-stroke" />
      </svg>
    </div>
    <small>Đối chiếu chữ, dấu và số trong vùng được đánh dấu trước khi duyệt.</small>
    {location.picture && <small>Ảnh nhúng đã áp dụng vùng cắt và hướng xoay lưu trong tài liệu.</small>}
  </div>;
}
