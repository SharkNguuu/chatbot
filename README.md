# Trợ lý hỏi đáp dữ liệu

Mục tiêu: người dùng hỏi bằng tiếng Việt hoặc tiếng Anh, hệ thống tự viết câu SQL, chạy trên PostgreSQL rồi trả về con số kèm biểu đồ.

> **Đang phát triển.** Hiện mới xong bước nạp dữ liệu vào PostgreSQL, chưa có phần hỏi đáp.

## Tiến độ

| Phần | Trạng thái |
|---|---|
| Nạp dữ liệu tai nạn giao thông Anh 2024 vào PostgreSQL, chạy lại không bị trùng | Xong |
| Tài khoản database chỉ đọc, dành cho câu SQL do LLM viết | Đang làm |
| LLM viết SQL từ câu hỏi, tự sửa khi SQL lỗi, từ chối khi dữ liệu không trả lời được | Chưa làm |
| Nạp thêm bộ dữ liệu khác, kiểm tra chất lượng dữ liệu | Chưa làm |
| Đo tỷ lệ trả lời đúng trên 50 câu hỏi có sẵn đáp án | Chưa làm |
| Giao diện web, chạy toàn bộ bằng một lệnh Docker Compose | Chưa làm |

## Cách chạy

Cần có Docker Desktop, Python 3.13 và Git. Các lệnh dưới đây dùng cho PowerShell trên Windows.

**1. Lấy code và cài thư viện**

```powershell
git clone https://github.com/SharkNguuu/chatbot.git
cd chatbot
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**2. Tạo file cấu hình**

```powershell
Copy-Item .env.example .env
```

Mở `.env` và điền `POSTGRES_PASSWORD`, chỉ dùng chữ và số. File này đã nằm trong `.gitignore`.

**3. Tải dữ liệu** (khoảng 19 MB)

```powershell
New-Item -ItemType Directory -Force data/stats19
Invoke-WebRequest https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-collision-2024.csv -OutFile data/stats19/collision-2024.csv
```

**4. Bật database và tạo bảng**

```powershell
docker compose up -d
```

Lần đầu PostgreSQL cần thêm thời gian khởi động. Chạy lệnh sau, lặp lại đến khi thấy `accepting connections`:

```powershell
docker compose exec db pg_isready -h localhost
```

Tạo bảng:

```powershell
Get-Content sql/001_collisions.sql | docker compose exec -T db psql -U chatbot_admin -d chatbot
```

Lệnh tạo bảng xóa bảng `collisions` cũ nếu đã có.

**5. Nạp dữ liệu**

```powershell
.\.venv\Scripts\python.exe src/assistant/etl/load_v0.py
```

Kết quả mong đợi: `Đã nạp 100,927 dòng`. Chạy lại lần nữa thì bảng vẫn có đúng 100.927 dòng.

**6. Kiểm tra**

```powershell
docker compose exec db psql -U chatbot_admin -d chatbot -c "SELECT COUNT(*), SUM(number_of_casualties) FROM collisions"
```

Phải ra 100927 vụ và 128272 người thương vong, bằng với file CSV gốc.

Để tắt database mà vẫn giữ dữ liệu, chạy `docker compose stop`.

## Quy trình nạp dữ liệu

1. **Đọc:** lấy 8 cột cần dùng từ CSV, giữ mọi giá trị ở dạng chuỗi để mã vụ không bị đổi kiểu.
2. **Làm sạch:** đổi ngày `dd/mm/yyyy` sang `yyyy-mm-dd`, đổi mã `-1` (không có dữ liệu) thành `NULL`.
3. **Nạp:** `COPY` vào bảng tạm, rồi chuyển sang bảng thật bằng `INSERT ... ON CONFLICT DO UPDATE`.

| Vấn đề | Cách xử lý | Lý do |
|---|---|---|
| Ngày `12/01/2024` có thể bị hiểu thành 1 tháng 12 | Ghi rõ định dạng ngày khi đọc | PostgreSQL mặc định đọc tháng trước ngày sau. Ngày sai định dạng sẽ báo lỗi, không bị bỏ qua |
| `-1` nghĩa là thiếu dữ liệu | Đổi thành `NULL` | Để nguyên thì `-1` lọt vào phép tính trung bình như một tốc độ thật. Có 3 vụ như vậy, đều ở cột `speed_limit` |
| Nạp lại bị trùng khóa chính | Bảng tạm và `ON CONFLICT` | Vụ chưa có thì thêm, vụ đã có thì cập nhật |
| Lỗi giữa chừng | Cả lần nạp nằm trong một giao dịch | Hoặc nạp đủ, hoặc bảng giữ nguyên như cũ |

## Công cụ

| Công cụ | Lý do chọn |
|---|---|
| PostgreSQL 17 | Có phân quyền chi tiết và giới hạn thời gian chạy, cần cho việc chạy SQL do LLM viết |
| Docker Compose | Máy nào cũng dựng được cùng một database |
| pandas | Đọc và làm sạch CSV |
| psycopg 3 | Hỗ trợ `COPY`, nhanh hơn nhiều so với `INSERT` từng dòng |
| pytest | Kiểm thử tự động |

## Cấu trúc thư mục

```text
chatbot/
├── docker-compose.yml              PostgreSQL 17
├── .env.example                    mẫu cấu hình, không chứa mật khẩu
├── requirements.txt
├── sql/
│   ├── 001_collisions.sql          tạo bảng collisions
│   └── 002_readonly_role.sql       tài khoản chỉ đọc (đang làm)
├── src/assistant/etl/load_v0.py    đọc, làm sạch, nạp dữ liệu
└── tests/test_readonly_role.py     kiểm tra tài khoản chỉ đọc
```

Các test hiện có dành cho tài khoản chỉ đọc nên chưa đạt cho đến khi phần đó hoàn thành.

## Nguồn dữ liệu

[Road Safety Open Data](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) năm 2024 (STATS19) của Bộ Giao thông Vương quốc Anh, giấy phép [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Dữ liệu không được đưa lên repo này.

Contains public sector information licensed under the Open Government Licence v3.0.

## Liên quan đến đồ án nhóm

Dự án cá nhân này dùng chung bộ dữ liệu với đồ án nhóm [Tai nạn giao thông tại Vương quốc Anh năm 2024](https://github.com/SharkNguuu/nhom18_tai_nan_giao_thong_uk) (4 thành viên). Đến nay chưa dùng lại code nào của đồ án nhóm.

## Tác giả

Trần Ngọc Thông, sinh viên Khoa học Dữ liệu, HCMUS.
