import os
import django
import psycopg2
from psycopg2 import sql

# Setup Django environment to access settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "aluabot.settings")
django.setup()

from django.conf import settings


def drop_all_tables():
    db_settings = settings.DATABASES["default"]
    conn = psycopg2.connect(
        dbname=db_settings["NAME"],
        user=db_settings["USER"],
        password=db_settings["PASSWORD"],
        host=db_settings.get("HOST", ""),
        port=db_settings.get("PORT", 5432),
    )
    cur = conn.cursor()

    # Get all tables
    cur.execute(
        """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """
    )
    tables = cur.fetchall()

    if not tables:
        print("No tables found in the database.")
        cur.close()
        conn.close()
        return

    print(f"Found {len(tables)} tables. Dropping all...")

    try:
        # Drop all tables
        cur.execute(
            "DROP TABLE IF EXISTS "
            + ", ".join([f'"{table[0]}"' for table in tables])
            + " CASCADE;"
        )
        conn.commit()
        print("✅ All tables dropped successfully!")

        # List remaining tables
        cur.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """
        )
        remaining = cur.fetchall()
        if remaining:
            print(f"\n⚠️ Remaining tables:")
            for table in remaining:
                print(f"- {table[0]}")
        else:
            print("✅ Database is now clean - no tables remaining!")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error dropping tables: {str(e)}")
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    drop_all_tables()
