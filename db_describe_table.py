import os
import sys
import django
import psycopg2
from psycopg2 import sql

# Setup Django environment to access settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aluabot.settings')
django.setup()

from django.conf import settings

def describe_table(table_name):
    db_settings = settings.DATABASES['default']
    conn = psycopg2.connect(
        dbname=db_settings['NAME'],
        user=db_settings['USER'],
        password=db_settings['PASSWORD'],
        host=db_settings.get('HOST', ''),
        port=db_settings.get('PORT', 5432)
    )
    cur = conn.cursor()
    try:
        cur.execute(sql.SQL("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = %s AND table_schema = 'public'
            ORDER BY ordinal_position;
        """), [table_name])
        rows = cur.fetchall()
        print(f"\nDescription of table: {table_name}\n")
        print("Column Name | Data Type | Nullable | Default")
        print("-" * 60)
        for row in rows:
            print(f"{row[0]} | {row[1]} | {row[2]} | {row[3]}")
        if not rows:
            print("(No columns found or table does not exist)")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python db_describe_table.py <table_name>")
    else:
        describe_table(sys.argv[1])
