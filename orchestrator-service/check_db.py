from app.database import get_db_session_scope
from sqlalchemy import text
import json

def check_database():
    with get_db_session_scope() as session:
        result = session.execute(text('SELECT task_id, steps FROM task_logs ORDER BY start_time DESC LIMIT 5'))
        for row in result.fetchall():
            print(f'Task: {row[0]}, Steps length: {len(row[1]) if row[1] else 0}')
            if row[1]:
                try:
                    json.loads(row[1])
                    print('  JSON valid')
                except Exception as e:
                    print(f'  JSON error: {e}')
                    print(f'  Raw data (first 100 chars): {repr(row[1][:100])}')

if __name__ == '__main__':
    check_database()