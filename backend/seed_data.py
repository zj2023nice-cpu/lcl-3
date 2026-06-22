"""Seed initial data: super admin, sample brewery, sample users, sample ingredients"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passlib.context import CryptContext
from app.core.database import SessionLocal
from app.models import User, RoleEnum, Brewery, InventoryItem, InventoryTypeEnum

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__default_rounds=12)


def seed():
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            print("Database already seeded, skipping.")
            return

        brewery = Brewery(
            name="示例精酿酒坊",
            address="中国精酿大道 101 号",
        )
        db.add(brewery)
        db.flush()

        super_admin = User(
            username="admin",
            password_hash=pwd_context.hash("Admin123456"),
            role=RoleEnum.super_admin,
            brewery_id=None,
            is_active=1,
        )
        db.add(super_admin)

        brewery_admin = User(
            username="brewery_admin",
            password_hash=pwd_context.hash("Brewery123"),
            role=RoleEnum.brewery_admin,
            brewery_id=brewery.id,
            is_active=1,
        )
        db.add(brewery_admin)

        brewer = User(
            username="brewer",
            password_hash=pwd_context.hash("Brewer123"),
            role=RoleEnum.brewer,
            brewery_id=brewery.id,
            is_active=1,
        )
        db.add(brewer)

        operator = User(
            username="operator",
            password_hash=pwd_context.hash("Operator123"),
            role=RoleEnum.operator,
            brewery_id=brewery.id,
            is_active=1,
        )
        db.add(operator)

        malts = [
            {"name": "基础淡色麦芽", "potential_yield": 385.0, "quantity": 500, "unit": "kg"},
            {"name": "慕尼黑麦芽", "potential_yield": 370.0, "quantity": 200, "unit": "kg"},
            {"name": "焦糖麦芽 60L", "potential_yield": 350.0, "quantity": 100, "unit": "kg"},
            {"name": "巧克力麦芽", "potential_yield": 340.0, "quantity": 50, "unit": "kg"},
            {"name": "小麦麦芽", "potential_yield": 380.0, "quantity": 150, "unit": "kg"},
        ]
        for m in malts:
            item = InventoryItem(
                brewery_id=brewery.id,
                type=InventoryTypeEnum.malt,
                name=m["name"],
                quantity=m["quantity"],
                unit=m["unit"],
                potential_yield=m["potential_yield"],
                min_stock=20.0,
            )
            db.add(item)

        hops = [
            {"name": "Cascade (卡斯卡特)", "default_aa": 7.5, "harvest_year": 2024, "quantity": 5.0, "unit": "kg"},
            {"name": "Centennial (百年)", "default_aa": 10.0, "harvest_year": 2024, "quantity": 3.0, "unit": "kg"},
            {"name": "Chinook (奇努克)", "default_aa": 12.0, "harvest_year": 2024, "quantity": 3.0, "unit": "kg"},
            {"name": "Mosaic (马赛克)", "default_aa": 11.5, "harvest_year": 2024, "quantity": 4.0, "unit": "kg"},
            {"name": "Citra (西楚)", "default_aa": 12.0, "harvest_year": 2024, "quantity": 4.0, "unit": "kg"},
            {"name": "Saaz (萨兹)", "default_aa": 3.5, "harvest_year": 2024, "quantity": 2.0, "unit": "kg"},
        ]
        for h in hops:
            item = InventoryItem(
                brewery_id=brewery.id,
                type=InventoryTypeEnum.hop,
                name=h["name"],
                quantity=h["quantity"],
                unit=h["unit"],
                default_aa=h["default_aa"],
                harvest_year=h["harvest_year"],
                storage_temp=-5.0,
                min_stock=0.5,
            )
            db.add(item)

        yeasts = [
            {"name": "US-05 美式艾尔酵母", "quantity": 20.0, "unit": "pkg"},
            {"name": "S-04 英式艾尔酵母", "quantity": 15.0, "unit": "pkg"},
            {"name": "W-34/70 拉格酵母", "quantity": 15.0, "unit": "pkg"},
            {"name": "T-58 比利时酵母", "quantity": 10.0, "unit": "pkg"},
            {"name": "WB-06 小麦酵母", "quantity": 10.0, "unit": "pkg"},
        ]
        for y in yeasts:
            item = InventoryItem(
                brewery_id=brewery.id,
                type=InventoryTypeEnum.yeast,
                name=y["name"],
                quantity=y["quantity"],
                unit=y["unit"],
                min_stock=5.0,
            )
            db.add(item)

        adjuncts = [
            {"name": "乳糖", "quantity": 10.0, "unit": "kg"},
            {"name": "燕麦片", "quantity": 20.0, "unit": "kg"},
            {"name": "玉米片", "quantity": 15.0, "unit": "kg"},
        ]
        for a in adjuncts:
            item = InventoryItem(
                brewery_id=brewery.id,
                type=InventoryTypeEnum.adjunct,
                name=a["name"],
                quantity=a["quantity"],
                unit=a["unit"],
                min_stock=5.0,
            )
            db.add(item)

        db.commit()
        print("Database seeded successfully!")
        print()
        print("默认账号:")
        print("  超级管理员: admin / Admin123456")
        print("  酒坊管理员: brewery_admin / Brewery123")
        print("  酿酒师:     brewer / Brewer123")
        print("  操作员:     operator / Operator123")
        print()
        print("示例酒坊: 示例精酿酒坊")
        print("已预置麦芽/酒花/酵母/辅料库存数据")
    except Exception as e:
        db.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
