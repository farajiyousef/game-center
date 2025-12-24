"""
مدیریت دیتابیس MySQL با ساخت خودکار دیتابیس
"""

import mysql.connector
import json
from datetime import datetime
from config import config


class Database:
    def __init__(self):
        self.connection = None
        self.connect()
        self.create_database_if_not_exists()  # اول دیتابیس رو بساز
        self.create_tables()  # بعد جدول‌ها رو بساز

    def create_database_if_not_exists(self):
        """ایجاد دیتابیس اگر وجود نداشته باشد"""
        try:
            # اتصال بدون انتخاب دیتابیس
            temp_conn = mysql.connector.connect(
                host=config.MYSQL_CONFIG['host'],
                user=config.MYSQL_CONFIG['user'],
                password=config.MYSQL_CONFIG['password'],
                port=config.MYSQL_CONFIG['port']
            )
            cursor = temp_conn.cursor()

            # ایجاد دیتابیس اگر وجود ندارد
            db_name = config.MYSQL_CONFIG['database']
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"✅ دیتابیس '{db_name}' ایجاد/بررسی شد")

            cursor.close()
            temp_conn.close()

        except Exception as e:
            print(f"❌ خطا در ایجاد دیتابیس: {e}")
            raise

    def connect(self):
        """اتصال به دیتابیس"""
        try:
            self.connection = mysql.connector.connect(
                host=config.MYSQL_CONFIG['host'],
                user=config.MYSQL_CONFIG['user'],
                password=config.MYSQL_CONFIG['password'],
                database=config.MYSQL_CONFIG['database'],
                port=config.MYSQL_CONFIG['port'],
                charset=config.MYSQL_CONFIG['charset']
            )
            print("✅ اتصال به دیتابیس برقرار شد")
        except mysql.connector.Error as e:
            print(f"❌ خطا در اتصال به دیتابیس: {e}")

            # اگر دیتابیس وجود نداشت، دوباره امتحان کن
            if "Unknown database" in str(e):
                print("🔄 در حال ایجاد دیتابیس...")
                self.create_database_if_not_exists()
                self.connect()  # دوباره اتصال برقرار کن
            else:
                self.connection = None
                raise

    def create_tables(self):
        """ایجاد جداول دیتابیس"""
        if not self.connection:
            print("❌ اتصال دیتابیس برقرار نیست")
            return

        tables = [
            # جدول بازی‌ها
            """
            CREATE TABLE IF NOT EXISTS games (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                photo_id VARCHAR(500) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                added_by BIGINT,
                is_active BOOLEAN DEFAULT TRUE,
                INDEX idx_is_active (is_active),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,

            # جدول کاربران
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id BIGINT UNIQUE NOT NULL,
                username VARCHAR(255),
                first_name VARCHAR(255),
                last_name VARCHAR(255),
                language_code VARCHAR(10),
                join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_last_active (last_active)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,

            # جدول سبد خرید
            """
            CREATE TABLE IF NOT EXISTS cart_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id BIGINT NOT NULL,
                game_id INT NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_user_game (user_id, game_id),
                INDEX idx_user_id (user_id),
                INDEX idx_game_id (game_id),
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,

            # جدول سفارشات
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_code VARCHAR(50) UNIQUE NOT NULL,
                user_id BIGINT NOT NULL,
                cart_items JSON NOT NULL,
                status VARCHAR(50) DEFAULT 'pending',
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP NULL,
                support_username VARCHAR(255),
                admin_notes TEXT,
                user_notes TEXT,
                INDEX idx_order_code (order_code),
                INDEX idx_user_id (user_id),
                INDEX idx_status (status),
                INDEX idx_sent_at (sent_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,

            # جدول لاگ ادمین
            """
            CREATE TABLE IF NOT EXISTS admin_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                admin_id BIGINT NOT NULL,
                action VARCHAR(100) NOT NULL,
                target_id VARCHAR(100),
                details TEXT,
                ip_address VARCHAR(45),
                user_agent TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_admin_id (admin_id),
                INDEX idx_action (action),
                INDEX idx_timestamp (timestamp)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,

            # جدول لاگ سیستم
            """
            CREATE TABLE IF NOT EXISTS system_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                log_level VARCHAR(20) NOT NULL,
                module VARCHAR(100) NOT NULL,
                message TEXT NOT NULL,
                details JSON,
                ip_address VARCHAR(45),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_log_level (log_level),
                INDEX idx_module (module),
                INDEX idx_timestamp (timestamp)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        ]

        cursor = self.connection.cursor()
        try:
            for i, table_query in enumerate(tables, 1):
                cursor.execute(table_query)
                print(f"✅ جدول {i}/{len(tables)} ایجاد شد")

            self.connection.commit()
            print("🎉 همه جداول با موفقیت ایجاد شدند")

        except mysql.connector.Error as e:
            print(f"❌ خطا در ایجاد جداول: {e}")
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    # ============ متدهای بازی ============

    def add_game(self, title, description, photo_id, added_by):
        """افزودن بازی جدید"""
        query = """
            INSERT INTO games (title, description, photo_id, added_by, created_at)
            VALUES (%s, %s, %s, %s, NOW())
        """
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (title, description, photo_id, added_by))
            self.connection.commit()
            game_id = cursor.lastrowid
            return game_id
        except mysql.connector.Error as e:
            print(f"❌ خطا در افزودن بازی: {e}")
            self.connection.rollback()
            return None
        finally:
            cursor.close()

    def delete_game(self, game_id):
        """حذف بازی (Soft Delete)"""
        query = "UPDATE games SET is_active = FALSE WHERE id = %s"
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (game_id,))
            self.connection.commit()
            success = cursor.rowcount > 0
            return success
        except mysql.connector.Error as e:
            print(f"❌ خطا در حذف بازی: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    def get_game(self, game_id):
        """دریافت یک بازی"""
        query = "SELECT * FROM games WHERE id = %s AND is_active = TRUE"
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query, (game_id,))
            return cursor.fetchone()
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت بازی: {e}")
            return None
        finally:
            cursor.close()

    def get_all_games(self, page=1):
        """دریافت همه بازی‌های فعال با صفحه‌بندی"""
        offset = (page - 1) * config.GAMES_PER_PAGE
        query = """
            SELECT * FROM games 
            WHERE is_active = TRUE 
            ORDER BY created_at DESC 
            LIMIT %s OFFSET %s
        """
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query, (config.GAMES_PER_PAGE, offset))
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت بازی‌ها: {e}")
            return []
        finally:
            cursor.close()

    def get_all_games_list(self):
        """دریافت لیست تمام بازی‌ها برای ادمین"""
        query = "SELECT id, title, is_active FROM games ORDER BY id"
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query)
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت لیست بازی‌ها: {e}")
            return []
        finally:
            cursor.close()

    # ============ متدهای کاربران ============

    def add_user(self, user_data):
        """افزودن یا بروزرسانی کاربر"""
        query = """
            INSERT INTO users (user_id, username, first_name, last_name, language_code, join_date, last_active)
            VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
            ON DUPLICATE KEY UPDATE
            username = VALUES(username),
            first_name = VALUES(first_name),
            last_name = VALUES(last_name),
            language_code = VALUES(language_code),
            last_active = NOW()
        """
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (
                user_data['id'],
                user_data.get('username'),
                user_data.get('first_name'),
                user_data.get('last_name'),
                user_data.get('language_code')
            ))
            self.connection.commit()
            return True
        except mysql.connector.Error as e:
            print(f"❌ خطا در ذخیره کاربر: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    def get_all_users(self):
        """دریافت تمام کاربران"""
        query = "SELECT user_id FROM users"
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query)
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت کاربران: {e}")
            return []
        finally:
            cursor.close()

    # ============ متدهای سبد خرید ============

    def add_to_cart(self, user_id, game_id):
        """افزودن به سبد خرید"""
        # بررسی محدودیت تعداد
        count_query = "SELECT COUNT(*) as count FROM cart_items WHERE user_id = %s"
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(count_query, (user_id,))
            result = cursor.fetchone()

            if result['count'] >= config.MAX_GAMES_PER_CART:
                return False

            query = "INSERT IGNORE INTO cart_items (user_id, game_id) VALUES (%s, %s)"
            cursor.execute(query, (user_id, game_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except mysql.connector.Error as e:
            print(f"❌ خطا در افزودن به سبد: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    def remove_from_cart(self, user_id, game_id):
        """حذف از سبد خرید"""
        query = "DELETE FROM cart_items WHERE user_id = %s AND game_id = %s"
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (user_id, game_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except mysql.connector.Error as e:
            print(f"❌ خطا در حذف از سبد: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    def get_cart_items(self, user_id):
        """دریافت سبد خرید کاربر"""
        query = """
            SELECT c.*, g.title, g.description, g.photo_id 
            FROM cart_items c 
            JOIN games g ON c.game_id = g.id 
            WHERE c.user_id = %s AND g.is_active = TRUE
        """
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query, (user_id,))
            return cursor.fetchall()
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت سبد خرید: {e}")
            return []
        finally:
            cursor.close()

    def clear_cart(self, user_id):
        """پاک کردن سبد خرید"""
        query = "DELETE FROM cart_items WHERE user_id = %s"
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (user_id,))
            self.connection.commit()
            return cursor.rowcount > 0
        except mysql.connector.Error as e:
            print(f"❌ خطا در پاک کردن سبد: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    # ============ متدهای سفارشات ============

    def create_order(self, user_id, cart_items):
        """ایجاد سفارش"""
        import random
        order_code = f"ORD{random.randint(100000, 999999)}"

        query = """
            INSERT INTO orders (order_code, user_id, cart_items, support_username) 
            VALUES (%s, %s, %s, %s)
        """
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (
                order_code,
                user_id,
                json.dumps(cart_items, ensure_ascii=False),
                config.SUPPORT_USERNAME
            ))
            self.connection.commit()

            # پاک کردن سبد خرید
            self.clear_cart(user_id)

            return order_code
        except mysql.connector.Error as e:
            print(f"❌ خطا در ایجاد سفارش: {e}")
            self.connection.rollback()
            return None
        finally:
            cursor.close()

    # ============ متدهای آماری ============

    def get_stats(self):
        """دریافت آمار سیستم"""
        stats = {}
        cursor = self.connection.cursor(dictionary=True)

        try:
            # تعداد کاربران
            cursor.execute("SELECT COUNT(*) as count FROM users")
            stats['total_users'] = cursor.fetchone()['count']

            # تعداد بازی‌های فعال
            cursor.execute(
                "SELECT COUNT(*) as count FROM games WHERE is_active = TRUE")
            stats['total_games'] = cursor.fetchone()['count']

            # تعداد سفارشات
            cursor.execute("SELECT COUNT(*) as count FROM orders")
            stats['total_orders'] = cursor.fetchone()['count']

            # تعداد آیتم‌های سبد خرید
            cursor.execute("SELECT COUNT(*) as count FROM cart_items")
            stats['total_cart_items'] = cursor.fetchone()['count']

            # کاربران فعال امروز
            cursor.execute(
                "SELECT COUNT(*) as count FROM users WHERE DATE(last_active) = CURDATE()")
            stats['active_today'] = cursor.fetchone()['count']

            return stats

        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت آمار: {e}")
            return {}
        finally:
            cursor.close()

    # ============ متدهای لاگ ============

    def add_admin_log(self, admin_id, action, target_id=None, details=None):
        """افزودن لاگ ادمین"""
        query = """
            INSERT INTO admin_logs (admin_id, action, target_id, details) 
            VALUES (%s, %s, %s, %s)
        """
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, (admin_id, action, target_id, details))
            self.connection.commit()
            return True
        except mysql.connector.Error as e:
            print(f"❌ خطا در ثبت لاگ: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    # ============ متدهای کمکی ============

    def check_connection(self):
        """بررسی اتصال به دیتابیس"""
        if not self.connection:
            return False
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return True
        except:
            return False

    def get_database_info(self):
        """دریافت اطلاعات دیتابیس"""
        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT DATABASE() as db_name")
            db_info = cursor.fetchone()

            cursor.execute("""
                SELECT 
                    table_name,
                    table_rows,
                    ROUND((data_length + index_length) / 1024 / 1024, 2) as size_mb
                FROM information_schema.tables 
                WHERE table_schema = DATABASE()
            """)
            tables = cursor.fetchall()

            return {
                'database': db_info['db_name'] if db_info else 'Unknown',
                'tables': tables,
                'table_count': len(tables)
            }
        except mysql.connector.Error as e:
            print(f"❌ خطا در دریافت اطلاعات دیتابیس: {e}")
            return {}
        finally:
            cursor.close()

    def close(self):
        """بستن اتصال به دیتابیس"""
        if self.connection:
            self.connection.close()
            print("🔌 اتصال دیتابیس بسته شد")


# ایجاد instance از دیتابیس
db = Database()

if __name__ == "__main__":
    # تست دیتابیس
    print("🧪 تست دیتابیس...")

    if db.check_connection():
        print("✅ دیتابیس آماده است")

        info = db.get_database_info()
        print(f"📊 دیتابیس: {info.get('database', 'Unknown')}")
        print(f"📋 تعداد جدول‌ها: {info.get('table_count', 0)}")

        # نمایش جدول‌ها
        tables = info.get('tables', [])
        for table in tables:
            print(
                f"   • {table['table_name']}: {table['table_rows']} رکورد, {table['size_mb']} MB")
    else:
        print("❌ مشکل در اتصال به دیتابیس")
