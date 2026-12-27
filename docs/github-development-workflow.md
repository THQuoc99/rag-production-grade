# Quy trình GitHub của rag-fastapi

## Mục tiêu

`dev` là nhánh tích hợp. Mọi nhánh chức năng đi qua Pull Request vào `dev`; chỉ một PR phát hành từ `dev` vào `main` mới đưa thay đổi lên nhánh ổn định. CI là kiểm tra tự động; reviewer là người đọc diff và bằng chứng, không được tính chính người viết thay đổi.

## Luồng chuẩn

```text
main → dev → feature/T-xxx-mo-ta → commit → push branch → Pull Request vào dev
                                  → CI xanh → reviewer độc lập approve → merge vào dev
dev → Pull Request phát hành → CI xanh + review → merge vào main
```

Tạo branch và gửi PR:

```powershell
git switch dev
git pull --ff-only origin dev
git switch -c feature/T-012-docx-table-order
git add <file>
git commit -m "fix: preserve DOCX table picture order"
git push -u origin feature/T-012-docx-table-order
```

Không push trực tiếp vào `dev` hoặc `main`. Một PR nên gắn một task hoặc một mốc, nêu phạm vi, tiêu chí nghiệm thu, lệnh đã chạy, kết quả thật, bằng chứng và phần chưa kiểm chứng.

### Tự động hóa bằng GitHub CLI

Sau khi `gh auth login` thành công, có thể dùng:

```powershell
gh auth status
git switch dev
git pull --ff-only origin dev
git switch -c feature/T-xxx-mo-ta
git push -u origin HEAD
gh pr create --base dev --head (git branch --show-current) --fill
```

PR phát hành dùng `gh pr create --base main --head dev`. Không lưu token trong repo; `gh auth` giữ credential trong kho bảo mật của máy.

Repo có sẵn `tools/github-workflow.ps1` để tránh gõ sai đích:

```powershell
gh auth login -h github.com -p https -w
.\tools\github-workflow.ps1 -Action new-branch -Task T-xxx -Description "mo ta ngan"
# sửa code, chạy test, git add/commit
.\tools\github-workflow.ps1 -Action open-pr -Task T-xxx
```

Script chỉ tạo branch, push commit hiện có và mở PR; không tự commit file chưa kiểm tra.

## CI hiện hành

`.github/workflows/checks.yml` chạy trên `push` và `pull_request`:

- `sqlite`: Python 3.12/3.13, unit/integration suite, evaluation và `scripts.check_repo`.
- `frontend`: Node 20, `npm ci` và `npm run build`.
- `postgres`: PostgreSQL 16/pgvector, migration kiểm thử, role hạn chế/RLS và test Documents riêng.

CI chỉ chứng minh các lệnh đã khai báo. Nó không thay reviewer độc lập, kiểm production, browser đầy đủ hoặc dữ liệu thật.

## Thiết lập bắt buộc trên GitHub

Trong `Settings → Branches` hoặc `Rules → Rulesets`, tạo luật cho cả `dev` và `main`:

1. Require a pull request before merging.
2. Require at least 1 approving review.
3. Dismiss stale approvals when new commits are pushed.
4. Require status checks to pass; chọn các job `sqlite`, `frontend`, `postgres`.
5. Require conversation resolution before merging.
6. Block direct pushes and force-pushes tới `dev` và `main`.
7. Giữ `CODEOWNERS` bật để thay đổi nhạy cảm được chuyển tới owner phù hợp.

Nếu chưa bật các luật này, file workflow vẫn chạy nhưng GitHub không ngăn được push trực tiếp hoặc merge khi thiếu approval.

## Trách nhiệm review

Người viết tự chạy test và tự review diff trước khi mở PR. Reviewer độc lập kiểm tra thay đổi, nơi gọi, tương thích ngược API 1.0, quyền/tenant, dữ liệu, security và bằng chứng theo task. Reviewer ghi `approve` hoặc `request changes` trong PR. Sau commit sửa, approval cũ phải được xem lại theo luật branch protection.

Với task rủi ro cao như quyền, tài liệu, OCR, AI hoặc storage, cần review sâu và không được đánh dấu hoàn tất chỉ từ self-review. Không merge khi CI đỏ, reviewer chưa approve hoặc còn phát hiện chưa có quyết định.

## Trạng thái áp dụng

Repo đã có workflow CI, PR template và `CODEOWNERS`. Branch protection/ruleset và người reviewer phải được bật/chỉ định trong GitHub Settings; không thể cấu hình chúng chỉ bằng commit trong repo.
