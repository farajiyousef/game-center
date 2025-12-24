"""
تنظیمات ربات تلگرام - بدون نیاز به فایل .env
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class Config:
    """کلاس مدیریت تنظیمات ربات"""

    # ============ تنظیمات تلگرام ============
    BOT_TOKEN = "8204768526:AAG12ZSj-X3Ck5Cp97qr10JeFcGs2GsPm2M"  # توکن ربات شما
    ADMIN_ID = 895714097
    CHANNEL_ID = -1003337272250  # آیدی عددی کانال
    SUPPORT_USERNAME = "@Yousef_Farajii"  # یوزرنیم پشتیبانی

    # ============ تنظیمات دیتابیس MySQL ============
    MYSQL_CONFIG = {
        'host': 'localhost',
        'user': 'root',
        'password': 'y13791029f',
        'database': 'telegram_game_bot',
        'port': 3306,
        'charset': 'utf8mb4',
        'pool_size': 5
    }

    # ============ تنظیمات نمایش ============
    GAMES_PER_PAGE = 5
    MAX_GAMES_PER_CART = 10
    ORDER_COOLDOWN_MINUTES = 10

    # ============ متن‌های سیستمی ============
    MESSAGES = {
        'welcome': "🎮 به ربات بازی‌های ما خوش آمدید!\n\n👇 از منوی زیر انتخاب کنید:",
        'support': f"📞 پشتیبانی: {SUPPORT_USERNAME}",
        'help': "📖 راهنمای استفاده:\n• گالری بازی: مشاهده و افزودن به سبد\n• سبد خرید: مدیریت بازی‌های انتخاب شده\n• ارسال به پشتیبانی",
        'new_game': "🎉 بازی جدید اضافه شد!\n🏷️ {title}\n📝 {description}",
        'order_confirm': "✅ سفارش شما ثبت شد!\n📋 تعداد: {count}\n🕒 زمان: {time}\n📞 پشتیبانی: {support}",
    }


config = Config()
