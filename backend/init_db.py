import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import Base, engine, SessionLocal
from app.models import User, RoleEnum, Brewery, InventoryItem, InventoryTypeEnum
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database already initialized, skipping.")
            return

        brewery = Brewery(
            name="示例精酿酒坊",
            address="中国精酿大道 101 号",
        )
        db.add(brewery)
        db.flush()

        users = [
            ("admin", "Admin123456", RoleEnum.super_admin, None),
            ("brewery_admin", "Brewery123", RoleEnum.brewery_admin, brewery.id),
            ("brewer", "Brewer123", RoleEnum.brewer, brewery.id),
            ("operator", "Operator123", RoleEnum.operator, brewery.id),
        ]
        for username, password, role, bid in users:
            user = User(
                username=username,
                password_hash=pwd_context.hash(password),
                role=role,
                brewery_id=bid,
                is_active=1,
            )
            db.add(user)

        malts = [
            ("基础淡色麦芽", 385.0, 500, "kg"),
            ("慕尼黑麦芽", 370.0, 200, "kg"),
            ("焦糖麦芽 60L", 350.0, 100, "kg"),
            ("巧克力麦芽", 340.0, 50, "kg"),
            ("小麦麦芽", 380.0, 150, "kg"),
        ]
        for name, py, qty, unit in malts:
            db.add(InventoryItem(
                brewery_id=brewery.id, type=InventoryTypeEnum.malt,
                name=name, quantity=qty, unit=unit, potential_yield=py, min_stock=20.0,
            ))

        hops = [
            ("Cascade (卡斯卡特)", 7.5, 5.0, "kg"),
            ("Centennial (百年)", 10.0, 3.0, "kg"),
            ("Chinook (奇努克)", 12.0, 3.0, "kg"),
            ("Mosaic (马赛克)", 11.5, 4.0, "kg"),
            ("Citra (西楚)", 12.0, 4.0, "kg"),
            ("Saaz (萨兹)", 3.5, 2.0, "kg"),
        ]
        for name, aa, qty, unit in hops:
            db.add(InventoryItem(
                brewery_id=brewery.id, type=InventoryTypeEnum.hop,
                name=name, quantity=qty, unit=unit, default_aa=aa,
                harvest_year=2024, storage_temp=-5.0, min_stock=0.5,
            ))

        yeasts = [
            ("US-05 美式艾尔酵母", 20.0, "pkg"),
            ("S-04 英式艾尔酵母", 15.0, "pkg"),
            ("W-34/70 拉格酵母", 15.0, "pkg"),
        ]
        for name, qty, unit in yeasts:
            db.add(InventoryItem(
                brewery_id=brewery.id, type=InventoryTypeEnum.yeast,
                name=name, quantity=qty, unit=unit, min_stock=5.0,
            ))

        db.commit()
        print("Database initialized successfully!")
        print("Default accounts: admin/Admin123456, brewery_admin/Brewery123, brewer/Brewer123, operator/Operator123")
    except Exception as e:
        db.rollback()
        print(f"Init failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
