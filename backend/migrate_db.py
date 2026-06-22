import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'libs'))
sys.path.insert(0, os.path.dirname(__file__))

import sqlite3
from datetime import datetime

db_path = os.path.join(os.path.dirname(__file__), 'brewery.db')

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='equipment'")
    if not cursor.fetchone():
        print("Creating equipment table...")
        cursor.execute("""
        CREATE TABLE equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brewery_id INTEGER NOT NULL,
            name VARCHAR(128) NOT NULL,
            type VARCHAR(32) NOT NULL DEFAULT 'fermenter',
            capacity_liters FLOAT NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'available',
            location VARCHAR(128),
            description TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_at DATETIME,
            updated_at DATETIME,
            FOREIGN KEY (brewery_id) REFERENCES breweries(id)
        )
        """)
        cursor.execute("CREATE INDEX ix_equipment_brewery_id ON equipment(brewery_id)")
        cursor.execute("CREATE INDEX ix_equipment_type ON equipment(type)")
        cursor.execute("CREATE INDEX ix_equipment_status ON equipment(status)")
        print("Equipment table created successfully")

    cursor.execute("PRAGMA table_info(batches)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'equipment_id' not in columns:
        print("Adding equipment_id to batches...")
        cursor.execute("ALTER TABLE batches ADD COLUMN equipment_id INTEGER REFERENCES equipment(id)")
    
    if 'scheduled_start' not in columns:
        print("Adding scheduled_start to batches...")
        cursor.execute("ALTER TABLE batches ADD COLUMN scheduled_start DATETIME")
    
    if 'scheduled_end' not in columns:
        print("Adding scheduled_end to batches...")
        cursor.execute("ALTER TABLE batches ADD COLUMN scheduled_end DATETIME")

    cursor.execute("PRAGMA table_info(recipe_versions)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'fermentation_days' not in columns:
        print("Adding fermentation_days to recipe_versions...")
        cursor.execute("ALTER TABLE recipe_versions ADD COLUMN fermentation_days INTEGER DEFAULT 14")
    
    if 'conditioning_days' not in columns:
        print("Adding conditioning_days to recipe_versions...")
        cursor.execute("ALTER TABLE recipe_versions ADD COLUMN conditioning_days INTEGER DEFAULT 7")

    cursor.execute("SELECT COUNT(*) FROM equipment")
    count = cursor.fetchone()[0]
    if count == 0:
        print("Inserting sample equipment data...")
        now = datetime.utcnow().isoformat()
        sample_equipment = [
            (1, '发酵罐 F1', 'fermenter', 500.0, 'available', '车间A', '主发酵罐1号', 1, now, now),
            (1, '发酵罐 F2', 'fermenter', 500.0, 'available', '车间A', '主发酵罐2号', 1, now, now),
            (1, '发酵罐 F3', 'fermenter', 1000.0, 'available', '车间B', '大容量发酵罐', 1, now, now),
            (1, '清酒罐 B1', 'bright_tank', 500.0, 'available', '车间A', '清酒罐1号', 1, now, now),
            (1, '清酒罐 B2', 'bright_tank', 500.0, 'available', '车间A', '清酒罐2号', 1, now, now),
            (1, '酿造系统', 'brew_house', 500.0, 'available', '车间A', '糖化/煮沸系统', 1, now, now),
        ]
        cursor.executemany("""
        INSERT INTO equipment (brewery_id, name, type, capacity_liters, status, location, description, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_equipment)
        print("Sample equipment data inserted")

    conn.commit()
    print("Database migration completed successfully")

except Exception as e:
    print(f"Error: {e}")
    conn.rollback()
finally:
    conn.close()
