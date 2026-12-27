"use client";
import Link from "next/link";
import { ArrowUpRight, BookOpen, FolderTree, ShieldCheck, LockKeyhole } from "lucide-react";
import { useUxState } from "@/context/UxStateContext";
import { Heading, State } from "@/components/ui";
import { SpaceMembers } from "@/components/SpaceMembers";
import { demo } from "@/lib/api";

export default function Spaces() {
  const ux = useUxState();
  const readable = ux.kbs.filter((k) => k.can_read || k.can_manage || k.can_history);
  return (
    <>
      <Heading
        title="Không gian tri thức"
        sub="Tập hợp tài liệu theo phạm vi làm việc và quyền truy cập."
      />
      {ux.role === "IT" && (demo || ux.session?.can_manage_access) && <SpaceMembers />}
      <section className="card pad stack space-intro">
        <h2 className="row">
          <FolderTree />
          Không gian → Chủ đề → Tài liệu
        </h2>
        <p>
          Mỗi không gian có quyền truy cập riêng. Chủ đề giúp phân loại tài liệu bên trong không gian, ví
          dụ Đổi trả, Bảo hành hoặc Quy trình sản xuất.
        </p>
        <p>
          Chức danh và quyền xem báo cáo vận hành không tự cấp quyền đọc tài liệu. Tài liệu chỉ xuất hiện
          cho khách sau khi từng phiên bản được duyệt công khai.
        </p>
      </section>
      <div className="spread heading">
        <h2>Quyền truy cập của bạn</h2>
        <span className="badge ready">{readable.length} không gian</span>
      </div>
      <State
        empty={
          !readable.length
            ? "Tài khoản chưa được cấp quyền tài liệu. Liên hệ người phụ trách để yêu cầu truy cập."
            : ""
        }
      />
      <div className="space-grid">
        {readable.map((k) => (
          <article className="card pad stack" key={k.kb_id}>
            <div className="spread">
              <span className="tile">
                <BookOpen />
              </span>
              <span className="badge">{k.can_manage ? "Quản lý tài liệu" : "Được cấp quyền"}</span>
            </div>
            <h2>{k.name}</h2>
            <ul className="space-rights">
              <li>
                <ShieldCheck />
                Quản lý tài liệu <b>{k.can_manage ? "Được phép" : "Chưa cấp"}</b>
              </li>
            </ul>
            <div className="row wrap">
              {k.can_manage && (
                <Link
                  className="subtle"
                  href="/it"
                  onClick={() => {
                    ux.setInventoryKB(k.kb_id);
                    ux.setDocumentId("");
                    ux.setRevisionTarget("");
                    ux.setRole("IT");
                  }}
                >
                  Mở tài liệu
                  <ArrowUpRight />
                </Link>
              )}
              {k.can_read && (
                <Link
                  className="subtle"
                  href="/chat"
                  onClick={() => {
                    ux.setChatKB(k.kb_id);
                    ux.setRole(ux.role === "IT" ? "IT" : "Nhân viên");
                  }}
                >
                  Tra cứu
                  <ArrowUpRight />
                </Link>
              )}
            </div>
          </article>
        ))}
      </div>
      <section className="card pad stack">
        <h2 className="row">
          <LockKeyhole />
          Cấp và thu hồi quyền
        </h2>
        <p>
          Đề nghị người phụ trách cấp quyền cho đúng tài khoản và từng không gian. Quản trị IT doanh
          nghiệp phụ trách thiết lập tài liệu và quyền truy cập.
        </p>
        <p>
          Quản trị IT doanh nghiệp có thể thêm thành viên, sửa quyền hoặc thu hồi quyền trong phần Thành
          viên.
        </p>
        {demo && (
          <p className="notice">
            Bản minh họa có Toàn công ty, Kinh doanh &amp; CSKH, Kỹ thuật &amp; Sản xuất và Ban điều hành.
            Đổi vai trò ở góc trên để xem phạm vi tương ứng. Đây là dữ liệu mẫu đặt lại khi tải trang.
          </p>
        )}
      </section>
    </>
  );
}
