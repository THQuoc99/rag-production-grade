"use client";
import { sourceLabel, type SourceLocator } from "@/lib/citations";
import { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  Sparkles,
  ArrowUp,
  ArrowUpRight,
  Copy,
  Plus,
  ShieldCheck,
  MessagesSquare,
  Truck,
  RefreshCcw,
  BadgeCheck,
  Square,
} from "lucide-react";
import { useUxState } from "@/context/UxStateContext";
import { api, demo, site, today, message, type PublicChatResponse, type PublicCitation } from "@/lib/api";
import { Modal } from "@/components/ui";
type Hit = {
  document_id: string;
  revision: number;
  chunk_id: string;
  locator: SourceLocator;
  text: string;
};
const citation = (h: Hit): PublicCitation => ({
  ref: h.chunk_id,
  title: h.document_id + " · v" + h.revision,
  locator: sourceLabel(h.locator),
  quote: h.text,
});
type Turn = { q: string; answer: string; refs: PublicCitation[]; error?: string; label: string };
const suggestions = [
  "Áo thêu sai mẫu cần gửi ảnh trong bao lâu?",
  "Chi phí vận chuyển khi đổi hàng",
  "Thời hạn bảo hành hình thêu",
];
const revoked = "Không thể xác minh lại nguồn. Nội dung đã được ẩn. Hãy tra cứu lại.";
export default function Assistant() {
  const ux = useUxState(),
    guest = ux.role === "Khách hàng";
  const { chatKB: requestedKB, setChatKB: choose } = ux;
  const kb = ux.kbs.some((k) => k.kb_id === requestedKB && k.can_read) ? requestedKB : "";
  const [prompt, type] = useState(""),
    [turns, set] = useState<Turn[]>([]),
    [busy, pending] = useState(false);
  const [detail, show] = useState<PublicCitation>(),
    [feedback, notify] = useState("");
  const log = useRef<HTMLDivElement>(null),
    input = useRef<HTMLTextAreaElement>(null);
  const publicPath = "public/" + encodeURIComponent(site) + "/";
  const waiting = useRef<AbortController | null>(null);
  const checking = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      waiting.current?.abort();
      checking.current?.abort();
    },
    [],
  );
  const scenario = ux.chatScenario;
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [turns, busy]);
  useEffect(() => {
    if (scenario === "revoked") {
      show(undefined);
      set((a) => a.map((t) => ({ ...t, answer: "", refs: [], error: revoked })));
    }
  }, [scenario]);
  function clear() {
    set([]);
    type("");
    notify("");
    input.current?.focus();
  }
  function sample(q: string): Turn {
    const terms = q.toLowerCase();
    const topic = terms.includes("bảo hành")
      ? "warranty"
      : terms.includes("vận chuyển") || terms.includes("giao hàng")
        ? "shipping"
        : "returns";
    const docs = ux.docs.filter(
      (d) =>
        (!kb || d.kbId === kb) &&
        (guest ? d.kbId === "k02" : ux.kbs.some((k) => k.kb_id === d.kbId && k.can_read)),
    );
    const refs = docs
      .flatMap((d) => {
        const v = d.versions.find(
          (r) => r.state === "ready" && r.validFrom <= today() && (!r.validTo || r.validTo > today()),
        );
        if (guest ? !v?.publicApproved : v?.revision !== d.activeRevision) return [];
        if (
          !v ||
          (!terms.includes(d.title.toLowerCase()) &&
            !v.previewQuote.toLowerCase().includes(terms) &&
            !(d.domainId === topic && /đổi|ảnh|áo|thêu|bảo hành|sai mẫu/.test(terms)) &&
            !(terms.includes("vận chuyển") && v.previewQuote.includes("vận chuyển")))
        )
          return [];
        return [
          {
            ref: d.id,
            title: guest ? v.displayTitle || d.title : d.title + " · v" + v.revision,
            locator: "Trích đoạn",
            quote: v.previewQuote,
          },
        ];
      })
      .slice(0, 3);
    return {
      q,
      refs,
      answer:
        refs.map((r) => r.quote).join("\n\n") ||
        "Chưa tìm thấy căn cứ phù hợp. Hãy bổ sung tên sản phẩm hoặc quy định cần tra cứu.",
      label: refs.length ? "Có căn cứ" : "Chưa đủ căn cứ",
    };
  }
  async function send(q: string, retry?: Turn) {
    q = q.trim();
    if (!q || busy) return;
    if (!retry) type("");
    notify("");
    pending(true);
    const controller = new AbortController();
    waiting.current = controller;
    const turn = { q, answer: "", refs: [], label: "" };
    set((a) => (retry ? a.map((t) => (t === retry ? turn : t)) : [...a, turn]));
    let result: Turn = turn;
    try {
      if (demo) {
        result =
          scenario === "normal"
            ? sample(q)
            : {
                ...turn,
                error:
                  scenario === "revoked"
                    ? revoked
                    : scenario === "rate_limit"
                      ? "Đã đạt giới hạn. Vui lòng chờ một phút."
                      : "Kết nối bị gián đoạn. Hãy thử lại.",
              };
      } else if (guest) {
        if (!site) throw Error("missing site");
        const r = await api<PublicChatResponse>(publicPath + "chat", {
          signal: controller.signal,
          method: "POST",
          body: JSON.stringify({ question: q }),
        });
        result = {
          q,
          answer: [r.answer, r.follow_up].filter(Boolean).join("\n"),
          refs: r.citations,
          label: { answered: "Có căn cứ", partial: "Một phần", insufficient_evidence: "Chưa đủ căn cứ" }[
            r.status
          ],
        };
      } else {
        const r = await api<{ hits: Hit[] }>(
          "search",
          {
            signal: controller.signal,
            method: "POST",
            body: JSON.stringify({ question: q, kb_ids: kb ? [kb] : undefined }),
          },
          ux.session?.csrf_token,
        );
        result = {
          q,
          answer:
            r.hits.map((h, i) => "[" + (i + 1) + "] " + h.text).join("\n\n") ||
            "Chưa tìm thấy tài liệu phù hợp trong phạm vi được cấp.",
          refs: r.hits.map(citation),
          label: r.hits.length ? "Trích đoạn nội bộ" : "Chưa đủ căn cứ",
        };
      }
    } catch (e) {
      result = { ...turn, error: controller.signal.aborted ? "Đã dừng tra cứu." : message(e) };
    }
    waiting.current = null;
    set((a) => a.map((t) => (t === turn ? result : t)));
    pending(false);
    input.current?.focus();
  }
  async function verify(turn: Turn, target?: PublicCitation) {
    if (busy) return;
    pending(true);
    notify("");
    const controller = new AbortController();
    checking.current = controller;
    const init = { signal: controller.signal };
    try {
      const refs = demo
        ? turn.refs
        : await Promise.all(
            turn.refs.map(async (r) =>
              guest
                ? api<PublicCitation>(publicPath + "citations/" + encodeURIComponent(r.ref), init)
                : citation(await api<Hit>("citations/" + encodeURIComponent(r.ref), init)),
            ),
          );
      if (controller.signal.aborted) return;
      if (refs.some((r, i) => r.ref !== turn.refs[i].ref || r.quote !== turn.refs[i].quote))
        throw Error("changed");
      if (target) show(refs.find((r) => r.ref === target.ref));
      else
        try {
          await navigator.clipboard.writeText(turn.answer);
          notify("Đã sao chép câu trả lời.");
        } catch {
          notify("Trình duyệt chưa cho phép sao chép.");
        }
    } catch {
      set((a) => a.map((t) => (t === turn ? { ...t, answer: "", refs: [], error: revoked } : t)));
    } finally {
      checking.current = null;
      pending(false);
    }
  }
  return (
    <div className="assistant">
      <div className="spread">
        <div>
          <h1>{guest ? "Hỗ trợ " + ux.workspace : "Trợ lý tri thức"}</h1>
          <p className="row">
            <ShieldCheck />
            {guest ? "Tra cứu thông tin công khai" : "Chỉ tra cứu nội dung được cấp quyền"}
          </p>
        </div>
        <div className="row wrap">
          {!guest && (
            <select
              aria-label="Phạm vi tra cứu"
              value={kb}
              disabled={busy}
              onChange={(e) => {
                choose(e.target.value);
                clear();
              }}
            >
              <option value="">Tất cả không gian được đọc</option>
              {ux.kbs
                .filter((k) => k.can_read)
                .map((k) => (
                  <option key={k.kb_id} value={k.kb_id}>
                    {k.name}
                  </option>
                ))}
            </select>
          )}
          {turns.length > 0 && (
            <button disabled={busy} onClick={clear}>
              <Plus />
              Hỏi mới
            </button>
          )}
        </div>
      </div>
      <div className="thread" ref={log} role="log" aria-label="Hội thoại">
        {!turns.length ? (
          <div className="welcome">
            <span className="logo">
              <Sparkles />
            </span>
            <h2>{guest ? "Bạn cần hỗ trợ gì?" : "Bạn muốn tra cứu gì hôm nay?"}</h2>
            <p>
              {guest
                ? demo
                  ? "Hỏi về chính sách đổi trả, giao hàng và bảo hành."
                  : "Tra cứu chính sách và hướng dẫn đã công bố."
                : "Đặt câu hỏi để tìm trích đoạn và kiểm tra tài liệu nguồn."}
            </p>
            {demo ? (
              <div className="suggestions">
                {suggestions.map((q, i) => {
                  const Icon = [RefreshCcw, Truck, BadgeCheck][i];
                  return (
                    <button key={q} onClick={() => send(q)}>
                      <span className="idea">
                        <Icon />
                      </span>
                      {q}
                      <ArrowUpRight />
                    </button>
                  );
                })}
              </div>
            ) : (
              <p className="row">
                <MessagesSquare />
                {guest
                  ? "Chỉ sử dụng nguồn được duyệt cho khách."
                  : "Chọn không gian ở trên để giới hạn kết quả."}
              </p>
            )}
          </div>
        ) : (
          turns.map((t, i) => (
            <article key={i} className="turn">
              <div className="question">{t.q}</div>
              {t.error ? (
                <div role="alert" className="spread">
                  {t.error}
                  <button disabled={busy} onClick={() => send(t.q, t)}>
                    Thử lại
                  </button>
                </div>
              ) : (
                t.answer && (
                  <>
                    <b className="row">
                      <Sparkles /> {t.label}
                    </b>
                    <p>{t.answer}</p>
                    <div className="row wrap">
                      {t.refs.map((r, n) => (
                        <button
                          disabled={busy}
                          className="source"
                          onClick={() => verify(t, r)}
                          key={r.ref}
                        >
                          <BookOpen />[{n + 1}] {r.title}
                          <ArrowUpRight />
                        </button>
                      ))}
                      {!!t.refs.length && (
                        <button disabled={busy} onClick={() => verify(t)}>
                          <Copy />
                          Sao chép
                        </button>
                      )}
                    </div>
                  </>
                )
              )}
            </article>
          ))
        )}
        {busy && (
          <div className="row" role="status">
            Đang kiểm tra nguồn…
            {waiting.current && (
              <button onClick={() => waiting.current?.abort()}>
                <Square />
                Dừng
              </button>
            )}
          </div>
        )}
      </div>
      {feedback && <p role="status">{feedback}</p>}
      {guest && !site ? (
        <div role="alert">Kênh khách chưa được cấu hình.</div>
      ) : (
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            void send(prompt);
          }}
        >
          <textarea
            ref={input}
            maxLength={1000}
            rows={2}
            aria-label="Câu hỏi"
            placeholder="Nhập câu hỏi của bạn…"
            value={prompt}
            onChange={(e) => type(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void send(prompt);
              }
            }}
          />
          <div className="spread">
            <small>{prompt.length} / 1.000 · Shift + Enter để xuống dòng</small>
            <button aria-label="Gửi câu hỏi" className="primary" disabled={busy || !prompt.trim()}>
              <ArrowUp />
            </button>
          </div>
        </form>
      )}
      {detail && (
        <Modal title="Nguồn tham chiếu" close={() => show(undefined)}>
          <div className="stack">
            <h3>{detail.title}</h3>
            <small>{detail.locator}</small>
            <blockquote>{detail.quote}</blockquote>
          </div>
        </Modal>
      )}
    </div>
  );
}
