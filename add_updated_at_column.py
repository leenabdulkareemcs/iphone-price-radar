"""
One-time migration script. Adds the updated_at column to the existing
products table (safe to run even if the column already exists - it
checks first).

Run it like:

    python add_updated_at_column.py
"""

from database.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    exists = conn.execute(text("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'products' AND column_name = 'updated_at'
    """)).fetchone()

    if exists:
        print("updated_at column already exists. Nothing to do.")
    else:
        conn.execute(text("""
            ALTER TABLE products
            ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        """))
        conn.commit()
        print("✅ Added updated_at column to products table.")