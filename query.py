"""
Run any SQL against the database and print the result.

Examples:
    python query.py "SELECT * FROM dim_city"
    python query.py "SELECT COUNT(*) FROM raw_air_quality"
"""
import sqlite3
import sys

DB_FILE = "air_quality.db"

sql = " ".join(sys.argv[1:]).strip()
if not sql:
    print('Usage: python query.py "SELECT * FROM dim_city"')
    raise SystemExit(1)

with sqlite3.connect(DB_FILE) as conn:
    cursor = conn.execute(sql)
    if cursor.description:                       # a SELECT returns columns
        print(" | ".join(col[0] for col in cursor.description))
        for row in cursor.fetchall():
            print(" | ".join(str(value) for value in row))
