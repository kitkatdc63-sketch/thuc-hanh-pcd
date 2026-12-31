# EduQuiz — Thực Hành Pháp Chế Dược (`thpcd`)

Ứng dụng ôn thi đơn file (`index.html`) được nhân bản từ bộ quy chuẩn gốc `duoc-lam-sang/index.html` (`eduquiz-clone-and-qa`), giữ nguyên đầy đủ giao diện Liquid Glass, đồng bộ Supabase cô lập theo khóa `thpcd:<uuid>`, hẹn giờ kép dạng viên thuốc nổi gọn gàng, ghi chú vẽ tay iPad, ma trận đặt lại theo chương/đã ghim, và **đường mở bổ sung câu hỏi kép**.

## Cấu trúc thư mục
- `index.html` — Web app đơn file hoàn chỉnh (tự sinh bởi `build_thpcd_web.py`).
- `questions_bank.json` — Ngân hàng câu hỏi **Bài 3 chuẩn `Tai_lieu_on_thi_Phap_che_Duoc.docx` (66 câu đã kiểm tra phản biện độc lập, 7 mục: `5-8-11-7-11-11-13`, đủ 6 dạng câu hỏi, đề chuẩn 45 câu / 45 phút, mốc `≤ 31/12/2025`)**.
- `questions_bank_core45.json` — Bản sao lưu gọn **45 câu** trước đó.
- `questions_bank_full.json` — Bản sao lưu đầy đủ **91 câu** ban đầu.
- `domain_content.json` — Thông tin môn học, 5 cấp bậc, 8 văn bản tra cứu (`Phím W`), máy tính dự trù lượng cần mua Mục 3, sổ tay 7 mục (`Phím H`).
- `build_thpcd_web.py` — Script build tái lập (cloning `../duoc-lam-sang/index.html`).

## 2 Cách bổ sung câu hỏi mới ("Đường mở")

### Cách 1: Thêm trực tiếp ngay trong web (`+ Câu hỏi` / Phím `Q`)
1. Bấm nút **`+ Câu hỏi`** ở cuối thanh Chương hoặc mở menu **Tiện ích → Bổ sung & Quản lý Câu hỏi**.
2. Chọn tab:
   - **Thêm câu lẻ**: Tạo nhanh câu `mcq`, `fill_blank`, `true_false_study`, hoặc `study`; bấm **`+ Tạo chương mới`** để mở thêm Bài 1, Bài 2, Bài 4...
   - **Nhập / Xuất JSON**: Nhập hàng loạt từ file `.json` hoặc dán trực tiếp JSON (`{ "chapters": [...], "questions": [...] }`); xuất file `questions_bank.json`.
   - **Đã thêm**: Xem, mở lại hoặc xóa các câu/chương tự bổ sung.
3. Toàn bộ câu tự thêm được lưu trong `localStorage` (`eduquiz_thpcd_custom_questions`, `eduquiz_thpcd_custom_chapters`) và tự động đồng bộ lên Supabase dưới khóa `thpcd:<uuid>`.

### Cách 2: Đóng gói cố định vào mã nguồn (`questions_bank.json` + rebuild)
1. Bấm **⬇️ Xuất toàn bộ `questions_bank.json`** (hoặc sửa trực tiếp file `questions_bank.json`).
2. Ghi đè `thuc-hanh-pcd/questions_bank.json`.
3. Chạy lệnh build lại:
   ```powershell
   python thuc-hanh-pcd\build_thpcd_web.py
   ```
4. Quét kiểm tra leak & kiểm thử trước khi đẩy GitHub / Vercel.
