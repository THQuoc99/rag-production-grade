import { ReviewWorkspace } from "@/components/review/ReviewWorkspace";
export default async function ReviewRoute({ params }: { params: Promise<{ doc: string; rev: string }> }) {
  const { doc, rev } = await params;
  if (!/^[a-zA-Z0-9_-]+$/.test(doc) || !/^[1-9][0-9]*$/.test(rev))
    return <p role="alert">Đường dẫn tài liệu không hợp lệ.</p>;
  return <ReviewWorkspace doc={doc} revision={Number(rev)} />;
}
