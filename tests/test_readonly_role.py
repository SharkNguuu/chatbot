"""Kiểm tra tài khoản chatbot_reader chỉ đọc được. Cần database đang chạy."""
import os

import psycopg
import pytest
from dotenv import load_dotenv

load_dotenv()


def connect(user: str, password: str) -> psycopg.Connection:
    return psycopg.connect(
        host="127.0.0.1",
        port=os.environ["DB_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=user,
        password=password,
    )


@pytest.fixture
def reader():
    conn = connect("chatbot_reader", os.environ["READER_PASSWORD"])
    yield conn
    conn.rollback()  # nếu lỡ cấp dư quyền, dữ liệu thật vẫn không bị đổi
    conn.close()


@pytest.fixture
def admin():
    conn = connect(os.environ["POSTGRES_USER"], os.environ["POSTGRES_PASSWORD"])
    yield conn
    conn.rollback()
    conn.close()


def test_doc_duoc_bang_collisions(reader):
    assert reader.execute("SELECT COUNT(*) FROM collisions").fetchone()[0] >= 0


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO collisions SELECT * FROM collisions",
        "UPDATE collisions SET speed_limit = 0",
        "DELETE FROM collisions",
        "TRUNCATE collisions",
        "DROP TABLE collisions",
        "CREATE TABLE hack (x int)",
        "CREATE TEMP TABLE hack (x int)",
    ],
)
def test_khong_co_quyen_sua(reader, sql):
    # Tắt lớp phụ trước, để chắc rằng chính GRANT chặn chứ không phải chế độ chỉ đọc
    reader.execute("SET TRANSACTION READ WRITE")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        reader.execute(sql)


def test_mac_dinh_la_giao_dich_chi_doc(reader):
    assert reader.execute("SHOW transaction_read_only").fetchone()[0] == "on"


def test_cau_lenh_qua_lau_bi_huy(reader):
    with pytest.raises(psycopg.errors.QueryCanceled):
        reader.execute("SELECT pg_sleep(10)")


def test_bang_tao_sau_nay_cung_doc_duoc(admin):
    admin.execute("CREATE TABLE bang_thu (x int)")
    ok = admin.execute(
        "SELECT has_table_privilege('chatbot_reader', 'bang_thu', 'SELECT')"
    ).fetchone()[0]
    assert ok
