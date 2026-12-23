# Order Management (Frappe App)

Ứng dụng Frappe nhỏ để quản lý đơn hàng và xem báo cáo doanh thu theo ngày, thực hiện theo đề bài [JD-IT-ERP-bai-test.md](./JD-IT-ERP-bai-test.md).

## Tính năng chính

1. **DocType `Customer Order`** (`Order Management` module):
   - Các trường: `customer` (Khách hàng), `item_name` (Mặt hàng), `quantity` (Số lượng), `unit_price` (Đơn giá), `total_amount` (Thành tiền, chỉ đọc), `status` (Trạng thái: `Mới`, `Đã giao`, `Hủy`).
   - Mã đơn tự động theo format `ORD-{YYYY}-{#####}`.
2. **Kiểm tra dữ liệu ở server** ([`customer_order.py`](./order_management/order_management/doctype/customer_order/customer_order.py)):
   - `customer` và `item_name` bắt buộc, tự loại bỏ khoảng trắng thừa (không chấp nhận chuỗi chỉ toàn dấu cách).
   - `quantity` và `unit_price` phải là số hữu hạn và **lớn hơn 0** (từ chối `0`, số âm, `NaN`, `Infinity`, giá trị rỗng/không hợp lệ).
   - `total_amount = quantity × unit_price` luôn do server tự tính lại bằng `Decimal` + `ROUND_HALF_UP` (tránh sai số dấu phẩy động và bỏ qua mọi giá trị client gửi lên).
   - Quản lý trạng thái:
     - Đơn mới tạo phải ở trạng thái `Mới` (nếu bỏ trống sẽ mặc định `Mới`; nếu client truyền `Đã giao`/`Hủy`/giá trị lạ sẽ bị từ chối).
     - Từ `Mới` có thể chỉnh sửa thông tin đơn hoặc chuyển sang `Đã giao` / `Hủy`.
     - Đơn đã ở `Đã giao` hoặc `Hủy` bị khóa hoàn toàn ở server: không thể sửa bất kỳ trường nào và không thể đổi trạng thái nữa.
     - Đọc trạng thái hiện tại từ DB với `for_update=True` để tránh race condition khi có hai request cập nhật đồng thời.
3. **Báo cáo doanh thu theo ngày — Script Report `Daily Revenue Report`** ([`daily_revenue_report.py`](./order_management/order_management/report/daily_revenue_report/daily_revenue_report.py)):
   - Gom nhóm theo ngày tạo đơn (`DATE(creation)`), chỉ tính các đơn có trạng thái `Đã giao`.
   - Hiển thị mỗi ngày một dòng gồm: `Ngày`, `Số đơn`, `Tổng thành tiền` (kèm dòng tổng, biểu đồ cột và thẻ tóm tắt).
   - Hỗ trợ bộ lọc `Từ ngày` (`from_date`) và `Đến ngày` (`to_date`) sử dụng điều kiện khoảng thời gian thân thiện với index (`creation >= from_date 00:00:00` và `creation < (to_date + 1) 00:00:00`).
4. **Hỗ trợ giao diện Desk có sẵn**:
   - Form `Customer Order` hiển thị xem trước `Thành tiền`, nút nhanh **Đánh dấu Đã giao** / **Hủy đơn** (có hộp thoại xác nhận, lưu qua server), và tự khóa read-only khi đơn đã `Đã giao` hoặc `Hủy`.
   - List view hiển thị badge màu theo trạng thái (`Mới`: xanh dương, `Đã giao`: xanh lá, `Hủy`: đỏ).
5. **Test tự động**:
   - [`test_customer_order.py`](./order_management/order_management/doctype/customer_order/test_customer_order.py)
   - [`test_daily_revenue_report.py`](./order_management/order_management/report/daily_revenue_report/test_daily_revenue_report.py)

## Cấu trúc thư mục

```text
Order-Management/
├── pyproject.toml
├── license.txt
├── README.md
└── order_management/
    ├── __init__.py
    ├── hooks.py
    ├── modules.txt
    ├── patches.txt
    └── order_management/
        ├── doctype/customer_order/
        │   ├── customer_order.json
        │   ├── customer_order.py
        │   ├── customer_order.js
        │   ├── customer_order_list.js
        │   └── test_customer_order.py
        └── report/daily_revenue_report/
            ├── daily_revenue_report.json
            ├── daily_revenue_report.py
            ├── daily_revenue_report.js
            └── test_daily_revenue_report.py
```

## Cách cài đặt và chạy

Yêu cầu: Frappe Bench (Python >= 3.10, Frappe v14/v15+).

```bash
# 1. Lấy app vào bench (thay URL repo hoặc đường dẫn local)
bench get-app order_management <repo-url>

# 2. Cài app vào site
bench --site <site-name> install-app order_management

# 3. Chạy migrate (nếu cần) và build assets
bench --site <site-name> migrate
bench build --app order_management

# 4. Chạy server phát triển
bench start
```

### Sử dụng trên Desk

- Tìm `Customer Order List` trên thanh tìm kiếm (Awesomebar) để tạo đơn, sửa đơn ở trạng thái `Mới`, và chuyển sang `Đã giao` hoặc `Hủy`.
- Tìm `Daily Revenue Report` để xem báo cáo doanh thu theo ngày.

### Ví dụ gọi REST API

```bash
# Tạo đơn mới (server bỏ qua total_amount client gửi và tự tính = 100000)
curl -X POST http://<site>/api/resource/Customer%20Order \
  -H "Authorization: token <api_key>:<api_secret>" \
  -H "Content-Type: application/json" \
  -d '{"customer":"Nguyễn Văn A","item_name":"Bàn phím cơ","quantity":2,"unit_price":50000,"total_amount":1}'

# Chuyển trạng thái sang Đã giao
curl -X PUT http://<site>/api/resource/Customer%20Order/ORD-2026-00001 \
  -H "Authorization: token <api_key>:<api_secret>" \
  -H "Content-Type: application/json" \
  -d '{"status":"Đã giao"}'

# Chạy báo cáo doanh thu theo ngày
curl "http://<site>/api/method/frappe.desk.query_report.run?report_name=Daily%20Revenue%20Report&filters=%7B%22from_date%22%3A%222026-12-01%22%2C%22to_date%22%3A%222026-12-31%22%7D" \
  -H "Authorization: token <api_key>:<api_secret>"
```

## Chạy test tự động

```bash
bench --site <site-name> run-tests --app order_management
```

Hoặc chạy từng module test:

```bash
bench --site <site-name> run-tests --doctype "Customer Order"
bench --site <site-name> run-tests --module order_management.order_management.report.daily_revenue_report.test_daily_revenue_report
```

## Các giả định và quyết định thiết kế

- **Chạy được trên Frappe thuần (không cần ERPNext):** `customer` và `item_name` dùng kiểu `Data` thay vì `Link` tới `Customer`/`Item` của ERPNext; quyền dùng các role có sẵn trong Frappe (`System Manager` và `Desk User`).
- **Dùng DocType thường thay vì Submittable (`is_submittable=0`):** Luồng nghiệp vụ chuẩn của Frappe Submittable bắt buộc đi `Draft -> Submitted -> Cancelled` (không hủy trực tiếp từ `Draft`), trong khi đề bài yêu cầu từ `Mới` chuyển thẳng sang `Đã giao` hoặc `Hủy`. Dùng trường `status` + kiểm tra ở server giúp khớp chính xác yêu cầu.
- **Lưu giá trị trạng thái tiếng Việt (`Mới`, `Đã giao`, `Hủy`):** Giúp Desk, API và báo cáo khớp trực tiếp với đề bài mà không phụ thuộc cấu hình ngôn ngữ site.
- **Số lượng dùng kiểu `Float`:** Hỗ trợ cả số nguyên (ví dụ `2`) và số thập phân (ví dụ `1.5`), đều bắt buộc `> 0`.
- **Ngày báo cáo lấy từ `creation` hệ thống:** Đảm bảo đúng yêu cầu "theo ngày tạo đơn" và không thể bị giả mạo qua input khi tạo đơn. Múi giờ tuân theo cấu hình site Frappe.
- **Không chặn xóa (`on_trash`):** Đề bài chỉ yêu cầu không sửa/không đổi trạng thái đơn đã giao hoặc đã hủy; giữ nguyên quyền xóa của `System Manager` để thuận tiện dọn dữ liệu kiểm thử.
- **Định dạng tiền tệ:** Không gắn loại tiền cố định trên từng đơn; dùng thiết lập currency/precision mặc định của Frappe `System Settings` (fallback `precision = 2`).
- **Lưu ý bảo mật API cấp thấp:** Mọi thao tác qua Desk, REST API (`POST`/`PUT`) và `frappe.client.set_value` đều đi qua `validate()`. Các hàm nội bộ server bỏ qua ORM như `frappe.db.set_value` chỉ dành cho code phía server đặc quyền.

## Phần chưa làm xong / Lưu ý kiểm thử

- Máy phát triển hiện tại không cài Python, Docker hoặc WSL nên **chưa chạy thử trực tiếp `bench get-app`, `bench migrate`, `bench run-tests`** và **chưa chụp ảnh màn hình / video Desk** để đính kèm khi nộp.
- Đã kiểm tra cú pháp toàn bộ file `.json` và `.js` bằng Node.js; cần cài đặt app lên một Frappe bench thực tế (v14/v15) để chạy test tự động, kiểm thử luồng trên Desk và chụp ảnh màn hình (tạo đơn, đổi trạng thái, xem báo cáo) trước khi gửi bài.
