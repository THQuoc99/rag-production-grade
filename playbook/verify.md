# Nối kiểm tra vào repo và chứng minh hành vi

**Nguồn** · Mục 4, 8–9, 12.2–12.5, 12.8 và 14.9 · trang 7–9, 15, 18–20, 31.

## Một lệnh kiểm ứng dụng

1. Kiểm kê runtime, manifest, lockfile, script, CI và dịch vụ cần khởi động. Nếu đã có lệnh chuẩn, giữ lệnh đó, bổ sung kiểm tra còn thiếu và cập nhật hướng dẫn liên quan. Có thể bỏ wrapper Python khỏi quy trình ứng dụng.
2. Với repo mới, đặt lệnh thật trong [vibe.json](../vibe.json). Mỗi bước là một mảng các mảng đối số. Ví dụ `"typecheck": [["python", "-m", "mypy", "--strict", "src"]]`. Mỗi mảng con gọi một tiến trình từ gốc repo, không ghép lệnh shell. Dùng `{python}` thay tên executable để chạy đúng Python hiện tại. Trên Windows dùng tên executable phù hợp, chẳng hạn `pnpm.cmd` nếu cần.
3. GĐ 1 cần `typecheck`, `format` ở chế độ kiểm, `lint`, `test`, `vulnerability`, `license`. Đến GĐ 2 thêm `imports` và `deadcode`. GĐ 3 thêm `e2e` và feature map có dữ liệu. Đặt `phase` theo giai đoạn đang kiểm, từ 1 tới 8. Tất cả nhóm đã khai báo lệnh đều được chạy. Không hạ phase để né lỗi.
4. Lệnh `python tools/vibe.py verify` kiểm cấu hình trước rồi dừng ở lệnh lỗi đầu tiên. Dùng lệnh thật, không dùng lệnh luôn trả 0. Kiểm tra diff cấu hình, toolchain và CI như code. Chỉ chạy sau khi xác minh nguồn và trong môi trường phù hợp. Mảng đối số không tạo sandbox.
5. Thiết lập môi trường sạch, ghim runtime và công cụ, cài đúng lockfile. Dùng [khung CI](../templates/ci.yml.example) khi đã điền toàn bộ chỗ trống. Đặt job là kiểm tra bắt buộc ở nơi quản lý repo. Không đặt logic kiểm riêng chỉ có trên CI. Xem lại thời gian [mục tiêu](metrics.md).

## Công cụ tham khảo theo hệ sinh thái

| Phần | TS/JS | Python | Go | Rust |
|---|---|---|---|---|
| Kiểu, lint, format | tsc strict, ESLint, Prettier | Pyright hoặc mypy strict, Ruff | go vet, staticcheck, golangci-lint, gofmt | cargo check, clippy, rustfmt |
| Phụ thuộc và code thừa | dependency-cruiser, knip | import-linter, vulture | depguard, staticcheck | cargo-deny, lint dead_code |
| Kiểm thử | Vitest, Playwright, fast-check, Stryker | pytest, Hypothesis, mutmut | go test, fuzz | cargo test, proptest, cargo-mutants, cargo-fuzz |
| Mô hình | TLA+, Lean | TLA+, Z3 | TLA+ | TLA+, Lean |
| Runtime | OpenTelemetry, flag, Playwright/CDP | OpenTelemetry, flag, HTTP driver | OpenTelemetry | tracing, OpenTelemetry |

CI có thể dùng GitHub Actions và devcontainer. Kiểm giấy phép bằng danh sách cho phép của dự án với công cụ thích hợp như ScanCode. Chọn scanner tương thích lockfile, ví dụ OSV-Scanner. Với Python, thêm máy chủ thử và driver HTTP cho API, kiểm tra nhập sai tầng bằng hợp đồng import, quét phụ thuộc từ lockfile thực. Đây là danh sách lựa chọn, chưa cài phần mềm nào.

## Ví dụ TypeScript từ Playbook

Các đoạn sau dùng cho repo đã có công cụ tương ứng. Ghép vào cấu hình đang dùng sau khi xét ranh giới thật của dự án. Với ứng dụng desktop, `src/renderer` gọi `src/main` qua IPC khai báo trong `src/shared`. Không áp đặt quy ước desktop lên web hoặc backend.

```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true
  }
}
```

Ví dụ trong `eslint.config.js` sau khi đã cấu hình parser TypeScript. Luật effect chỉ dùng khi dự án chủ động giới hạn API đó vào hook được quản lý. Với alias và re-export, thêm fixture và luật theo symbol khi cần.

```js
export default [
  {
    files: ["src/features/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-syntax": ["error", {
        selector: "CallExpression[callee.name='useEffect'], CallExpression[callee.object.name='React'][callee.property.name='useEffect']",
        message: "Dùng event handler hoặc hook dữ liệu đã duyệt. Xem docs/rules/README.md."
      }]
    }
  },
  {
    files: ["src/renderer/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": ["error", { patterns: [{
        group: ["**/main/**"],
        message: "Gọi IPC qua src/shared. Xem docs/rules/README.md."
      }] }]
    }
  }
]
```

Mẫu `.dependency-cruiser.cjs` kiểm cả chu trình.

```js
module.exports = {
  forbidden: [
    { name: "no-renderer-to-main", severity: "error", from: { path: "^src/renderer/" }, to: { path: "^src/main/" } },
    { name: "no-circular", severity: "error", from: {}, to: { circular: true } }
  ]
}
```

Nếu giữ `pnpm verify` làm lệnh chuẩn, có thể ghép nhóm sau vào `package.json`. Thay `policy:license` bằng chương trình kiểm danh sách giấy phép của chính repo. Thiếu chương trình này là một bước chưa hoàn thành. Thiết lập Playwright khởi động app thử trước khi chạy E2E.

```json
{
  "scripts": {
    "typecheck": "tsc --noEmit",
    "format:check": "prettier --check .",
    "lint": "eslint .",
    "depcheck": "depcruise src --config .dependency-cruiser.cjs",
    "deadcode": "knip",
    "test": "vitest run",
    "e2e": "playwright test",
    "policy:license": "node scripts/check-licenses.mjs",
    "verify": "pnpm typecheck && pnpm format:check && pnpm lint && pnpm depcheck && pnpm deadcode && pnpm test && pnpm audit --audit-level=high && pnpm policy:license && pnpm e2e"
  }
}
```

## Feature map và kiểm chứng thực nghiệm

Dùng [mẫu JSON tương thích YAML](../templates/feature-map.yaml) để thay `[]` trong [map đang dùng](../docs/feature-map.yaml). Giữ cú pháp JSON cho trình kiểm tra không cần phụ thuộc. Mỗi bản ghi gồm `id` duy nhất, `name`, `owner`, `reach`, danh sách `expect` và `evidence`, cùng chuỗi `verify_cmd` cho một luồng. Đây là mô tả để đọc. Không thực thi tự động chuỗi lệnh từ file dữ liệu.

1. Chọn ID theo diff và tiêu chí đã chốt. Chạy verify. Khởi chạy app với cấu hình thử và dữ liệu giả lập đã biết, đợi trạng thái sẵn sàng.
2. Theo đúng `reach` bằng UI, CLI hoặc HTTP, có cả nhánh lỗi. Với giao diện, lưu ảnh trước và sau, video toàn luồng khi cần. Với API, ghi request/response và mã trạng thái đã che dữ liệu.
3. Đối chiếu từng kỳ vọng riêng. Lưu vào `artifacts/<task>/<feature-id>/<run>/`, đặt tên theo vai trò như `before.png`, `after.png`, `http.log`, `verify.log`. Ghi commit, môi trường, dữ liệu thử, lệnh và mã thoát. Chỉ chia sẻ bản đã loại token, cookie, khóa và thông tin cá nhân. Không commit log thô.
4. Nếu hành vi lệch, giữ kỳ vọng và nêu điểm sai. Nếu không chạy được, ghi lý do, bước đã thử và việc cần để chạy lại. Dừng app thử, dọn fixture do phiên tạo.
5. Đính vào [PR](../.github/pull_request_template.md). Kiểm lại driver và map sau mỗi lần thay đổi giao diện, route hoặc hợp đồng. Với dự án thay đổi nhanh, nên rà hàng ngày.

## Biên nhận và độ tin cậy của phép kiểm

Dùng [quy trình kiểm theo HEAD](agent-workflow.md) và [phiếu bằng chứng](../templates/review-evidence.md) cho luồng cần truy vết. Một lượt `proof check` đạt chỉ chứng minh các biên nhận khớp điều kiện cơ học. Xác nhận riêng lệnh verify, hành vi trên ứng dụng, tác động và người kiểm. Khi thay driver hoặc luồng, kiểm một ca đúng và một ca cố ý sai trên fixture an toàn. Mở lại bằng chứng sau dọn môi trường.
