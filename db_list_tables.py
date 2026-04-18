import os
import django
import psycopg2
from psycopg2 import sql

# Setup Django environment to access settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'aluabot.settings')
django.setup()

from django.conf import settings

def list_tables():
    db_settings = settings.DATABASES['default']
    conn = psycopg2.connect(
        dbname=db_settings['NAME'],
        user=db_settings['USER'],
        password=db_settings['PASSWORD'],
        host=db_settings.get('HOST', ''),
        port=db_settings.get('PORT', 5432)
    )
    cur = conn.cursor()
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cur.fetchall()
    print('Tables in the database:')
    for table in tables:
        print(f'- {table[0]}')
    cur.close()
    conn.close()

if __name__ == '__main__':
    list_tables()
