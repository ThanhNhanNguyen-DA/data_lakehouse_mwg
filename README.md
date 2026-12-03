# Kho dữ liệu báo cáo tài chính Thế Giới Di Động (MWG)

Dự án này lấy các báo cáo tài chính do chính MWG công bố, biến chúng thành những con số có thể tra cứu, rồi hiển thị
lên biểu đồ. Toàn bộ dùng công cụ miễn phí và chạy trên một chiếc laptop.

## Vì sao cần dự án này?

MWG đăng báo cáo dưới dạng PDF. Cả 52 báo cáo tài chính trong kho đều là **ảnh chụp trang giấy**: mắt người đọc được,
nhưng máy tính không thể tính toán hay vẽ biểu đồ từ đó. Muốn xem doanh thu 10 năm, bạn phải mở hàng chục file và gõ
lại từng số.

Dự án làm việc đó thay bạn. Quan trọng hơn, nó **kiểm tra từng con số** trước khi cho lên biểu đồ. Số nào chưa kiểm
chứng được thì để trống, không đoán.

## Dữ liệu đi qua ba tầng

Hãy hình dung một căn bếp:

| Tầng | Giống như | Trong dự án |
|---|---|---|
| **Bronze** (đồng) | Nguyên liệu vừa mua về | File PDF và ảnh gốc, giữ nguyên |
| **Silver** (bạc) | Nguyên liệu đã rửa, cắt, phân loại | Con số đọc ra từ PDF, có nhãn và kết quả kiểm tra |
| **Gold** (vàng) | Món ăn đã bày ra đĩa | Con số đã qua kiểm tra, sẵn sàng cho biểu đồ |

```mermaid
flowchart LR
    A["Trang mwg.vn"] -->|tải về| B["BRONZE<br/>161 file gốc"]
    B -->|đọc chữ trong ảnh<br/>và kiểm tra| C["SILVER<br/>6.644 con số"]
    C -->|chỉ giữ số<br/>đạt yêu cầu| D["GOLD<br/>5.373 con số"]
    D --> E["Biểu đồ"]
```

Chia ba tầng để **sai ở đâu thì sửa ở đó**. Nếu máy đọc nhầm một số, ta đọc lại từ file gốc, không phải tải lại từ đầu.

*Số liệu trong trang này lấy từ lần dựng dữ liệu ngày 13/11/2026.*

---

## Tầng Bronze: giữ bản gốc

**Đang chứa gì?** 161 file, hơn 800 MB, từ quý 3/2014 đến quý 3/2026:

- 52 báo cáo tài chính hợp nhất (gộp cả tập đoàn) theo quý, nửa năm và năm.
- 109 báo cáo kinh doanh hằng tháng.
- Mỗi file có một "phiếu lý lịch" đi kèm: tải từ đâu, ngày nào, thuộc kỳ nào.

**Xử lý gì trước khi vào, và vì sao?**

| Xử lý | Vì sao |
|---|---|
| Chỉ lấy tài liệu trên trang của MWG | Dùng số do công ty công bố, không dùng số người khác chép lại |
| Ưu tiên bản tiếng Việt, thiếu mới lấy bản tiếng Anh | Nhiều link tiếng Việt cũ đã hỏng; bản tiếng Anh cũng do MWG đăng |
| Nghỉ vài giây giữa các lần tải; bị từ chối thì dừng | Không làm phiền trang web, không vượt rào |
| Bỏ qua file đã có | Không tải lại thứ đã tải |
| Tạo "dấu vân tay" cho mỗi file | Nội dung chỉ đổi một chút là dấu vân tay khác, nên phát hiện được |
| Một link bị gắn cho nhiều kỳ thì để "chờ xác định" | Trang nguồn có link gắn nhầm; phải đọc ngày in trong file mới biết kỳ thật |

**Không** sửa nội dung file, và không xóa file đã tải.

**Đầu ra là gì?** File gốc cùng một danh mục liệt kê mọi file. Tầng Silver đọc từ đây.

**Vì sao phải giữ bản gốc?** Đây là bằng chứng. Khi nghi ngờ một con số, ta mở lại đúng file và đúng trang để so.

---

## Tầng Silver: đọc số và kiểm tra

**Đang chứa gì?** Hai bảng:

- **Bảng nháp (12.323 ô):** mọi ô đọc được từ các báo cáo, kể cả ô bị đọc sai. Một số có thể xuất hiện nhiều lần vì nhiều
  báo cáo cùng in nó.
- **Bảng sạch (6.644 con số):** mỗi chỉ tiêu ở mỗi kỳ chỉ còn một con số, kèm nhãn **đạt** hoặc **chưa đạt**.

Các con số thuộc ba báo cáo:

| Báo cáo | Trả lời câu hỏi | Bảng sạch | Đạt |
|---|---|---|---|
| Cân đối kế toán (B01) | Công ty có gì và nợ ai? | 2.580 | 2.355 |
| Kết quả kinh doanh (B02) | Bán được bao nhiêu, lãi bao nhiêu? | 1.856 | 1.538 |
| Lưu chuyển tiền tệ (B03) | Tiền mặt vào và ra thế nào? | 2.208 | 1.480 |

**Xử lý gì trước khi vào, và vì sao?**

Bước 1: đọc số từ PDF, ghi vào bảng nháp.

| Xử lý | Vì sao |
|---|---|
| Xoay trang cho thẳng, rồi dùng phần mềm đọc chữ trong ảnh (OCR) | Báo cáo là ảnh, có trang còn bị nằm ngang |
| Nhận ra từng dòng bằng **mã số in trên báo cáo** | Tên chỉ tiêu hay đổi cách viết và dễ bị đọc sai dấu; mã ổn định hơn |
| Đọc tiêu đề cột để biết số thuộc kỳ nào | Cùng một dòng có "quý này", "cả năm", "năm trước"; nhầm cột là sai hết |
| Đổi về đồng; số trong ngoặc là số âm | Để các số so được với nhau |
| So ngày in trong báo cáo với kỳ ghi trên web | Trang web có thể ghi nhầm kỳ |
| Quy mã theo chuẩn kế toán 2026 về mã cũ | Từ quý 3/2026, MWG dùng chuẩn mới nên một số mã bị đổi |

Bước 2: kiểm tra. Máy đọc nhầm số 3 thành 8 là chuyện thường, nên ta bắt lỗi bằng quy tắc kế toán.

| Kiểm tra | Vì sao |
|---|---|
| Tài sản = Nợ + Vốn; Doanh thu − Giá vốn = Lãi gộp | Quy tắc này phải đúng; sai nghĩa là có số cần xem lại |
| Các dòng con cộng lại = dòng tổng | Giúp tìm dòng nào có vấn đề |
| Số cuối năm nay = số đầu năm sau | Cùng một số được in ở hai báo cáo |
| Tiền mặt ở B03 = tiền mặt ở B01 | Hai báo cáo phải khớp nhau |
| Nhiều báo cáo cùng in một số thì so với nhau | Nhiều nguồn giống nhau thì đáng tin hơn |

Ô sai rõ ràng do đọc nhầm được máy đọc lại hoặc sửa theo các báo cáo khác. Ô còn mơ hồ thì **chỉ gợi ý**, chờ người
mở PDF xác nhận.

Bước 3: chọn một con số cho bảng sạch.

| Xử lý | Vì sao |
|---|---|
| Ưu tiên số trong báo cáo của chính kỳ đó | Giữ đúng số công ty công bố lúc ấy |
| Kiểm toán > soát xét > công ty tự lập | Càng được kiểm kỹ càng đáng tin |
| Kỳ mất báo cáo thì lấy cột "năm trước" của báo cáo năm sau | Vẫn là số của MWG, có đánh dấu riêng |
| Tính quý còn thiếu, ví dụ Quý 2 = nửa năm − Quý 1 | Nhiều năm MWG không đăng riêng quý 2 và quý 4 |
| Quý 4 = cả năm đã kiểm toán − 9 tháng | Để bốn quý cộng lại đúng bằng cả năm |

**Đầu ra là gì?** Bảng sạch nói trên. Mỗi số lấy từ báo cáo có ghi file nguồn; số tự tính có đánh dấu "suy ra". Bảng lưu
các phiên bản cũ nên xem lại được (trong thời hạn lưu giữ). Chi tiết kiểm tra nằm ở
[báo cáo chất lượng](docs/dq_report.md).

**Vì sao giữ cả số chưa đạt?** Để biết còn thiếu gì và sửa tiếp. Xóa đi sẽ không biết lỗi nằm đâu.

---

## Tầng Gold: số dùng được

**Đang chứa gì?** 5.373 con số, từ 2015 đến 2026, gồm:

| Bảng | Nội dung |
|---|---|
| Bảng số liệu | 5.373 con số: kỳ nào, chỉ tiêu nào, bao nhiêu đồng |
| Danh mục thời gian | 48 mốc cuối quý |
| Danh mục chỉ tiêu | 177 chỉ tiêu: tên, mã, thuộc nhóm nào |
| Danh mục chuỗi | Tập đoàn và 5 chuỗi cửa hàng (**số liệu từng chuỗi chưa có**) |

**Xử lý gì trước khi vào, và vì sao?**

| Xử lý | Vì sao |
|---|---|
| Chỉ nhận số được đánh dấu "đạt" | Biểu đồ không được dùng số chưa kiểm chứng |
| Chặn theo từng cột của báo cáo | Một cột sai không kéo theo các cột đúng bị bỏ |
| Từ chối nếu một số xuất hiện hai lần | Tránh cộng trùng |
| Tách số cả tập đoàn và số từng chuỗi | Cộng chung sẽ bị tính hai lần |
| Không nhận số từ nguồn ngoài MWG | Nguồn ngoài chỉ dùng để so sánh |
| Tính sẵn biên lợi nhuận, ROE, ngày tồn kho, tăng trưởng | Mọi biểu đồ dùng chung một cách tính |

**Đầu ra là gì?** Một file dữ liệu cho biểu đồ, có sẵn chỉ số của 43 quý và 11 năm. Bản sao của file này cho phép mở
biểu đồ trên web mà không cần PDF. Chỉ số nào thiếu dữ liệu thì để trống.

**Vì sao 6.644 chỉ còn 5.373?** 1.271 số chưa qua kiểm tra bị giữ lại ở Silver. Thà thiếu còn hơn sai.

---

## Ví dụ: hành trình của một con số

Doanh thu thuần quý 3/2025:

1. **Bronze:** lưu file PDF "Báo cáo tài chính hợp nhất Quý 3 năm 2025".
2. **Silver:** máy đọc trang 7, dòng mã 10, cột quý này, được **39.852.507.152.646 đồng**. Các phép kiểm tra quan trọng
   của cột đều đúng nên số được đánh dấu "đạt".
3. **Gold:** số vào bảng chính thức. Biểu đồ hiện khoảng **39.853 tỷ đồng**.

Trang **Lineage** trên biểu đồ cho bạn đi ngược từ con số về đúng file và đúng trang này.

## Xem biểu đồ

Có 6 trang: Tổng quan, Kết quả kinh doanh, Biên lợi nhuận, Cơ cấu tài sản – nguồn vốn, Độ phủ dữ liệu (kỳ nào có, kỳ nào
thiếu), Lineage (số này từ đâu ra).

![Trang tổng quan](docs/screenshots/01_tong_quan.png)

Sau khi [cài đặt](docs/huong_dan_ky_thuat.md), mở biểu đồ bằng lệnh:

```bash
streamlit run dashboard/app.py
```

## Cập nhật dữ liệu

Dự án **không tự lấy dữ liệu theo lịch**. Khi MWG đăng báo cáo mới, bạn tự chạy:

```bash
python run_pipeline.py
```

Lệnh này tìm báo cáo mới. Có thì xử lý qua cả ba tầng, không có thì dừng.

## Những điều cần biết trước khi dùng

- **Vẫn còn chỗ trống.** Với 7 chỉ tiêu chính, 310/360 ô có số; 32 ô không có tài liệu gốc, 18 ô bị chặn vì chưa kiểm
  chứng được.
- **Báo cáo khó đọc.** Số báo cáo qua hết các kiểm tra quan trọng: B01 50/52, B02 26/52, B03 39/52. Một báo cáo chưa qua
  vẫn có thể có cột dùng được.
- **Đạt không có nghĩa là chắc chắn 100%.** Kiểm tra tự động giảm lỗi nhiều nhưng không bắt được mọi lỗi. Việc quan
  trọng nên so lại với PDF.
- **Lưu chuyển tiền tệ năm 2026 chưa có ở Gold**, vì mẫu báo cáo mới chưa được ánh xạ.
- **Báo cáo tháng** hiện chỉ dùng để so sánh, chưa có trên biểu đồ.
- **Chỉ dùng cho học tập.** Đây không phải lời khuyên đầu tư.

## Đọc thêm

| Bạn muốn biết | Xem |
|---|---|
| Cách cài đặt, chạy, đưa lên web | [Hướng dẫn kỹ thuật](docs/huong_dan_ky_thuat.md) |
| Kỳ nào thiếu và vì sao | [Giới hạn dữ liệu](docs/limitations.md) |
| Kết quả kiểm tra từng kỳ | [Báo cáo chất lượng](docs/dq_report.md) |
| Vì sao chọn cách làm này | [Nhật ký quyết định](docs/decisions.md) |
| Các lỗi đã gặp | [Nhật ký lỗi](docs/debug_log.md) |
