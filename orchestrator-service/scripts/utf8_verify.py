import os
import time
import psycopg2
from psycopg2 import sql
# 新增：确保可以导入 app 包
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Ensure DB env for DatabaseConnection
os.environ['POSTGRES_DB'] = os.environ.get('POSTGRES_DB', 'crawler_db')
os.environ['POSTGRES_USER'] = os.environ.get('POSTGRES_USER', 'admin')
os.environ['POSTGRES_PASSWORD'] = os.environ.get('POSTGRES_PASSWORD', 'secret')
os.environ['POSTGRES_HOST'] = os.environ.get('POSTGRES_HOST', 'localhost')
os.environ['POSTGRES_PORT'] = os.environ.get('POSTGRES_PORT', '5432')

# Wait for DB
time.sleep(2)

# Initialize schema
conn = psycopg2.connect(
    dbname=os.environ['POSTGRES_DB'],
    user=os.environ['POSTGRES_USER'],
    password=os.environ['POSTGRES_PASSWORD'],
    host=os.environ['POSTGRES_HOST'],
    port=int(os.environ['POSTGRES_PORT'])
)
conn.autocommit = True
cur = conn.cursor()
cur.execute(
    """
    CREATE TABLE IF NOT EXISTS raw_pages(
      id SERIAL PRIMARY KEY,
      url TEXT NOT NULL,
      content_raw TEXT,
      metadata JSONB DEFAULT '{}',
      status VARCHAR(20) DEFAULT 'pending',
      fetched_at TIMESTAMPTZ DEFAULT NOW(),
      source VARCHAR(50) NOT NULL,
      CONSTRAINT uk_raw_pages_url_source UNIQUE(url, source)
    );
    """
)
cur.close()
conn.close()

# Use our application layer
from app.database import DatabaseConnection, DatabaseOperations, RawPage

bad_bytes = b"Hello\xb2World"  # invalid utf-8
emoji = "🐍✨"
content = bad_bytes + (" "+emoji).encode("utf-8")

page = RawPage(
    url="http://example.com/test",
    content=content,  # bytes on purpose
    headers={"X-Test": "value", "nested": {"emoji": emoji}},
    status_code=200,
    fetched_at=time.time(),
    source="playwright",
)

conn_obj = DatabaseConnection()
ops = DatabaseOperations(conn_obj)

# First insert
ops.save_raw_page(page)

# Duplicate insert to trigger ON CONFLICT update
page2 = RawPage(
    url=page.url,
    content=b"Updated\xffContent",
    headers={"updated": True},
    status_code=201,
    fetched_at=time.time(),
    source="playwright",
)
ops.save_raw_page(page2)

# Read back and print
cur = conn_obj.get_cursor()
cur.execute(
    "SELECT url, content_raw, page_metadata, status, source FROM raw_pages WHERE url = %s AND source = %s",
    [page.url, page.source],
)
row = cur.fetchone()
print("RESULT:", row)

# Quick assertions
assert row["url"] == page.url
assert "Updated" in row["content_raw"]
assert row["status"] in ("completed","failed")
assert row["source"] == "playwright"
print("UTF-8 write and ON CONFLICT update verified successfully.")