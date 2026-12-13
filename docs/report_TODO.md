# TODO_report v2: Phân công, lịch và cut-line cho báo cáo (06/12 – 09/12)

> **Hôm nay:** 06/12/2026 (Chủ nhật, ngày code freeze). **Hạn nộp đã xác nhận:** 22:00 ngày 09/12/2026.
> **Lưu trữ (13/12/2026):** báo cáo đã nộp và các cổng G0–G7 đã đóng. B3.3/R4.6 vẫn để chưa hoàn thành trong bảng tiến độ; không có bằng chứng để đổi trạng thái mục đó.

> **Giờ nộp thật:** `T = 22:00 ngày 09/12/2026` *(mọi mốc "T−x" bên dưới tính từ đây.)*

> **Căn cứ:** `docs/report_SPEC.md` (cấu trúc, quy ước, nội dung bắt buộc), `docs/TODO.md` mục 5 (R4.1–R4.7), `docs/SPEC.md` mục 8, `README.md` mục 13.

> **Ký hiệu:** `B<n>.<m>` = task báo cáo (B0 = CN 06/12, B1 = Thứ Hai 07/12, B2 = Thứ Ba 08/12, B3 = Thứ Tư 09/12); cột *Liên kết* ghi task `R4.x` tương ứng ở `TODO.md`. `P0` bắt buộc · `P1` nên có · `P2` nếu dư thời gian · `h` = giờ ước lượng. Khi task thỏa *Definition of Done* (`report_SPEC.md` mục 5), đổi ô `[ ]` ở cột **Xong** thành `[x]`.

> Mọi giờ trong ngày (12:00, 21:00, ...) là **đề xuất**; mốc ràng buộc là các cổng G0–G7 ở mục 2.

---

## 1. Nguyên tắc tiến độ

- Chỉ còn ~3 ngày: **task ≤ 3,5 giờ**, PR gọn theo chương/cụm hình (`report_SPEC.md` mục 1.1), mở sớm thay vì dồn một lần.
- **Bị chặn quá 1 giờ thì báo ngay** (rút ngắn từ 3 giờ của `TODO.md` vì thời gian còn rất ít). Họp 10 phút mỗi tối: CN 22:00, Thứ Hai 21:00, Thứ Ba 19:30.
- Không viết thêm nội dung sau mốc **report freeze (G5)**; chỉ sửa lỗi biên dịch và số liệu sai.
- **Không bao giờ cắt:** nội dung bắt buộc ở `report_SPEC.md` mục 4, UML Before/After, bảng `BRK-1…12` kèm traceback thật, số liệu khớp CSV, nộp đúng giờ.

---

## 2. Cổng tiến độ (gate)

| Cổng | Thời điểm | Điều kiện đạt | Người chốt |
|---|---|---|---|
| **G0** | CN 06/12, 22:00 | Nhánh `report` có khung, **biên dịch sạch** (kể cả đoạn traceback có chữ "dạng"); cả nhóm đã có nhánh cá nhân | Phi |
| **G1** | Thứ Hai 07/12, 12:00 | 4 PR UML + PR `tables/` đã mở (Phi merge được trước 14:00) | Phi |
| **G2** | Thứ Hai 07/12, 21:00 | **Mọi PR chương đã mở** (bản nháp đầy đủ, có thể còn `\tbd` ở chỗ phụ) | Mỗi người |
| **G3** | Thứ Ba 08/12, 12:00 | Mọi PR đã merge vào `report`; `report` biên dịch sạch | Phi |
| **G4** | Thứ Ba 08/12, 22:00 | R4.3 + R4.4 xong; lỗi tìm được đã sửa và merge | Phi + cả nhóm |
| **G5** | Thứ Tư 09/12, 16:00 (T−6h) | **Report freeze**: ngừng viết thêm | Phi |
| **G6** | Thứ Tư 09/12, 19:00 (T−3h) | Bản PDF cuối `report/BaoCao_DoAn2_FMM.pdf` đã biên dịch và qua checklist mục 7 | Phi |
| **G7** | Thứ Tư 09/12, 21:00 (T−1h) | **Đã nộp** và xác nhận nộp thành công (còn dư 1 giờ, không lặp lại "4 phút 44 giây") | Phi |

Phụ thuộc chính:

```text
B0.2 khung biên dịch (Phi, G0) ─┬─► mọi nhánh cá nhân biên dịch được
B0.4 traceback đủ (mỗi người) ──┴─► các chương có BRK
UML (G1) + tables/ của Phát (G1) ─► hình/bảng được \ref và \input trong chương
Chương (G2) ─► review ─► merge (G3) ─► R4.3 ghép ─► R4.4 soát chéo ─► sửa (G4)
         ─► freeze (G5) ─► PDF cuối (G6) ─► nộp (G7)
```

---

## 3. Task chi tiết

### Phase B0: Chủ nhật 06/12 (khung & chuẩn bị), hạn G0 lúc 22:00

| Xong | ID | Việc | Owner | P | h | Liên kết |
|---|---|---|---|---|---|---|
| [x] | B0.1 | Xác nhận `main` xanh (full test) và code freeze; tạo nhánh `report` từ `main`; commit `.gitignore` (`report_SPEC` 1.2, nhớ `report/**/*.aux`) | Phi | P0 | 0,25 | |
| [x] | B0.2 | **Dựng khung biên dịch** (ai cũng bị chặn nếu thiếu): `main.tex` (trang bìa: tên đề tài, FMM team, 4 MSSV, GVHD TS. Lê Trung Hoàng, lấy từ README mục 13; mục lục; danh mục hình/bảng; tài liệu tham khảo), `preamble.tex` (chốt engine + font tiếng Việt, `\num` dấu phẩy/dấu chấm nghìn, môi trường hiển thị code/traceback), `macros.tex` (`\code`, `\brk`, `\tbd`), `references.bib`, `bib/*.bib` rỗng, 2 tệp wrapper, **stub cho mọi `chapters/*.tex`** (chỉ `\section` + nhãn `sec:<tên>_…` + `\tbd`), `figures/<tên>/.gitkeep`. **Biên dịch thử sạch**, kèm một đoạn traceback chứa chữ có dấu ("dạng", "không tồn tại") | Phi | P0 | 2,5 | R4.3 (một phần) |
| [x] | B0.3 | Nhắn cả nhóm: tên nhánh `feat/report-<tên>-<phần>`, lệnh biên dịch, các cổng G0–G7; **điền giờ T** | Phi | P0 | 0,25 | |
| [x] | B0.4 | Soát `docs/BREAKAGE_LOG/<tên>.md` của mình: mỗi BRK sẽ đưa vào chương phải có test đỏ + traceback nguyên văn. Thiếu thì tái hiện ngay: checkout commit ngay trước PR sửa (hoặc tag `v1.0-do-an-1`), chạy lại test đỏ, dán traceback vào log. BRK nào không tái hiện được thì chỉ nêu trong bảng tổng hợp, không đưa vào phân tích chi tiết (RG5) | Mỗi người | P0 | 0,5 | X3.5, RG5 |
| [x] | B0.5 | Tạo nhánh cá nhân từ `report` (sau G0), kéo khung, biên dịch thử | Mỗi người | P0 | 0,25 | |
| [x] | B0.6 | UML Service/CLI Before/After → `figures/phi/` (làm tối CN để dồn tải khỏi Thứ Hai) | Phi | P0 | 2 | R4.1 |

### Phase B1: Thứ Hai 07/12 (viết chương), G1 lúc 12:00 và G2 lúc 21:00

**Phát (Data + Thực nghiệm setup + Test)**

| Xong | ID | Việc | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|
| [x] | B1.1 | UML Data Before/After → `figures/phat/` | P0 | 2 | G1 | R4.1 |
| [x] | B1.2 | `tables/tbl_stratified.tex`, `tbl_temporal.tex` sinh từ `results/final_*.csv`: cột `split, model, factors, Recall@10 ± SD, NDCG@10 ± SD, train_s, rank_s, evaluated_users, n_unknown_dropped` (không dùng cả 13 cột để khỏi tràn lề); làm tròn 5/3 chữ số; nhãn `tab:phat_stratified`, `tab:phat_temporal`. *(Tùy chọn: lưu script sinh bảng ở `tables/gen_tables.py`.)* **Thái và Hưng chờ bảng này** | P0 | 1,5 | G1 | R4.2, RG3 |
| [x] | B1.3 | `01_data.tex`, phần A: UIRT, `Reader.read`, `movielens.load_feedback`, `Dataset.from_uirt`, `has_timestamps`, bất biến (`report_SPEC` mục 4) | P0 | 2 | G2 | R4.2 |
| [x] | B1.4 | `01_data.tex`, phần B: `\brk{BRK-1}`, `\brk{BRK-10}` kèm traceback từ `phat.md` | P0 | 1,5 | G2 | R4.2 |
| [x] | B1.5 | `06_exp_setup.tex`: CPU/RAM/phiên bản Python-NumPy-SciPy-Cornac (từ log X3.1, đối chiếu README mục 5), lưới đã chạy (đầy đủ ~48 lượt hay rút gọn 18 lượt), cột CSV | P0 | 1,5 | G2 | R4.2, X3.1 |
| [x] | B1.6 | `04b_service_testing.tex`: `tests/test_compare.py`, quy trình vận hành lưới thí nghiệm | P0 | 2 | G2 | R4.2, D2.3 |

**Thái (Evaluation + so sánh 2 split)**

| Xong | ID | Việc | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|
| [x] | B1.7 | UML Evaluation Before/After → `figures/thai/` | P0 | 2 | G1 | R4.1 |
| [x] | B1.8 | `02_evaluation.tex`, phần A: `TemporalSplit` (thuật toán, `t_u`, bất biến), `SPLIT_REGISTRY`, chuẩn hóa `diagnostics` (6 khóa mới + 5 khóa cũ) | P0 | 2,5 | G2 | R4.2 |
| [x] | B1.9 | `02_evaluation.tex`, phần B: `\brk{BRK-2}`, `-3`, `-7`, `-9` (P2, nêu rõ), `-11` kèm traceback từ `thai.md` | P0 | 2 | G2 | R4.2 |
| [x] | B1.10 | `06a_exp_evaluation.tex`: Stratified vs Temporal (điểm số, `n_unknown_dropped`, `evaluated_users`; nêu rõ Temporal tất định nên 3 seed chỉ khác khởi tạo MF). Đưa biểu đồ X3.3 vào `figures/thai/` nếu chưa có | P0 | 3 | G2 | R4.2, X3.3-3.4 |
| [x] | B1.11 | Review PR của Phi: UML Service và `04a_service_core.tex` | P0 | 0,5 | tối | |

**Hưng (Model + so sánh model)**

| Xong | ID | Việc | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|
| [x] | B1.12 | UML Model Before/After → `figures/hung/` | P0 | 2 | G1 | R4.1 |
| [x] | B1.13 | `03_model.tex`, phần A: `predicts_rating` + guard `rate()`, `PopularityRecommender` (công thức tie-break `float64`, user lạ), `MODEL_REGISTRY`/`build_model()`, `ItemKNN` | P0 | 2,5 | G2 | R4.2 |
| [x] | B1.14 | `03_model.tex`, phần B: `\brk{BRK-5}` (`lexsort`, **đánh đổi O(N+K log K) → O(N log N)**, kết quả chạy lại golden MF), `\brk{BRK-6}`, `\brk{BRK-8}` kèm traceback từ `hung.md` | P0 | 2,5 | G2 | R4.2 |
| [x] | B1.15 | `06b_exp_models.tex`: MF vs Popularity vs ItemKNN (Cornac MF là mốc đối chiếu), chất lượng ranking vs `train_s`/`rank_s`; báo cáo trung thực kể cả kết quả bất lợi | P0 | 3 | G2 | R4.2, X3.4 |
| [x] | B1.16 | Review PR của Phi: `00_intro.tex` và khung biên dịch | P0 | 0,5 | tối | |

**Phi (Service + Mở đầu + Review)**

| Xong | ID | Việc | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|
| [x] | B1.17 | `04a_service_core.tex`: `\brk{BRK-4}`, `\brk{BRK-12}`; `main.py`/`argparse`; `Experiment.run()` nối diagnostics; `compare.py` (registry, `_verify_mapping`, thread = 1 trước `import numpy`, lazy import, CSV 13 cột); hạ tầng kiểm thử T0.8 (discovery `__init__.py`). **Không nhắc `mapping_checks.json`** | P0 | 3 | G2 | R4.2 |
| [x] | B1.18 | `00_intro.tex`: bối cảnh v1 → v2, giới hạn v1 đã tự nhận, cam kết tương thích ngược (golden) | P0 | 1,5 | G2 | R4.2 |
| [x] | B1.19 | **Review + merge PR UML và `tables/`** (kiểm: biên dịch, nhãn, đúng thư mục sở hữu, hình đọc được); ≤ 30 phút/PR | P0 | 1 | 14:00 | |
| [x] | B1.20 | **Review PR chương** sau G2 theo checklist `report_SPEC` mục 5 (DoD): biên dịch, nhãn, `\tbd`, số liệu mẫu 3–5 con số, đúng thuật ngữ SPEC; ≤ 30 phút/PR; comment để tác giả sửa sáng Thứ Ba | P0 | 2,5 | 23:30 | |

### Phase B2: Thứ Ba 08/12 (merge, ghép, soát chéo), G3 lúc 12:00 và G4 lúc 22:00

| Xong | ID | Việc | Owner | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|---|
| [x] | B2.1 | Sửa PR theo comment của Phi, push (trước 11:00) | Mỗi người | P0 | 1 | 11:00 | |
| [x] | B2.2 | `05_breakage_log.tex`: bảng `BRK-1…12` theo SPEC mục 8 (lớp/hàm vỡ, giả định ngầm, SRP/OCP/LSP/ISP/DIP/Encapsulation), 2–3 tình huống tiêu biểu **dùng `\ref` tới chương đã có, không chép lại**, bài học "test cũ của v1 không bắt được BRK nào" | Phi | P0 | 2 | 10:00 | X3.5 |
| [x] | B2.3 | `07_conclusion.tex`: tổng kết, 2 code smell (Evaluation import `Result`; `Recommender` không phải ABC), giới hạn & hướng mở rộng (`report_SPEC` mục 4) | Phi | P0 | 1,5 | 11:30 | |
| [x] | B2.4 | **G3:** review lần cuối, merge mọi PR còn lại; `report` biên dịch sạch | Phi | P0 | 0,5 | 12:00 | |
| [x] | B2.5 | **R4.3 ghép báo cáo:** thống nhất thuật ngữ theo SPEC (RG4), đánh số hình/bảng, xóa `??` và `\tbd`, kiểm tra lề bảng, mục lục, tài liệu tham khảo, các `\ref` chéo giữa chương | Phi | P0 | 4 | 16:30 | R4.3 |
| [x] | B2.6 | **R4.4 soát chéo số liệu** theo bảng mục 4: mọi con số/hình/UML đối chiếu `results/final_*.csv`, `docs/BREAKAGE_LOG/*.md`, README mục 1 và SPEC mục 7; không phát hiện sai lệch số liệu cốt lõi; số liệu bảng và các tỷ lệ so sánh khớp CSV | Chéo | P0 | 2 | 19:00 | R4.4 |
| [x] | B2.7 | Sửa lỗi từ R4.4 (PR nhỏ, đúng tệp của mình), Phi merge | Chủ chương | P0 | 1 | G4 | |
| [ ] | B2.8 | Viết kịch bản demo 5 phút: stratified → temporal → Popularity vs MF, kèm đoạn "đây là chỗ v1 vỡ" | Phi | P0 | 1 | 21:00 | R4.5 |
| [x] | B2.9 | Spot-check lần cuối: chọn ngẫu nhiên 10 con số trong bản đã ghép, đối chiếu CSV; 10/10 giá trị tổng hợp ở hai bảng khớp CSV sau quy tắc làm tròn | Phi | P0 | 0,5 | G4 | R4.4 |

### Phase B3: Thứ Tư 09/12 (đóng gói và nộp), G5 lúc 16:00, G6 lúc 19:00, G7 lúc 21:00

| Xong | ID | Việc | Owner | P | h | Hạn | Liên kết |
|---|---|---|---|---|---|---|---|
| [x] | B3.1 | Sửa nốt lỗi còn lại và merge; **G5 report freeze** | Chủ chương, Phi | P0 | 1 | 16:00 | |
| [x] | B3.2 | Chạy thử demo 5 phút trên **máy thứ hai** (các lệnh `main.py`/`compare.py` bản nhỏ), ghi thời gian từng bước | Phát | P0 | 1 | 18:00 | R4.5 |
| [ ] | B3.3 | Luyện vấn đáp chéo: mỗi người trả lời 3 câu về chương mình và 1 câu về chương người khác (số liệu, UML, BRK) | Cả nhóm | P0 | 1 | 18:00 | R4.6, RG6 |
| [x] | B3.4 | **G6:** biên dịch bản cuối `report/BaoCao_DoAn2_FMM.pdf`, chạy checklist mục 7 | Phi | P0 | 1,5 | 19:00 | |
| [x] | B3.5 | Đọc **từng trang PDF** (không chỉ đọc log) để bắt lỗi hiển thị: hình mờ, bảng tràn, chữ vỡ, trang trống | Phát | P0 | 1 | 20:00 | |
| [x] | B3.6 | **G7:** nộp, tải lại/ chụp màn hình xác nhận đã nộp | Phi | P0 | 0,5 | 21:00 | R4.7 |
| [x] | B3.7 | Sau nộp: PR merge `report` vào `main`; tag `v2.0-do-an-2` trên commit nộp | Phi | P2 | 0,5 | sau 22:00 | |

---

## 4. Soát chéo R4.4 (không tự soát chương mình)

| Người soát | Soát chương/tệp của | Đối chiếu với |
|---|---|---|
| **Phát** | `02_evaluation`, `06a_exp_evaluation` (Thái); `05_breakage_log` (Phi) | CSV, SPEC mục 4, mục 8, `thai.md` |
| **Thái** | `03_model`, `06b_exp_models` (Hưng); `04a_service_core` (Phi) | CSV, SPEC mục 5, mục 6, `hung.md`, `phi.md` |
| **Hưng** | `01_data`, `06_exp_setup`, `04b_service_testing`, `tables/` (Phát); `00_intro`, `07_conclusion` (Phi) | CSV, README mục 1, 5, 11, `phat.md` |
| **Phi** | Spot-check cuối (B2.9) và tính nhất quán toàn bản ghép | CSV |

---

## 5. Cân tải (ước lượng, giờ)

| Người | CN 06/12 | Thứ Hai | Thứ Ba | Thứ Tư | Tổng |
|---|---|---|---|---|---|
| **Phi** | 5,5 | 8 | 10,5 | 3,5 | **~27,5** |
| Phát | 0,75 | 10,5 | 3 | 3 | ~17 |
| Thái | 0,75 | 10 | 3 | 1 | ~15 |
| Hưng | 0,75 | 10,5 | 3 | 1 | ~15 |

Phi là **nút cổ chai** (viết 4 chương, giữ khung, review mọi PR). Cách giảm:

- Review có thời hạn ≤ 30 phút/PR và dùng checklist DoD, không đọc lại toàn bộ nội dung kỹ thuật (đã có soát chéo R4.4).
- Làm sớm phần ít phụ thuộc (khung, UML Service tối CN; `04a` và `00_intro` trong ngày Thứ Hai).
- **Dự phòng:** nếu tối Thứ Hai Phi đã trễ hơn 2 giờ, chuyển nháp `07_conclusion.tex` cho Thái (nội dung đã liệt kê sẵn ở `report_SPEC` mục 4, Phi chỉ chỉnh) và chuyển việc chạy thử demo cho Phát (đã có B3.2).

---

## 6. Cut-line (nếu trễ)

| Mốc trễ | Hành động |
|---|---|
| Hết ngày CN chưa xong B0.2 | Phi chỉ dựng khung tối thiểu (bìa, `\input` các chương, `\code`/`\brk`/`\tbd`); các phần còn lại (`\num`, môi trường traceback, bib) bổ sung trong sáng Thứ Hai. Mọi người cứ viết `.tex` thuần, biên dịch sau |
| 21:00 Thứ Hai chưa mở PR chương | Mở **PR nháp ngay** với phần đã có, chỗ thiếu để `\tbd`; hoàn thiện nốt trước 11:00 Thứ Ba |
| 12:00 Thứ Ba còn PR chưa merge | Phi ghép bản hiện có; chương thiếu chỉ giữ **nội dung bắt buộc** (`report_SPEC` mục 4), bỏ phần P1/P2 |
| Hết Thứ Ba chưa kịp R4.4 đầy đủ | Soát theo thứ tự: `tables/` → `06a`/`06b` → `02`/`03` → còn lại. Các con số trong bảng và kết luận là ưu tiên cao nhất |
| Sau G5 (freeze) | Chỉ sửa lỗi biên dịch hoặc số sai; **không thêm nội dung** |

Thứ tự cắt khi thiếu thời gian: **P2 trước** (script sinh bảng, tag, phụ lục, hình bổ sung), rồi **P1** (biểu đồ X3.3 thay bằng bảng; UML chỉ vẽ các lớp thay đổi; `04b` viết ngắn gọn). Không cắt nội dung P0 ở mục 1.

---

## 7. Checklist PDF cuối (G6)

- [x] Không còn `??` (`Undefined reference` / `Undefined citation`); không còn `\tbd`.
- [x] Font tiếng Việt đúng ở thân bài, bảng, chú thích hình, traceback.
- [x] Bảng không tràn lề; hình UML đọc được khi in (≥ 300 DPI hoặc vector).
- [x] Trang bìa đủ: tên đề tài, FMM team, 4 MSSV, GVHD; mục lục, danh mục hình/bảng đúng.
- [x] Mỗi `BRK` được phân tích chi tiết đều có traceback thật; bảng tổng hợp đủ `BRK-1…12`.
- [x] Chọn ngẫu nhiên 10 con số đối chiếu lại `results/final_*.csv`; làm tròn 5/3 chữ số, dấu thập phân thống nhất.
- [x] Có trích dẫn MovieLens (Harper & Konstan, 2015); tài liệu tham khảo đủ.
- [x] Thuật ngữ khớp SPEC (`TemporalSplit`, `predicts_rating`, `SPLIT_REGISTRY`, `MODEL_REGISTRY`, ...).
- [x] PDF mở được trên máy thứ hai; tên tệp `BaoCao_DoAn2_FMM.pdf`; kích thước hợp lý.

---

## 8. Rủi ro

| Rủi ro | Mức | Cách giảm |
|---|---|---|
| Khung biên dịch trễ, mọi người bị chặn | Cao | B0.2 là việc đầu tiên của Phi; cut-line ở mục 6; mọi người viết `.tex` thuần trước |
| Phi quá tải (viết + review + ghép) | Cao | Mục 5: review có thời hạn, làm sớm, dự phòng chuyển `07` và demo |
| Cả nhóm bận đồ án khác, dồn việc về cuối | Cao | Task ≤ 3,5 giờ; PR UML/tables mở sớm (G1); họp 10 phút mỗi tối; báo bị chặn sau 1 giờ |
| Số liệu trong chương lệch CSV | Cao | `tables/` làm từ CSV (một chủ); R4.4 soát chéo; B2.9 spot-check |
| BRK thiếu traceback thật khi viết | Trung bình | B0.4 tái hiện sớm từ commit trước khi sửa; BRK không tái hiện được thì chỉ vào bảng tổng hợp |
| Vỡ font/chữ có dấu trong traceback | Trung bình | G0 yêu cầu biên dịch thử đoạn có "dạng", "không tồn tại" (thông báo bị test khóa) |
| `Undefined reference` do tham chiếu chéo chương chưa merge | Trung bình | Stub của Phi khai sẵn nhãn `sec:<tên>_…`; chỉ `\ref` nhãn đã có trên `report`, chưa có thì `\tbd` |
| Bảng từ CSV tràn lề | Trung bình | B1.2 chọn tập cột gọn; Phát đọc PDF từng trang (B3.5) |
| UML lệch code sau freeze | Thấp | Code đã freeze; nếu có sửa lỗi chặn demo, Phi báo ngay chủ layer cập nhật UML |
| Nhánh `report` hỏng biên dịch do merge nhiều PR | Trung bình | Chỉ merge PR biên dịch được; Phi biên dịch sau mỗi lần merge |
| Phát sinh việc hỏi vấn đáp không trả lời được | Cao | B3.3 luyện chéo; RG6 |
| Nộp sát giờ | Cao | G6 ở T−3h, G7 ở T−1h; giữ 1 giờ dự phòng |

---

## 9. Bảng tiến độ (Phi cập nhật mỗi tối)

| Cổng / Việc | Trạng thái | Ghi chú |
|---|---|---|
| G0: khung biên dịch (B0) | ✅ | |
| G1: UML ×4 + `tables/` (12:00 Thứ Hai) | ✅ | |
| G2: mọi PR chương đã mở (21:00 Thứ Hai) | ✅ | |
| G3: mọi PR đã merge (12:00 Thứ Ba) | ✅ | |
| R4.3: ghép báo cáo | ✅ | |
| R4.4: soát chéo số liệu | ✅ | Đã đối chiếu CSV, README/SPEC, bảng và nhật ký; không phát hiện sai lệch cốt lõi |
| G4: lỗi đã sửa (22:00 Thứ Ba) | ✅ | |
| R4.5: kịch bản demo + chạy thử máy thứ hai | ✅ | Xong chạy thử máy thứ hai |
| R4.6: luyện vấn đáp chéo | ⬜ | |
| G5: report freeze (T−6h) | ✅ | |
| G6: PDF cuối + checklist (T−3h) | ✅ | |
| G7 / R4.7: đã nộp (T−1h) | ✅ | |
| Sau nộp: merge `report` → `main`, tag | ✅ | P2 |
