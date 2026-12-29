-- Tài khoản chỉ đọc cho phần hỏi đáp: LLM viết SQL gì thì cũng chỉ SELECT được.
-- Chạy lại nhiều lần được. Mật khẩu KHÔNG đặt ở đây vì file này lên GitHub.

-- CREATE ROLE không có IF NOT EXISTS nên phải tự kiểm tra
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'chatbot_reader') THEN
        CREATE ROLE chatbot_reader LOGIN;
    END IF;
END
$$;

-- PUBLIC là "mọi tài khoản": thu hết quyền mặc định rồi mới cấp lại từng quyền
REVOKE ALL ON DATABASE chatbot FROM PUBLIC;

-- TODO 1 (Thông): cho chatbot_reader kết nối (CONNECT) vào database chatbot

-- TODO 2 (Thông): cho chatbot_reader dùng (USAGE) schema public

-- TODO 3 (Thông): cho chatbot_reader SELECT trên mọi bảng đang có trong schema public

-- Bảng tạo SAU này cũng tự có quyền SELECT. Thiếu dòng này thì chạy lại
-- 001_collisions.sql (DROP rồi CREATE) là tài khoản chỉ đọc mất quyền.
ALTER DEFAULT PRIVILEGES FOR ROLE chatbot_admin IN SCHEMA public
    GRANT SELECT ON TABLES TO chatbot_reader;

-- Lớp phụ: câu lệnh quá 5 giây bị hủy, giao dịch mặc định chỉ đọc.
-- Phiên làm việc tự tắt được hai cài đặt này, nên lớp chặn chính vẫn là GRANT ở trên.
ALTER ROLE chatbot_reader SET statement_timeout = '5s';
ALTER ROLE chatbot_reader SET default_transaction_read_only = on;
