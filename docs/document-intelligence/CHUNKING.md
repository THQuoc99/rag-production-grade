# Chunk schema và source integrity

## Đang chạy baseline

document_pipeline sử dụng source canonical đã kiểm kiểu, mỗi con trong một source, split_pages900 ký tự/0overlap. Code/table row quá900 lỗi thay vì cắt, title/heading quá4096 lỗi. source_text[start:end] đúng body Unicode trước normalize. parent_id theo đường dẫn mục, mỗi revision có chunk ID/locator riêng, PDF trang vật lý; DOCX không có page giả.

Chunk hiện lưu doc_chunks(body,start_pos,end_pos,embedding,model), chunk_evidence(source_id,locator_json,parent_id,input_sha), source_units(source_text). Cache scoped tenant/KB/doc/profile/actual embedding input. Bảng lặp header/đơn vị. Profile bao gồm reader/splitter/hashmodel384.

Chưa có token_count thật, không đổi 900 ký tự thành nhãn384 token. FeatureHash không dùng tokenizer BGE, không claim HybridChunker. Canonical machine snapshot chưa có approved-content revision, việc chặn approved-only của pipeline DI còn thuộc DI-05/06.

## Đích DI-06

Chunk chỉ nhận approved canonical revision, không nhận binary. Schema đích giữ content và embedding_text riêng, content_hash, token_count từ tokenizer thực, parent/source_refs, processor/strategy/model version và quality status. Dùng section/table/code/FAQ-specific strategy, không cắt số/đơn vị/mã hoặc flatten bảng.

384 target/512 max child và1536/2048 parent/48overlap là cấu hình thử của Master, phải đo trên model/dataset trước chốt. Parent context expansion bounded, không trộn section hoặc tự embedding parent trùng. Nếu atomic block vượt budget phải xử lý theo strategy hoặc fail rõ, không truncate.

Đổi title/heading làm invalidation đúng đầu vào, permission đổi không chờ embed, OCR correction chỉ downstream vùng ảnh hưởng/neighbor dependencies. Model/config mới dùng staging cạnh bản cũ, đánh giá rồi switch nguyên tử, không trộn vector space.
