import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
import sys
import os

# Import DB URL from config
try:
    from config import DB_URL
except ImportError:
    DB_URL = "sqlite+aiosqlite:///./test.db"

async def reset_database():
    print("===================================================")
    print("   ĐANG KHỞI TẠO LẠI (RESET) LỊCH SỬ CẢNH BÁO...")
    print("===================================================")
    
    try:
        # Create connection engine
        engine = create_async_engine(DB_URL, echo=False)
        async with engine.begin() as conn:
            dialect = conn.dialect.name
            print(f"📡 CSDL hiện tại: {dialect.upper()}")
            
            if dialect == "sqlite":
                print("🧹 Đang dọn dẹp bảng alert_logs và reset bộ đếm SQLite...")
                await conn.execute(text("DELETE FROM alert_logs;"))
                await conn.execute(text("DELETE FROM sqlite_sequence WHERE name='alert_logs';"))
                print("✅ Đã xóa sạch dữ liệu và reset ID về 1 thành công!")
            else:
                print("🧹 Đang dọn dẹp bảng alert_logs và reset bộ đếm PostgreSQL...")
                await conn.execute(text("TRUNCATE TABLE alert_logs RESTART IDENTITY CASCADE;"))
                print("✅ Đã xóa sạch dữ liệu và reset ID về 1 thành công!")
                
        await engine.dispose()
        print("\n🎉 Hoàn tất! Các ảnh/cảnh báo mới sẽ được tính từ ID 1.")
        print("===================================================")
    except Exception as e:
        print(f"\n❌ Gặp lỗi khi thực hiện reset: {e}")
        print("Mẹo: Hãy chắc chắn các container Docker Database đang chạy.")
        print("===================================================")

if __name__ == "__main__":
    # Fix event loop policy for Windows async execution
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(reset_database())
