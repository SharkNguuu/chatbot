"""Nạp bảng collisions vào PostgreSQL, bản đầu tiên.

Chạy từ thư mục gốc của project:
    python src/assistant/etl/load_v0.py
"""
import os
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

CSV_PATH = Path("data/stats19/collision-2024.csv")
COLUMNS = [
    "collision_index",
    "date",
    "time",
    "day_of_week",
    "collision_severity",
    "road_type",
    "speed_limit",
    "number_of_casualties",
]


def connect() -> psycopg.Connection:
    """Mở kết nối bằng thông tin trong .env."""
    load_dotenv()
    return psycopg.connect(
        host="127.0.0.1",
        port=os.environ["DB_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def read_csv(path: Path) -> pd.DataFrame:
    """Đọc đúng các cột trong COLUMNS, giữ mọi giá trị ở dạng chuỗi."""
    col = {c: str for c in COLUMNS}
    return pd.read_csv(path, usecols=COLUMNS, dtype=col)[COLUMNS]


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Đổi mã -1 thành None và đổi ngày sang dạng PostgreSQL hiểu chắc chắn.

    Gợi ý: mở CSV xem ngày viết theo thứ tự nào, rồi hỏi: PostgreSQL có biết điều đó không?
    """
    df = df.copy()          
    df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
    return df.astype(object).replace("-1", None)



def load(conn: psycopg.Connection, df: pd.DataFrame) -> int:
    """Nạp df vào bảng collisions, chạy lại nhiều lần không bị trùng.

    COPY vào bảng tạm trước, rồi chuyển sang bảng thật: vụ chưa có thì thêm,
    vụ đã có thì cập nhật. Trả về số dòng đã thêm hoặc cập nhật.
    """
    cols = ", ".join(COLUMNS)
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c != "collision_index")

    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE staging (LIKE collisions) ON COMMIT DROP")

        with cur.copy(f"COPY staging ({cols}) FROM STDIN") as copy:
            for row in df.itertuples(index=False, name=None):
                copy.write_row(row)

        cur.execute(
            f"""
            INSERT INTO collisions ({cols})
            SELECT {cols} FROM staging
            ON CONFLICT (collision_index) DO UPDATE SET {updates}
            """
        )
        return cur.rowcount


def main() -> None:
    df = clean(read_csv(CSV_PATH))
    with connect() as conn: 
        written = load(conn, df)
    print(f"Đã nạp {written:,} dòng")


if __name__ == "__main__":
    main()
