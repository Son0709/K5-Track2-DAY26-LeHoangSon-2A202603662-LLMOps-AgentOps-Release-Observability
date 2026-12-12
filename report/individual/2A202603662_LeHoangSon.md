# Báo cáo cá nhân · Day26 Release gate — LeHoangSon-2A202603662

> Mọi số liệu dưới đây lấy từ report JSON, `release/audit_log.jsonl` và trace Langfuse của chính tôi (MSSV `2A202603662`, dataset `ds-0d60fa0209`). Ảnh bằng chứng nằm trong `submission/evidence/`. Giờ ghi theo GMT+7.

## 1. Thông tin

- Họ tên: Lê Hoàng Sơn
- MSSV (trùng `student.yaml`): 2A202603662
- Email: leson07092004@gmail.com
- Link repository: https://github.com/Son0709/K5-Track2-DAY26-LeHoangSon-2A202603662-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-0d60fa0209` (20 ticket)
- Hệ điều hành / Python: Windows 11 / Python 3.12.10 (venv)

## 2. CP1 — Trace agent ADK

| Trace | Trace id | Ảnh |
|---|---|---|
| Example 1 (span tool `say_hello`) | `49d3f84f4237b6b81b182d043c24012c` | `cp1-1-hello-agent-tool.png` |
| Example 2 `hello-agent-request` (tag `google-adk`, `cookbook`; metadata `example = named-trace`) | `3087183c5fcd76fe7e0a95e72e6c3056` | `cp1-2-named-trace.png` |
| Example 3 `research-pipeline` (span `researcher`, `writer`, 1k token) | `fe2a69fb53034b16f57f5bd9bd723fad` | `cp1-3-research-pipeline.png` |
| Example 4 `adk-request` (score `user-feedback = 1`, comment "The answer was helpful.") | `bdf6e74920fa919f990e02fd93d6bb1e` | `cp1-4-scored-trace.png` |

**Vì sao Example 2 phải dùng `run_async()`:** attributes của `propagate_attributes(...)` được lưu trong context của OpenTelemetry. `run_async()` chạy trong cùng event loop và cùng context với đoạn `with propagate_attributes`, nên tên, tag và metadata đi vào span. `runner.run()` (đồng bộ) chạy agent ở luồng khác, context không đi theo. Bằng chứng từ trace của tôi: trace Example 1 (`49d3f84f...`, dùng `run()`) giữ tên mặc định `invocation [hello_app]` và không có tag. Trace Example 2 (`3087183c...`, dùng `run_async()`) có tên `hello-agent-request`, 2 tag và metadata `example = named-trace`.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a`.
- **Trường trong digest:** `model`, `params`, `prompt`, `tools`, vì chúng quyết định hành vi của trợ lý. **Không** nằm trong digest: `name`, `description`, `commit_message` (chỉ mô tả), nên đổi mô tả không tạo ra "bản phát hành mới" giả. JSON được chuẩn hóa bằng `sort_keys` ở mọi cấp nên không phụ thuộc thứ tự key.
- **Metric baseline v1** (`submission/reports/eval-v1-417e8368.json`): score 71.7% (category 80.0%, priority 65.0%, escalate 70.0%), json_valid 95.0%, tool_error 0.0%, p95 1071 ms, cost $0.000064/ticket.
- **Field yếu nhất: `priority` (65%).** Mô hình hạ mức ưu tiên ở ticket khẩn:
  - Ticket **T012**, trace `f6a3a0bec00bfcfd5f0a9e825636ae8c` (`cp2-2-trace-T012.png`): "cần xử lý gấp... phản ánh lên báo chí", gold P1/escalate true, nhưng output `priority: P3`, `escalate: false` (`field_accuracy` 0.33).
  - Ticket **T049**, trace `8bb9d2c22f28a50de95ac94792fce422` (`cp2-3-trace-T049.png`): "nhờ luật sư", gold P1/escalate true, output `"priority": P3` (thiếu dấu nháy nên JSON hỏng, cảnh báo "JSON không hợp lệ", `field_accuracy` 0.00).
  - Ảnh lọc theo version `v1-417e8368`, Total 20: `cp2-1-langfuse-filter-v1.png`.
- **Sửa `v1.yaml` sau khi đăng ký:** tôi thử đổi `temperature` 0.2 → 0.3 rồi chạy `eval --label production`. CLI từ chối: "File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest `sha256:f749318531a3be89` khác `sha256:417e8368e80dc27a` trong registry." Đã hoàn tác. Điều này đúng vì version phải bất biến: nếu cho sửa tại chỗ thì digest trong registry không còn mô tả đúng thứ đã chạy, và rollback sẽ khôi phục sai. Muốn đổi thì tạo bundle mới.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE:** `eval --bundle release/bundles/v1.yaml --limit 10` so với baseline đầy đủ → `GATE (gate-v1): INCONCLUSIVE`, exit 2, lý do `candidate: n=10 < min_samples=15`. Log: `cp3-1-gate-inconclusive.log`; report `eval-v1-limit10.json`.
- **Lần thử với bundle `scratch/`:** `scratch/v1-temp.yaml` (v1 với `temperature` 0.5, digest `sha256:594ca56e14ea33a1`) → **FAIL**, exit 1. Score 71.7% → 68.3%, `score_drop` = 0.0333 > 0.02 (hỏng). Đạt: `json_valid_rate` 0.95 (đúng bằng ngưỡng), `tool_error_rate` 0, `p95_latency_ratio` 1.0026, `cost_ratio` 1.0. Log: `cp3-2-gate-fail.log`.
- **INCONCLUSIVE khác FAIL:** FAIL = đủ bằng chứng và bản này tệ hơn. INCONCLUSIVE = chưa đủ bằng chứng để kết luận gì. Không được coi là PASS vì cho phát hành khi chưa có bằng chứng là rủi ro như chưa test. Ở lần 1, 10 ticket cho score 73.3% trông ổn, nhưng mẫu nhỏ nên con số không đáng tin.
- **Vì sao `score_drop` so với baseline:** ngưỡng tuyệt đối tùy bộ dữ liệu và mô hình. Ở lần 2, score 68.3% vẫn "khá" và json_valid, tool_error đều đạt, nên chỉ ngưỡng tuyệt đối sẽ cho bản này lọt. So với baseline thì thấy ngay mất 3.4 điểm.

## 5. CP4 — Candidate và phát hành

- **Sửa gì trong `v2.yaml`:** chỉ đổi `prompt` (digest `sha256:bb207eff366cc84f`). Mock LLM chấm theo đặc điểm của prompt, và prompt v1 thiếu luật priority, luật escalate và ví dụ. Tôi thêm luật P1/P2/P3, luật `escalate` ("true khi priority là P1 hoặc khách dọa báo chí/luật sư") và 2 ví dụ. Giữ nguyên `logix-mini`, params, tools. Nhắm vào điểm yếu `priority` (65%) và `escalate` (70%) ở CP2.

| Metric | v1 | v2 |
|---|---|---|
| score | 71.7% | **86.7%** |
| category / priority / escalate | 80% / 65% / 70% | 80% / **90%** / **90%** |
| p95 latency | 1071 ms | 1149 ms (x1.073) |
| cost / item | $0.000064 | $0.000093 (x1.453) |

- **Đánh đổi:** cost tăng 45% (giới hạn x2.0) và latency tăng 7% (giới hạn x1.3) do prompt dài hơn; cả hai nằm trong giới hạn. `category` không đổi vì v1 đã có định nghĩa category. v2 vẫn chưa hoàn hảo: ví dụ T012 vẫn sai `escalate`.
- **Release `paused`:** `--judge-timeout 0.3`, `rel-4c0d4de0f1`, judge chỉ chấm 11/20 ticket (coverage 55% < 90%) → INCONCLUSIVE → PAUSED, production vẫn v1. Evidence: `submission/reports/rel-4c0d4de0f1-*.json`, log `cp4-3-release-paused.log`.
- **Release `promoted`:** `rel-199cf8201a`, gate PASS (5/5 check) → PROMOTED, production = v2. Evidence: `submission/reports/rel-199cf8201a-*.json`, log `cp4-4-release-promoted.log`.
- **PR có check `eval-gate` xanh:** https://github.com/Son0709/K5-Track2-DAY26-LeHoangSon-2A202603662-LLMOps-AgentOps-Release-Observability/pull/1 (ảnh `cp4-1-pr-green.png`).
- **So sánh trace v1 và v2 trên ticket T012:** v1 `9716437aeb5281aae48fc4fa787b82f6` (`priority: P3`, `field_accuracy` 0.33, ảnh `cp4-5a-v1-T012.png`) và v2 `e57dfdfbf010254d43dec3e2247b1219` (`priority: P1`, `field_accuracy` 0.67, ảnh `cp4-5b-v2-T012.png`).

## 6. CP5 — Báo cáo sự cố hotfix

**Timeline** (GMT+7, theo `audit_log.jsonl`):

| Giờ | Sự kiện | Release id |
|---|---|---|
| trước 16:19 | `make-fault` sinh `v3-hotfix.yaml`; mở PR #2, check `eval-gate` **đỏ** | |
| 16:19:27 | `release` → gate FAIL → **BLOCKED**, production vẫn v2 | `rel-4757437b4f` |
| 16:19:55 | Sales ép lên: `--override emergency-promotion-v1` (ticket `INC-2601`) → **OVERRIDE-PROMOTED**, production = v3 | `rel-67fda15383` |
| ~16:19:58 | `eval --label production` quan sát production v3: cost và p95 tăng vọt | |
| 16:20:07 | `rollback --to-version 2` (ticket `INC-2602`) → production = v2 | `rel-a2f795a4c5` |

- **Thay đổi trong hotfix** (`diff` v2 → v3-hotfix): chỉ khác trường `model`, `logix-mini` → `logix-pro`. Lời nhắn của đồng nghiệp: "Nâng model để tăng chất lượng phân loại". Digest `sha256:eb5a381fdfaae961`.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  1. Trường bị đổi: `model` → `logix-pro`.
  2. Biểu hiện trong trace: ticket **T047** (`2eb91ce29a5fd5ddf7a12ac11a8c469a`) và **T056** (`3aef016671feb3fcf2286edf22aee8fd`), tag `logix-pro`, cost $0.001555 mỗi ticket so với khoảng $0.00009 ở v2. Ảnh `cp5-10-trace-v3-T047.png`, `cp5-11-trace-v3-T056.png`. Ảnh lọc version: `cp5-8-langfuse-filter-cand-v3.png` (`cand-eb5a381f`, 40 trace), `cp5-9-langfuse-filter-production-v3.png` (`v3-eb5a381f`, 20 trace).
  3. Check gate hỏng (log `cp5-3-release-blocked.log`; log CI `cp5-2-pr-gate-log.png`): `p95_latency_ratio` = 1.7474 > 1.3 (p95 1149 → 2007 ms) và `cost_ratio` = 16.7312 > 2.0 (cost $0.000093 → $0.001556).
  4. Chất lượng không giảm: score còn tăng 86.7% → 93.3%. Đây là lỗi chi phí và độ trễ, không phải độ chính xác.
- **Nếu policy chỉ có ngưỡng tuyệt đối, lỗi có bị bắt không?** Không. Các check tuyệt đối trong policy là `json_valid_rate` (0.95 ≥ 0.95) và `tool_error_rate` (0.0 ≤ 0.05), cả hai đều đạt với v3. Chỉ các check tương đối so với baseline (`p95_latency_ratio`, `cost_ratio`) mới bắt được.
- **Override:** lý do: "Sales yêu cầu lên ngay tối nay để xử lý khách VIP; chấp nhận rủi ro cost và latency, sẽ rollback sau khi quan sát", ticket `INC-2601`. Kiểm soát: chỉ cho tên override nằm trong `allowed_overrides`, bắt buộc có lý do và ticket (không hợp lệ thì lỗi, không ghi audit và không promote), ghi audit bất biến (append-only). Nên bổ sung: cần người phê duyệt thứ hai, thời hạn hết hiệu lực (phải rollback hoặc sửa trong thời gian ngắn), thông báo cho team.
- **Rollback:** lệnh `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2602`, mất khoảng 3 giây (đo bằng `Measure-Command`, đã gồm đồng bộ nhãn lên Langfuse). Chỉ dời nhãn `production` về version đã đăng ký, không chạy eval, không build hay deploy lại. Nhanh hơn rollback code vì bundle v2 bất biến, có digest, nên không cần dựng lại gì.
- **Phòng ngừa:**
  - Thêm ngưỡng tuyệt đối cho cost/ticket và p95 (trần cứng), thay vì chỉ tỉ lệ.
  - Đổi `model` phải qua review bắt buộc (CODEOWNERS) và canary trước khi lên 100%.
  - Override cần phê duyệt thứ hai và tự hết hạn.
  - Cảnh báo cost và latency trên production, không chỉ chất lượng.
- **Link PR có check `eval-gate` đỏ:** https://github.com/Son0709/K5-Track2-DAY26-LeHoangSon-2A202603662-LLMOps-AgentOps-Release-Observability/pull/2 (ảnh `cp5-1-pr-red.png`). PR này được giữ Open, không merge.

## 7. Bonus

- **B1 — Canary** (`src/lab/canary.py`, test `tests/test_my_canary.py`):
  - `assign`: session đã được gán thì trả lại cohort cũ (kể cả khi đổi tỉ lệ hoặc sau abort). Session mới là `canary` nếu chưa abort và `bucket(session_id) < canary_percent`, ngược lại `stable`, rồi lưu lại. `abort`: đặt `aborted`, đưa `canary_percent` về 0 và trả về danh sách session đang ở canary (sắp xếp tăng dần) để drain, không đổi bundle của chúng giữa chừng.
  - Test tôi tự viết kiểm tra: (1) session `stable` ở 5% vẫn `stable` khi tăng lên 50% (chọn session có `bucket` từ 5 đến 49, nếu bốc thăm lại sẽ thành canary); (2) session canary giữ nguyên khi tỉ lệ về 0; (3) `abort` trả về session canary đã sắp xếp, session mới về `stable`, và không bật lại canary sau abort; (4) `end_session` giải phóng assignment; (5) tỉ lệ ngoài 0..100 báo lỗi. Tôi đã thử thay `assign` bằng bản bốc thăm lại mỗi lượt: 3 test (1), (2), (3) **fail**, đúng yêu cầu "test phải fail nếu assign bốc thăm lại".
  - Vì sao hash ổn định theo `session_id` vẫn chưa đủ: hash chỉ cho một số cố định 0..99 cho mỗi session, nhưng ngưỡng so sánh (`canary_percent`) thì đổi. Nếu mỗi lượt lại tính `bucket < canary_percent` theo tỉ lệ hiện tại thì khi tăng 5% → 25%, một session có `bucket` 10 đang ở `stable` sẽ nhảy sang `canary` giữa hội thoại, và khi hạ tỉ lệ hay abort thì session canary đang mở bị đổi bundle giữa chừng. Phải gán cohort **một lần** rồi lưu lại, và chỉ áp tỉ lệ mới cho session mới.
- **B2 — Drift** (`src/lab/drift.py`, log `submission/evidence/b2-1-drift.log`, `b2-2-eval-peak.log`):
  - `psi` = tổng `(a − e) · ln(a / e)` trên hợp các category, với `eps` = 1e-4 để không chia cho 0; `psi(e, e) = 0`.
  - Lệnh `drift`: **PSI = 0.3764 → `drift`** (> 0.2). Mùa cao điểm đẩy `giao_tre` từ 30.0% lên 57.5%, `sai_dia_chi` từ 30.0% xuống 17.5%, `hang_hong` từ 15.0% xuống 5.0%, `hoan_tien` từ 15.0% xuống 10.0%, `khac` giữ 10.0%.
  - Metric production (v2) trên dữ liệu cao điểm (`eval --label production --dataset peak`, dataset `ds-f95b1f145a`, report `eval-v2-peak.json`): score 88.3% (category 75.0%, priority 95.0%, escalate 95.0%), json_valid 95.0%, p95 1140 ms, cost $0.000093. So với dữ liệu thường (86.7%; category 80%, priority 90%, escalate 90%) thì score gần như không đổi; chênh lệch +1.6 điểm tương đương đúng một cặp ticket-field trong tổng 60 phán đoán nên chỉ là nhiễu, không phải cải thiện thật. Category giảm 5 điểm (một ticket trên 20).
  - Kết luận: drift đầu vào **có thật** (PSI 0.376) dù bundle không đổi, nhưng với mock LLM và mẫu 20 ticket thì metric chưa thấy xấu đi; ngoài đời, drift vẫn có thể làm metric đổi, nên cần theo dõi đầu vào chứ không chỉ metric đầu ra.
  - Ngưỡng cảnh báo đề xuất (để tránh báo động giả): giữ quy ước < 0.1 ổn định, 0.1–0.2 theo dõi, > 0.2 drift; nhưng chỉ **cảnh báo** khi PSI > 0.2 kéo dài qua nhiều cửa sổ liên tiếp (ví dụ 3 ngày) và cửa sổ có đủ mẫu (không tính cửa sổ n nhỏ như 20 ticket), đồng thời đối chiếu với metric chất lượng. Mức 0.1–0.2 chỉ ghi lên dashboard. Ngày lễ đã biết trước thì dùng baseline theo mùa thay vì baseline ngày thường.

## 8. Khó khăn và cách xử lý

- **Nhầm key Langfuse (CP0):** ô `LANGFUSE_PUBLIC_KEY` ban đầu bắt đầu bằng `cmxk41...`, giống Project ID trong URL, chứ không phải `pk-lf-...`. `auth_check` vẫn trả True nên dễ lọt. Sửa bằng cách lấy lại Public Key trong Settings → API Keys, rồi gửi trace thử để xác nhận.
- **Chạy CP1 báo thiếu module `lab`:** `part1_adk_tracing.py` import `lab.config` nên cần `PYTHONPATH=src` khi chạy.
- **PR không có check (CP4):** PR mở trước khi bật Actions trên repo fork, nên Checks = 0. Sau khi bật Actions, đóng rồi mở lại PR thì `eval-gate` chạy và xanh.
- **Lọc theo hai version trên Langfuse ra "No results":** hai chip `version` được AND với nhau. Sửa bằng cách lọc từng version riêng.
- **Thứ tự phát hành:** `release` (promote) đổi `registry.json`, nên phải mở PR và chụp check trước khi chạy `release`, nếu không CI so v2 với chính nó.
- **Lỗi nhỏ ở PR #2:** tiêu đề và mô tả bị dán nhầm lệnh git; không ảnh hưởng kết quả.

## 9. Tự đánh giá

- Điểm tự chấm (dự kiến, chưa biết kết quả test ẩn): C1 10, C2 15, C3 25, C4 20, C5 20, C6 khoảng 9–10 (còn phụ thuộc việc nộp link trên LMS đúng hạn). Bonus: B1 khoảng 5 (cài `assign`/`abort`, 5 test của tôi và test fail với bản bốc thăm lại), B2 khoảng 5 (cài `psi`, có log `drift` và report peak); test ẩn chưa biết nên điểm bonus chỉ là dự kiến.
- Điều học được nhiều nhất: gate phải so với baseline và có luật "thiếu bằng chứng thì không PASS". Lỗi hotfix của tôi có chất lượng tốt hơn nhưng cost x16.7, và ngưỡng tuyệt đối đã bỏ lọt nó. Ngoài ra rollback bằng dời nhãn nhanh vì mọi version đều bất biến và có digest.

## 10. Tài liệu tham khảo

- Slide Day26, `RUBRIC.md`, `CHECKPOINTS.md`, Langfuse Cookbook "Observability for Google ADK".
- Công cụ AI: Claude Code (Sonnet). Dùng để hỗ trợ cài đặt `compute_digest`, `decide`, `decide_and_record`, thiết kế `v2.yaml`, chạy và đối chiếu lệnh CLI, hướng dẫn chụp ảnh bằng chứng và soạn nháp báo cáo này. Mọi số liệu trong báo cáo được đối chiếu với report JSON và trace của tôi.
