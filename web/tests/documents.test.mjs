import assert from "node:assert/strict";
import test from "node:test";
import { job, record } from "../src/lib/documents.ts";
import { api, ApiError } from "../src/lib/api.ts";

const receipt = { job_id: "j2", document_id: "d1", revision: 2, state: "failed" };

test("A failed revision keeps the effective version and has no inferred publication status", () => {
  const row = record({
    ...receipt, active_revision: 1, title: "Đổi áo", groups: ["sales"],
    valid_from: "2026-12-24", filename: "a.txt", kind: "policy", domain_id: "orders",
  }, "k02");
  assert.equal(row.activeRevision, 1);
  assert.equal(row.versions[0].state, "failed");
  assert.equal(row.versions[0].publicApproved, undefined);
});

test("A job preserves the original document and KB even for identically named stores", () => {
  const item = job(receipt, "Đổi áo", "k02", "Hỗ trợ", "a.txt");
  assert.deepEqual([item.kbId, item.documentId, item.jobId], ["k02", "d1", "j2"]);
  assert.notEqual(item.operation, job(receipt, "Đổi áo", "k02", "Hỗ trợ", "", true).operation);
});

test("Public questions omit session credentials and private writes use CSRF", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => new Response(null, {status: 204}));
  await api("public/example/chat", {method: "POST", body: "{}"});
  await api("documents/d1", {method: "DELETE"}, "fixture");
  const [guest, user] = fetch.mock.calls.map((call) => call.arguments[1]);
  assert.equal(guest.credentials, "omit");
  assert.equal(guest.headers.has("X-CSRF-Token"), false);
  assert.equal(user.credentials, "same-origin");
  assert.equal(user.headers.get("X-CSRF-Token"), "fixture");
  assert.equal(user.cache, "no-store");
});

test("A refused request surfaces an error without showing server details or sample data", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response("internal detail", {status: 403}));
  await assert.rejects(api("admin/overview"), (error) =>
    error instanceof ApiError && error.status === 403 && !error.message.includes("internal detail")
  );
});
