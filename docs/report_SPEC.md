# SPEC_report v2: Đặc tả Cấu trúc LaTeX & Quy ước Viết Báo cáo

> **Trạng thái:** 06/12/2026 (Code Freeze hoàn tất; đã rà soát đối chiếu với `SPEC.md`, `TODO.md`, `README.md`). **Chủ sở hữu:** Phi (trưởng nhóm).
> **Lưu trữ:** tài liệu quy ước viết báo cáo cho đợt nộp 09/12/2026; báo cáo đã được nộp. Các hạn, nhánh và phân công trong tài liệu là thông tin lịch sử, không phải hướng dẫn phát hành hiện hành.

> **Tài liệu tham chiếu:** `docs/SPEC.md` (hợp đồng kỹ thuật & mã `BRK`), `docs/TODO.md` (Phase 4 & mục 5), `docs/BREAKAGE_LOG/*.md`, `results/final_*.csv`, `README.md` (môi trường, số liệu dataset, giới hạn đã biết).

> **Nhánh làm việc gốc:** `report` (tách từ `main` sau mốc code freeze 06/12).

> **Hạn nộp giả định:** ~09/12/2026 (theo TODO); nếu thầy chốt khác, dời các mốc ở mục 5 theo tỷ lệ.

---

## 0. Mục tiêu & Nguyên tắc vàng (RG1–RG6)

Báo cáo Đồ án 2 kế thừa chuẩn trình bày của Đồ án 1 (Trường ĐH Khoa học Tự nhiên – ĐHQG TP.HCM, GVHD: TS. Lê Trung Hoàng, nhóm FMM), tập trung chứng minh **cách kiến trúc v1 bị phá vỡ khi mở rộng sang đánh giá theo thời gian (`UIRT` / `TemporalSplit`) và mô hình không dự đoán rating (`PopularityRecommender`)**, cùng cách khắc phục theo nguyên lý OOP/SOLID.

> Ký hiệu `RG` (Report Golden) dùng riêng cho các nguyên tắc dưới đây, để không nhầm với mã task `R4.1`–`R4.7` của `TODO.md`.

- **RG1. Cô lập quyền sở hữu tệp.** Mỗi thành viên chỉ chỉnh sửa các tệp `.tex`, `.bib` và thư mục ảnh được phân công ở Mục 2; không sửa đè tệp của người khác. Thấy lỗi ở chương người khác thì comment trong PR hoặc nhắn chủ sở hữu.
- **RG2. Không commit tệp biên dịch / tệp trung gian.** Tuyệt đối không đưa `.aux`, `.log`, `.bbl`, `.synctex.gz` và PDF biên dịch của `main.tex` lên Git trong suốt quá trình soạn thảo. **Ngoại lệ:** hình vector `.pdf` đặt trong `figures/<tên>/` (Mục 3.3) và bản PDF nộp bài cuối do Phi xuất.
- **RG3. Một nguồn sự thật cho số liệu (Single Source of Truth).** Mọi bảng biểu, biểu đồ và con số kết quả trong văn bản phải khớp 100% với `results/final_stratified.csv`, `results/final_temporal.csv` và `docs/BREAKAGE_LOG/*.md`. Số liệu về dataset và golden lấy từ `README.md` mục 1 và `SPEC.md` mục 7.
- **RG4. Bám sát thuật ngữ & ký hiệu của `SPEC.md`.** Không tự đặt tên mới cho lớp, hàm, tham số hoặc độ đo đã chốt ở v1/v2.
- **RG5. Chụp ảnh màn hình / trích dẫn traceback thật.** Mọi mục `BRK` đưa vào báo cáo phải đi kèm bằng chứng test đỏ từ `docs/BREAKAGE_LOG/<tên>.md`.
- **RG6. Thành viên tự chịu trách nhiệm nội dung chương của mình** và giải thích được toàn bộ số liệu, biểu đồ, UML trong chương đó khi vấn đáp.

---

## 1. Quy ước Git trên nhánh `report`

### 1.1 Cấu trúc nhánh & Pull Request

- **Nhánh tích hợp tài liệu:** `report` (đóng vai trò như `main` của báo cáo; chỉ merge qua PR, Phi review; PR của Phi do một thành viên khác review). Nhánh `report` **luôn biên dịch được** (tương đương "`main` luôn xanh" của SPEC mục 1): PR làm hỏng biên dịch thì không merge.
- **Nhánh cá nhân:** tạo từ `report` theo mẫu `feat/report-<tên>-<phần>` (đúng quy ước `feat/<module>-<mô-tả>` của SPEC mục 1), ví dụ: `feat/report-phat-data`, `feat/report-thai-eval`, `feat/report-hung-model`, `feat/report-phi-service`.
  - ⚠ **Không đặt tên dạng `report/<tên>-<phần>`:** Git không cho nhánh `report` và nhánh `report/...` cùng tồn tại (xung đột thư mục–tệp trong `refs/heads`, lỗi `cannot lock ref`).
- **Commit:** `report: <việc>` (theo mẫu `<module>: <việc>` của SPEC).
- **Quy mô PR:** mỗi PR gọn theo từng chương hoặc từng cụm hình UML, ưu tiên dưới ~300 dòng diff (không tính ảnh), chương dài thì tách PR theo mục; tiêu đề theo chuẩn `report(<chương>): <mô tả ngắn>`. Mô tả PR ghi rõ: chương/hình nào, đã biên dịch được chưa, đã đối chiếu số liệu chưa (RG3), mục `BRK` nào đã kèm traceback (RG5).
- **Trước khi mở PR:** tự biên dịch `main.tex` ở máy mình, không có lỗi và không có `Undefined reference` mới do phần của mình gây ra.

### 1.2 Cấu hình `.gitignore` bắt buộc trên nhánh `report`

Thêm vào `.gitignore` ở thư mục gốc của repository trước khi các thành viên tạo nhánh con:

```gitignore
# LaTeX build artifacts (nhánh report)
report/**/*.aux
report/*.log
report/*.out
report/*.toc
report/*.lof
report/*.lot
report/*.bbl
report/*.blg
report/*.fdb_latexmk
report/*.fls
report/*.synctex.gz
report/main.pdf
```

*(`report/**/*.aux` bao cả `chapters/*.aux` do `\include` sinh ra. Bản PDF hoàn chỉnh chỉ được xuất một lần ở bước chốt trước khi nộp (R4.7, xem Mục 5) thành `report/BaoCao_DoAn2_FMM.pdf`; nếu muốn lưu trong repo thì chỉ Phi commit đúng một lần tệp này.)*

## 2. Kiến trúc thư mục `report/` & Phân quyền sở hữu

Cấu trúc thư mục tách nhỏ các chương có nhiều người cùng viết (Service/CLI/Benchmark và Thực nghiệm) thành các tệp con độc lập để triệt tiêu xung đột khi merge. **Mỗi tệp có đúng một chủ sở hữu.**

```text
report/
├── main.tex                          # [CHỈ PHI SỬA] Khung lắp ráp toàn bộ báo cáo
├── preamble.tex                      # [CHỈ PHI SỬA] Khai báo package, font tiếng Việt, định dạng trang, môi trường hiển thị mã/traceback, lệnh \num
├── macros.tex                        # [CHỈ PHI SỬA] Lệnh tắt dùng chung (\code{}, \brk{}, \tbd{})
├── references.bib                    # [CHỈ PHI SỬA] Nguồn dùng chung (MovieLens, Cornac, MF, ...)
│
├── bib/                              # Nguồn riêng: mỗi người chỉ thêm vào file mang tên mình
│   ├── phat.bib
│   ├── thai.bib
│   └── hung.bib
│
├── chapters/
│   ├── 00_intro.tex                  # [Phi] Chương Mở đầu
│   ├── 01_data.tex                   # [Phát] Chương Data Layer v2
│   ├── 02_evaluation.tex             # [Thái] Chương Evaluation Layer v2
│   ├── 03_model.tex                  # [Hưng] Chương Model Layer v2
│   │
│   ├── 04_service_wrapper.tex        # [CHỈ PHI SỬA] Khung nối chương Service
│   ├── 04a_service_core.tex          # [Phi] App, Experiment, main.py, compare.py, hạ tầng kiểm thử (discovery)
│   ├── 04b_service_testing.tex       # [Phát] Kiểm thử compare.py & quy trình chạy thí nghiệm
│   │
│   ├── 05_breakage_log.tex           # [Phi] Chương Tổng hợp Nhật ký vỡ & sửa
│   │
│   ├── 06_experiments_wrapper.tex    # [CHỈ PHI SỬA] Khung nối chương Thực nghiệm (thứ tự: setup → 06a → 06b)
│   ├── 06_exp_setup.tex              # [Phát] Môi trường chạy & lưới thí nghiệm
│   ├── 06a_exp_evaluation.tex        # [Thái] Phân tích Stratified vs Temporal, unknown items
│   ├── 06b_exp_models.tex            # [Hưng] Phân tích MF vs Popularity vs ItemKNN
│   │
│   └── 07_conclusion.tex             # [Phi] Chương Kết luận & Giới hạn hệ thống
│
├── figures/                          # Mỗi người chỉ đặt ảnh trong thư mục mang tên mình (mỗi thư mục có .gitkeep)
│   ├── phi/                          # UML Service before/after, luồng CLI & compare.py
│   ├── phat/                         # UML Data before/after
│   ├── thai/                         # UML Evaluation before/after, biểu đồ model × split (X3.3)
│   └── hung/                         # UML Model before/after (+ hình bổ sung riêng cho 06b nếu cần)
│
└── tables/                           # Bảng LaTeX sinh từ results/final_*.csv
    ├── tbl_stratified.tex            # [Phát]
    └── tbl_temporal.tex              # [Phát]
```

Ghi chú phân quyền:

- Thái và Hưng chỉ `\input` / `\ref` hai bảng trong `tables/`; cần bảng riêng cho chương mình thì viết thẳng trong tệp chương của mình. Hình ở thư mục người khác (ví dụ biểu đồ của Thái dùng trong 06b) được **tham chiếu**, không sao chép sang thư mục của mình.
- Phát là chủ sở hữu `results/final_*.csv` (X3.2) nên giữ `tables/` và phần môi trường chạy (X3.1).
- Nguồn tài liệu tham khảo: khóa trích dẫn dạng `<họ tác giả><năm><từ khóa>` và **duy nhất trên toàn bộ các file `.bib`**; trước khi thêm, `grep` các file `.bib` khác để tránh trùng. Nguồn dùng chung do Phi thêm vào `references.bib`.

## 3. Quy ước soạn thảo LaTeX, Nhãn & Đồ họa

### 3.1 Quy tắc viết mã `.tex`

- **Không khai báo `\usepackage` trong tệp chương:** Cần thêm gói thư viện nào thì báo Phi thêm vào `preamble.tex`.
- **Ngắt dòng theo câu (Semantic Linebreaks):** Mỗi câu kết thúc bằng dấu chấm phải xuống dòng mới trong tệp `.tex` (không viết cả đoạn văn dài trên 1 dòng) để `git diff` hiển thị chính xác từng câu khi review.
- **Dùng macro thống nhất từ `macros.tex`:**
  - Tên lớp, hàm, thuộc tính, tham số CLI: dùng `\code{TemporalSplit}`, `\code{predicts\_rating}`, `\code{--split}` (nhớ escape dấu `_` thành `\_`).
  - Nhãn lỗi kiến trúc: dùng `\brk{BRK-1}`, `\brk{BRK-12}`.
  - Chỗ chưa hoàn thiện: dùng `\tbd{...}` (nổi bật trong PDF). **Không được còn sót `\tbd` khi Phi chốt bản cuối**; kiểm tra bằng `grep -rn "tbd" report/chapters`.
- **Traceback và đoạn mã:** trích **nguyên văn** từ `docs/BREAKAGE_LOG/<tên>.md` (không dịch, không sửa), đặt trong môi trường hiển thị mã do Phi cấu hình ở `preamble.tex`. Lưu ý các thông báo lỗi tiếng Việt bị test khóa (ví dụ "dạng", "không tồn tại", SPEC mục 0.2) phải hiển thị đúng dấu.

### 3.2 Quy tắc đặt nhãn (`\label`) & tham chiếu (`\ref`)

Mọi nhãn bắt buộc có tiền tố `<loại>:<tên_người>_<mô_tả>` để tránh trùng lặp trên toàn tài liệu. `<tên_người>` viết thường, không dấu: `phi`, `phat`, `thai`, `hung`.

| Loại đối tượng | Tiền tố | Ví dụ chuẩn |
| :--- | :--- | :--- |
| Chương / Mục con | `sec:<tên>_` | `\label{sec:thai_temporal_algo}` |
| Hình vẽ / UML / Biểu đồ | `fig:<tên>_` | `\label{fig:phat_uml_data_v2}` |
| Bảng biểu | `tab:<tên>_` | `\label{tab:hung_model_comparison}` |
| Công thức toán | `eq:<tên>_` | `\label{eq:thai_tu_formula}` |
| Thuật toán | `alg:<tên>_` | `\label{alg:thai_temporal_split}` |
| Đoạn mã / traceback | `lst:<tên>_` | `\label{lst:phat_brk01_traceback}` |

Hai bảng trong `tables/` thuộc Phát nên dùng nhãn `tab:phat_stratified`, `tab:phat_temporal`.

### 3.3 Quy chuẩn Hình ảnh & Bảng số liệu

- **Định dạng hình:** Ưu tiên vector `.pdf` (xuất từ Draw.io / PlantUML / Matplotlib) hoặc `.png` độ phân giải tối thiểu 300 DPI. Hình `.pdf` trong `figures/` là ngoại lệ được phép commit (RG2).
- **Đường dẫn chèn hình:** Luôn ghi đường dẫn tương đối từ `report/` kèm thư mục cá nhân, ví dụ: `\includegraphics[width=0.92\linewidth]{figures/hung/uml_model_after.pdf}`.
- **Sơ đồ UML Before/After:** Phải thể hiện rõ phần giữ nguyên của v1, phần mở rộng/thêm mới của v2, và mối quan hệ kế thừa/phụ thuộc (kèm chú thích thuộc tính/phương thức mới như `timestamps`, `predicts_rating`, `SPLIT_REGISTRY`, `MODEL_REGISTRY`).
- **Quy ước làm tròn số liệu:** Các chỉ số `Recall@10` và `NDCG@10` làm tròn đến **5 chữ số thập phân** (định dạng minh họa, không phải số thật: `0,01234 ± 0,00567`), thời gian `train_s` / `rank_s` làm tròn đến **3 chữ số thập phân** (giữ đồng nhất với Báo cáo Đồ án 1).
- **Dấu thập phân & hàng nghìn:** theo quy ước tiếng Việt đang dùng ở `README.md`/`SPEC.md`/`TODO.md`: dấu phẩy thập phân (`0,02276`), dấu chấm hàng nghìn (`100.836`). Trong `.tex` gõ số bằng `\num{0.02276}` / `\num{100836}` (Phi cấu hình `\num` ở `preamble.tex`) để không bị lỗi khoảng trắng sau dấu phẩy. Dấu chấm thập phân chỉ dùng trong code, tên cột và CSV.

### 3.4 Biên dịch

Biên dịch bằng `latexmk` chạy trong thư mục `report/`. Phi chốt engine (XeLaTeX / LuaLaTeX / pdfLaTeX) và ghi vào dòng đầu `preamble.tex` để cả nhóm dùng cùng một cấu hình; lệnh chuẩn: `latexmk -<engine> main.tex`.

## 4. Đặc tả nội dung bắt buộc từng chương (Khớp `SPEC.md` & `TODO.md`)

| Chương & Tệp | Người viết | Các nội dung & điểm kỹ thuật BẮT BUỘC phải có |
| :--- | :--- | :--- |
| **Mở đầu** `00_intro.tex` | **Phi** | • Bối cảnh nâng cấp từ v1 sang v2: chuyển từ đánh giá ngẫu nhiên trên explicit rating sang đánh giá theo thời gian (`UIRT` / `TemporalSplit`) và bổ sung mô hình không dự đoán rating. • Tóm tắt các giới hạn v1 đã tự nhận ở Đồ án 1 và cách v2 khai thác chúng để kiểm thử độ dẻo kiến trúc. • Cam kết tương thích ngược (`python main.py` không tham số giữ nguyên hành vi v1, khóa bằng golden test). |
| **Data Layer v2** `01_data.tex` | **Phát** | • Mở rộng định dạng UIRT (`int64` cho timestamp) trong `Reader.read()` và `movielens.load_feedback(fmt="UIRT")`. • Phân tích `\brk{BRK-1}` (`Reader._filter` unpack cứng 3 phần tử gây crash khi nhị phân hóa UIRT) và `\brk{BRK-10}` (`Dataset.__init__` có tham số `timestamps` nhưng bỏ qua âm thầm). • Bổ sung `Dataset.from_uirt()`, thuộc tính `has_timestamps`, bất biến thẳng hàng `len(timestamps) == num_ratings` và giữ nguyên `uir_tuple` 3 mảng. • Sơ đồ UML Data Layer Before/After. |
| **Evaluation Layer v2** `02_evaluation.tex` | **Thái** | • Thiết kế `TemporalSplit(BaseMethod)` (tính tất định, chia `t_u` tương tác muộn nhất của từng user vào test, giữ nguyên công thức `t_u` của v1) và `SPLIT_REGISTRY`. • Phân tích các điểm vỡ: `\brk{BRK-2}` (`_validate_records` hard-code 3 trường và bẫy dùng chung với `_evaluate`), `\brk{BRK-3}` (`BaseMethod.__init__` cấm `fmt != "UIR"`), `\brk{BRK-7}` (`evaluate()` ghi đè `diagnostics` và `unknown_item_interactions` luôn bằng 0), `\brk{BRK-9}` (`StratifiedSplit.split` unpack 3 trường; mục P2 E1.8), `\brk{BRK-11}` (`ranking_eval` làm mất `diagnostics`, sửa bằng `return_diagnostics`). • Chuẩn hóa `diagnostics` (6 khóa mới từ `build()` + 5 khóa cũ từ `_evaluate()`). • Sơ đồ UML Evaluation Layer Before/After. |
| **Model Layer v2** `03_model.tex` | **Hưng** | • Phân tách mô hình dự đoán rating và mô hình chỉ xếp hạng qua thuộc tính `predicts_rating` + guard trong `Recommender.rate()`, cùng việc `fit()` không còn đòi `min/max/global_mean` (`\brk{BRK-6}`). • Thiết kế `PopularityRecommender` (`predicts_rating = False`, công thức cộng thành phần phá vỡ thế hòa `1e-6 * (num_items - idx) / num_items` trên `float64`, hành vi với user lạ khác MF). • Sửa `Recommender.rank()` dùng `np.lexsort` cho tie-break ổn định (`\brk{BRK-5}`), **kèm kết quả chạy lại golden MF** — **phân tích rõ đánh đổi độ phức tạp từ $O(N+K\log K)$ ở v1 lên $O(N\log N)$ ở v2**. • `MODEL_REGISTRY`, `build_model()`, `ItemKNN` (đã hoàn thành, README ✅) cùng `\brk{BRK-8}` (tự lưu lịch sử user do `save()` bỏ `train_set`). • Sơ đồ UML Model Layer Before/After. |
| **Service, CLI & Benchmark** `04a_service_core.tex` `04b_service_testing.tex` | **Phi** & **Phát** | • **[Phi]** Sửa `App._train_and_load` nhận 3 hoặc 4 trường (`\brk{BRK-4}`); refactor `main.py` (`argparse`, `--split`, `--model`, `--seed`, `--factors`, `--test-size`) và `compare.py` dùng registry thay vì hard-code (`\brk{BRK-12}`). • **[Phi]** `Experiment.run()` nối dòng `diagnostics` vào chuỗi `output` (không sửa `Result`; ràng buộc `print` đúng 1 lần, không đổi kwargs của `evaluate()`; SPEC mục 6.3). • **[Phi]** Các cải tiến kỹ thuật trong `compare.py`: bổ sung kiểm tra ID mapping thực tế `CornacModel._verify_mapping` trong `CornacModel.fit` (ném `RuntimeError` nếu lệch; **không** nhắc tới `mapping_checks.json`, đó là ghi nhầm của báo cáo v1), ép biến môi trường thread (`OMP`/`OpenBLAS`/`MKL`/`NumExpr = 1`) trước `import numpy`, lazy import `cornac`, xuất CSV 13 cột kèm `diagnostics`. • **[Phi]** Hạ tầng kiểm thử (T0.8): lỗ hổng discovery của `unittest` (thiếu `__init__.py` trong các thư mục con của `tests/` nên 5 file test bị bỏ qua im lặng), cách khắc phục và số test baseline trước/sau (lấy từ log T0.8 / `phi.md`; con số 36 → 61 ở TODO mục 7 là của cả Phase 0, không riêng T0.8). • **[Phát]** Kiểm thử tự động `tests/test_compare.py` (D2.3) và quy trình vận hành lưới thí nghiệm. • **[Phi]** Sơ đồ UML Service/CLI Before/After. |
| **Nhật ký Vỡ & Sửa** `05_breakage_log.tex` | **Phi** | • Bảng tổng hợp toàn bộ mã `BRK-1` đến `BRK-12` (lớp/hàm vỡ, giả định ngầm của v1, nguyên lý SOLID/OOP bị vi phạm: SRP, OCP, LSP, ISP, DIP, Encapsulation; khớp bảng ở SPEC mục 8). • Trình bày chi tiết các tình huống vỡ tiêu biểu kèm đoạn traceback từ test đỏ trước khi sửa và bài học thiết kế lại kiến trúc. • Bài học chung: không test cũ nào của v1 bắt được `BRK` nào (SPEC mục 0.2 và 8), vì chúng nằm ở nơi v1 chưa có test; đó là lý do quy trình "test đỏ trước". |
| **Thực nghiệm** `06_exp_setup.tex` `06a_exp_evaluation.tex` `06b_exp_models.tex` | **Phát**, **Thái** & **Hưng** | • **[Phát]** Thiết lập môi trường chạy (CPU, RAM, phiên bản Python/NumPy/SciPy/Cornac; đối chiếu `README.md` mục 5 với log X3.1) và lưới thí nghiệm từ `results/final_*.csv` (nêu rõ đã chạy lưới đầy đủ ~48 lượt hay rút gọn 18 lượt, TODO mục 4); sinh `tables/tbl_stratified.tex`, `tables/tbl_temporal.tex`. • **[Thái]** So sánh `StratifiedSplit` vs `TemporalSplit`: biến động điểm số, tỷ lệ `n_unknown_dropped` và `evaluated_users`; lưu ý `TemporalSplit` tất định nên 3 seed chỉ phản ánh khác biệt khởi tạo MF (kiểm tra trong CSV: model tất định như Popularity/ItemKNN sẽ có SD = 0 trên temporal). • **[Hưng]** So sánh MF vs Popularity vs ItemKNN (Cornac MF chỉ là mốc đối chiếu cho MF, không thuộc protocol chính): MF có vượt qua baseline phổ biến không, đánh đổi chất lượng ranking và thời gian `train_s` / `rank_s`. • Kết quả bất lợi (MF thua baseline, điểm temporal thấp hơn) vẫn phải báo cáo trung thực (TODO mục 6). |
| **Kết luận & Giới hạn** `07_conclusion.tex` | **Phi** | • Tổng kết mức độ đáp ứng yêu cầu mở rộng kiến trúc của v2. • **Nhận xét phản biện "mùi thiết kế" (Code Smells) còn tồn tại từ v1:** 1. `eval_methods/base_method.py` import `Result` từ `experiment/result.py` (tầng Evaluation phụ thuộc ngược vào tầng Service). 2. `Recommender` không dùng `abc.ABC` / `@abstractmethod` mà chỉ ném `NotImplementedError` trong `score()`, nên lớp con quên override `score()` chỉ lỗi lúc runtime. • **Giới hạn hệ thống & hướng mở rộng:** chưa hỗ trợ cold-start cho user/phim mới (chỉ đánh giá warm-start); `TemporalSplit` chia theo thời gian từng user (chưa phải mốc cắt toàn cục) và chịu ảnh hưởng trùng timestamp; `App` gợi ý với `remove_seen=False` do checkpoint không lưu `train_set`; chỉ 3 seed (độ lệch chuẩn không phải khoảng tin cậy); rating chưa quan sát không có nghĩa là user không thích; đánh giá offline chưa đo diversity/novelty. |

## 5. Lịch chốt & Checklist nghiệm thu (Phase 4: 07/12 – 09/12)

- **Chủ Nhật 06/12 (tối, ngay sau code freeze):** Phi tạo nhánh `report` từ `main` và commit khung: `.gitignore` (Mục 1.2), `main.tex`, `preamble.tex`, `macros.tex`, `references.bib`, các tệp wrapper, thư mục `figures/<tên>/` và `bib/` (kèm `.gitkeep`). Sau đó các thành viên tạo nhánh cá nhân và có thể bắt đầu R4.1/R4.2.
- **Thứ Hai 07/12 (Tối):** Toàn bộ thành viên mở PR hoàn thành **R4.1 (UML Before/After)** và **R4.2 (bản nháp đầy đủ từng chương)** vào nhánh `report`.
- **Thứ Ba 08/12 (Tối):**
  - Phi hoàn tất **R4.3** (ghép hoàn chỉnh `main.tex`, thống nhất thuật ngữ, đánh số hình/bảng).
  - Cả nhóm thực hiện **R4.4** (soát chéo từng con số trong bảng/biểu đồ với `results/final_stratified.csv` và `results/final_temporal.csv`).
- **Thứ Tư 09/12 (Trước giờ nộp tối thiểu 3 giờ):**
  - Phi biên dịch bản cuối `report/BaoCao_DoAn2_FMM.pdf`, kiểm tra không còn lỗi `Undefined reference` (`??`), không còn `\tbd`, không tràn lề bảng hoặc vỡ font tiếng Việt.
  - Hoàn tất **R4.5 & R4.6** (chạy thử kịch bản demo 5 phút và luyện vấn đáp chéo theo từng layer).
  - **R4.7:** nộp bài, đừng để còn 4 phút 44 giây như đồ án 1.
- **Sau khi nộp (đề xuất):** Phi merge `report` vào `main` qua PR (vì `README.md` liệt kê `report/` trong cây thư mục của `main`) và gắn tag `v2.0-do-an-2` trên commit nộp, như `v1.0-do-an-1` ở đồ án 1.

### Definition of Done của một chương

1. PR đã được review và merge vào `report`.
2. `main.tex` biên dịch không lỗi; không `Undefined reference`/`??` do phần của mình; không còn `\tbd`.
3. Nhãn đúng tiền tố (Mục 3.2); hình nằm trong `figures/<tên>/`; không sửa tệp của người khác (RG1).
4. Số liệu đã soát với `results/final_*.csv` (RG3); mọi `BRK` nêu trong chương có traceback thật (RG5).
5. Người viết giải thích được chương trong 2 phút (RG6, tương ứng SPEC mục 10.6).
