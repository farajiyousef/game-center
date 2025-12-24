import asyncio
import logging
import random
from datetime import datetime
from typing import Dict, List

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes
)

from config import config
from database import db

# ============ تنظیمات ============
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# حالت‌های مکالمه
ADD_GAME_PHOTO, ADD_GAME_DESC, BROADCAST, DELETE_GAME = range(4)


class TelegramBot:
    def __init__(self):
        self.application = None

    # ============ دستورات اصلی ============
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        db.add_user({
            'id': user.id,
            'username': user.username,
            'first_name': user.first_name
        })

        keyboard = self.create_main_menu(user.id == config.ADMIN_ID)
        await update.message.reply_text(config.MESSAGES['welcome'], reply_markup=keyboard, parse_mode="HTML")

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(config.MESSAGES['help'], parse_mode="HTML")

    async def support_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(config.MESSAGES['support'], parse_mode="HTML")

    # ============ منوی اصلی ============
    def create_main_menu(self, is_admin=False):
        buttons = [
            [
                InlineKeyboardButton("🎮 گالری بازی", callback_data="gallery"),
                InlineKeyboardButton("🛒 سبد خرید", callback_data="cart")
            ],
            [
                InlineKeyboardButton("📞 پشتیبانی", callback_data="support"),
                InlineKeyboardButton("ℹ️ راهنما", callback_data="help")
            ]
        ]

        if is_admin:
            buttons.append([InlineKeyboardButton(
                "👑 پنل ادمین", callback_data="admin_panel")])

        return InlineKeyboardMarkup(buttons)

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()

        data = query.data

        if data == "gallery":
            await self.show_gallery(update, context)
        elif data == "cart":
            await self.show_cart(update, context)
        elif data == "support":
            await self.show_support(update, context)
        elif data == "help":
            await self.show_help(update, context)
        elif data == "admin_panel":
            await self.show_admin_panel(update, context)
        elif data == "admin_stats":
            await self.admin_stats_command(update, context)
        elif data == "admin_broadcast":
            await self.admin_broadcast_start(update, context)
        elif data == "admin_games":
            await self.admin_manage_games(update, context)
        elif data == "admin_list_games":
            await self.admin_list_games_handler(update, context)
        elif data == "admin_delete_game":
            await self.admin_delete_game_input(update, context)
        elif data == "main_menu":
            await self.show_main_menu(update, context)
        elif data.startswith("game_"):
            game_id = int(data.split("_")[1])
            await self.show_game_detail(update, context, game_id)
        elif data.startswith("add_cart_"):
            game_id = int(data.split("_")[2])
            await self.add_to_cart(update, context, game_id)
        elif data.startswith("remove_cart_"):
            game_id = int(data.split("_")[2])
            await self.remove_from_cart(update, context, game_id)
        elif data == "clear_cart":
            await self.clear_cart(update, context)
        elif data == "send_support":
            await self.send_to_support(update, context)
        elif data == "confirm_order":
            await self.confirm_order(update, context)
        elif data == "admin_add_game":
            await self.start_add_game(update, context)
        elif data.startswith("gallery_page_"):
            page = int(data.split("_")[2])
            await self.show_gallery(update, context, page)

    # ============ گالری بازی ============
    async def show_gallery(self, update: Update, context: ContextTypes.DEFAULT_TYPE, page=1):
        query = update.callback_query
        games = db.get_all_games(page)

        if not games:
            text = "🎮 گالری بازی‌ها\n\n📭 هیچ بازی‌ای وجود ندارد."
            keyboard = InlineKeyboardMarkup(
                [[InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")]])
        else:
            text = f"🎮 گالری بازی‌ها\n\n📄 صفحه {page}\n👇 برای مشاهده جزئیات کلیک کنید:\n\n"
            keyboard_buttons = []

            for game in games:
                text += f"🎮 {game['title']}\n"
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        f"🎮 {game['title'][:20]}", callback_data=f"game_{game['id']}")
                ])

            nav_buttons = []
            if page > 1:
                nav_buttons.append(InlineKeyboardButton(
                    "⏪ قبلی", callback_data=f"gallery_page_{page-1}"))

            nav_buttons.append(InlineKeyboardButton(
                f"📄 {page}", callback_data="page_info"))

            next_games = db.get_all_games(page + 1)
            if next_games:
                nav_buttons.append(InlineKeyboardButton(
                    "⏩ بعدی", callback_data=f"gallery_page_{page+1}"))

            if nav_buttons:
                keyboard_buttons.append(nav_buttons)

            keyboard_buttons.append([InlineKeyboardButton(
                "🏠 منوی اصلی", callback_data="main_menu")])
            keyboard = InlineKeyboardMarkup(keyboard_buttons)

        if query:
            await query.edit_message_text(text, reply_markup=keyboard)
        else:
            await update.message.reply_text(text, reply_markup=keyboard)

    async def show_game_detail(self, update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: int):
        query = update.callback_query
        user = update.effective_user
        game = db.get_game(game_id)

        if not game:
            await query.answer("❌ بازی یافت نشد", show_alert=True)
            return

        cart_items = db.get_cart_items(user.id)
        is_in_cart = any(item['game_id'] == game_id for item in cart_items)

        text = f"""
🎮 <b>{game['title']}</b>

📝 <b>توضیحات:</b>
{game['description']}

📅 <b>تاریخ اضافه شدن:</b>
{game['created_at'].strftime('%Y/%m/%d') if game.get('created_at') else 'نامشخص'}
        """

        keyboard = []
        if is_in_cart:
            keyboard.append([InlineKeyboardButton(
                "🗑️ حذف از سبد", callback_data=f"remove_cart_{game_id}")])
        else:
            keyboard.append([InlineKeyboardButton(
                "➕ افزودن به سبد", callback_data=f"add_cart_{game_id}")])

        keyboard.append([
            InlineKeyboardButton("🔙 بازگشت", callback_data="gallery"),
            InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")
        ])

        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )

    async def add_to_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: int):
        query = update.callback_query
        user = update.effective_user

        success = db.add_to_cart(user.id, game_id)
        if success:
            await query.answer("✅ به سبد خرید اضافه شد", show_alert=True)
            await self.show_game_detail(update, context, game_id)
        else:
            await query.answer("❌ محدودیت تعداد سبد خرید", show_alert=True)

    async def remove_from_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE, game_id: int):
        query = update.callback_query
        user = update.effective_user

        success = db.remove_from_cart(user.id, game_id)
        if success:
            await query.answer("✅ از سبد خرید حذف شد", show_alert=True)
            await self.show_game_detail(update, context, game_id)
        else:
            await query.answer("❌ خطا در حذف", show_alert=True)

    # ============ سبد خرید ============
    async def show_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user
        cart_items = db.get_cart_items(user.id)

        if not cart_items:
            text = "🛒 سبد خرید شما خالی است\n\n🎮 برای افزودن بازی به سبد خرید، به گالری بازی مراجعه کنید."
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "🎮 گالری بازی", callback_data="gallery")],
                [InlineKeyboardButton(
                    "🏠 منوی اصلی", callback_data="main_menu")]
            ])
        else:
            text = f"🛒 سبد خرید شما\n\n📋 تعداد آیتم‌ها: {len(cart_items)}\n\n"
            keyboard_buttons = []

            for item in cart_items:
                text += f"🎮 {item['title']}\n"
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        f"❌ حذف {item['title'][:15]}", callback_data=f"remove_cart_{item['game_id']}")
                ])

            keyboard_buttons.append([
                InlineKeyboardButton(
                    "🗑️ پاک کردن همه", callback_data="clear_cart"),
                InlineKeyboardButton("📤 ارسال به پشتیبانی",
                                     callback_data="send_support")
            ])

            keyboard_buttons.append([
                InlineKeyboardButton("🎮 ادامه خرید", callback_data="gallery"),
                InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")
            ])

            keyboard = InlineKeyboardMarkup(keyboard_buttons)

        if query:
            await query.edit_message_text(text, reply_markup=keyboard)
        else:
            await update.message.reply_text(text, reply_markup=keyboard)

    async def clear_cart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        success = db.clear_cart(user.id)
        if success:
            await query.answer("✅ سبد خرید پاک شد", show_alert=True)
            await self.show_cart(update, context)
        else:
            await query.answer("❌ خطا در پاک کردن سبد", show_alert=True)

    async def send_to_support(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user
        cart_items = db.get_cart_items(user.id)

        if not cart_items:
            await query.answer("❌ سبد خرید خالی است", show_alert=True)
            return

        text = f"""
📋 تایید سفارش

👤 کاربر: {user.first_name or 'کاربر'} (@{user.username or 'بدون یوزرنیم'})
📦 تعداد بازی‌ها: {len(cart_items)}

👇 لیست بازی‌ها:
"""
        for item in cart_items:
            text += f"• {item['title']}\n"

        text += f"""

📞 پشتیبانی: {config.SUPPORT_USERNAME}

✅ آیا از ارسال این سفارش به پشتیبانی مطمئن هستید؟
        """

        keyboard = InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✅ بله، ارسال کن", callback_data="confirm_order"),
                InlineKeyboardButton("❌ خیر، بازگشت", callback_data="cart")
            ]
        ])

        await query.edit_message_text(text, reply_markup=keyboard)

    async def confirm_order(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user
        cart_items = db.get_cart_items(user.id)

        if not cart_items:
            await query.answer("❌ سبد خرید خالی است", show_alert=True)
            return

        order_code = db.create_order(user.id, cart_items)

        text = config.MESSAGES['order_confirm'].format(
            count=len(cart_items),
            time=datetime.now().strftime('%Y/%m/%d %H:%M'),
            support=config.SUPPORT_USERNAME
        )

        if config.CHANNEL_ID:
            try:
                channel_text = f"""
📦 سفارش جدید

👤 کاربر: {user.first_name} (@{user.username or 'بدون یوزرنیم'})
🆔 کد سفارش: {order_code}
📦 تعداد: {len(cart_items)}
⏰ زمان: {datetime.now().strftime('%Y/%m/%d %H:%M')}

📞 برای پیگیری با کاربر تماس بگیرید.
                """

                await context.bot.send_message(chat_id=config.CHANNEL_ID, text=channel_text)
            except Exception as e:
                logger.error(f"خطا در ارسال به کانال: {e}")

        await query.edit_message_text(text, parse_mode="HTML")

    # ============ پشتیبانی و راهنما ============
    async def show_support(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        text = f"""
📞 پشتیبانی

برای ارتباط با پشتیبانی می‌توانید از طریق آیدی زیر اقدام کنید:

{config.SUPPORT_USERNAME}

⏰ ساعات پاسخگویی: هر روز از ۹ صبح تا ۱۰ شب
        """

        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")]])
        await query.edit_message_text(text, reply_markup=keyboard)

    async def show_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        text = """
📖 راهنمای استفاده

🎮 گالری بازی:
• مشاهده تمام بازی‌های موجود
• افزودن بازی به سبد خرید

🛒 سبد خرید:
• مشاهده بازی‌های انتخاب شده
• حذف بازی از سبد
• ارسال سفارش به پشتیبانی

📞 پشتیبانی:
• ارتباط با تیم پشتیبانی
• پیگیری سفارشات

⚠️ نکات مهم:
• حداکثر ۱۰ بازی در سبد خرید
• سفارشات به پشتیبانی ارسال می‌شوند
• پرداخت از طریق پشتیبانی انجام می‌شود
        """

        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")]])
        await query.edit_message_text(text, reply_markup=keyboard)

    # ============ پنل ادمین ============
    async def show_admin_panel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        message = """
👑 **پنل مدیریت ربات**

👇 گزینه مورد نظر را انتخاب کنید:
        """

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "➕ افزودن بازی", callback_data="admin_add_game")],
            [InlineKeyboardButton(
                "📊 آمار سیستم", callback_data="admin_stats")],
            [InlineKeyboardButton(
                "📢 ارسال همگانی", callback_data="admin_broadcast")],
            [InlineKeyboardButton("🎮 مدیریت بازی‌ها",
                                  callback_data="admin_games")],
            [InlineKeyboardButton("🏠 منوی اصلی", callback_data="main_menu")]
        ])

        await query.edit_message_text(message, reply_markup=keyboard, parse_mode="HTML")

    async def admin_manage_games(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        message = """
🎮 **مدیریت بازی‌ها**

👇 عملیات مورد نظر را انتخاب کنید:
        """

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "📋 لیست بازی‌ها", callback_data="admin_list_games")],
            [InlineKeyboardButton(
                "🗑️ حذف بازی", callback_data="admin_delete_game")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
        ])

        await query.edit_message_text(message, reply_markup=keyboard, parse_mode="HTML")

    async def admin_list_games_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        games = db.get_all_games_list()

        if not games:
            message = "📭 هیچ بازی‌ای در دیتابیس وجود ندارد."
        else:
            message = "🎮 **لیست بازی‌ها**\n\n"
            active_count = 0

            for game in games:
                status = "✅" if game['is_active'] else "❌"
                message += f"{status} `{game['id']:03d}` - {game['title']}\n"
                if game['is_active']:
                    active_count += 1

            message += f"\n📊 **آمار:**\n"
            message += f"• فعال: {active_count}\n"
            message += f"• غیرفعال: {len(games) - active_count}\n"
            message += f"• مجموع: {len(games)}\n\n"
            message += "🗑️ **برای حذف:** آیدی بازی را یادداشت کنید"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "🗑️ حذف بازی", callback_data="admin_delete_game")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_games")]
        ])

        await query.edit_message_text(message, reply_markup=keyboard, parse_mode="HTML")

    # ============ آمار سیستم ============
    async def admin_stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        stats = db.get_stats()

        message = f"""
📊 **آمار سیستم ربات**

👥 **کاربران:**
• کل کاربران: {stats['total_users']:,}
• فعال امروز: {stats['active_today']:,}

🎮 **بازی‌ها:**
• بازی‌های فعال: {stats['total_games']:,}

🛒 **سبد خرید:**
• آیتم‌های سبد: {stats['total_cart_items']:,}

📦 **سفارشات:**
• سفارشات کل: {stats['total_orders']:,}

⏰ **آخرین بروزرسانی:**
{datetime.now().strftime('%Y/%m/%d %H:%M:%S')}
        """

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 بروزرسانی", callback_data="admin_stats")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
        ])

        await query.edit_message_text(message, reply_markup=keyboard, parse_mode="HTML")

    # ============ برودکست ============
    async def admin_broadcast_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        await query.message.reply_text(
            "📢 **ارسال پیام همگانی**\n\n"
            "لطفاً پیام خود را ارسال کنید:\n"
            "(می‌توانید از HTML استفاده کنید)\n\n"
            "برای لغو /cancel",
            parse_mode="HTML",
            reply_markup=ReplyKeyboardMarkup([["❌ لغو"]], resize_keyboard=True)
        )

        return BROADCAST

    async def admin_broadcast_send(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        message_text = update.message.text

        if message_text == "❌ لغو":
            await update.message.reply_text("❌ عملیات لغو شد", reply_markup=ReplyKeyboardRemove())
            return ConversationHandler.END

        await update.message.reply_text("⏳ در حال ارسال به کاربران...", reply_markup=ReplyKeyboardRemove())

        users = db.get_all_users()
        success = 0
        failed = 0

        for user_data in users:
            try:
                await context.bot.send_message(
                    chat_id=user_data['user_id'],
                    text=message_text,
                    parse_mode="HTML"
                )
                success += 1
                await asyncio.sleep(0.1)
            except Exception as e:
                failed += 1

        total = len(users)
        success_rate = (success / total * 100) if total > 0 else 0

        await update.message.reply_text(
            f"✅ **گزارش برودکست**\n\n"
            f"👥 کل کاربران: {total:,}\n"
            f"✅ ارسال موفق: {success:,}\n"
            f"❌ ارسال ناموفق: {failed:,}\n"
            f"📊 درصد موفقیت: {success_rate:.1f}%\n\n"
            f"⏰ زمان: {datetime.now().strftime('%Y/%m/%d %H:%M')}",
            parse_mode="HTML"
        )

        db.add_admin_log(user.id, "BROADCAST",
                         details=f"Sent to {success}/{total} users")

        return ConversationHandler.END

    # ============ حذف بازی ============
    async def admin_delete_game_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        await query.message.reply_text(
            "🗑️ **حذف بازی**\n\n"
            "لطفاً آیدی بازی مورد نظر را ارسال کنید:\n"
            "(برای دریافت آیدی از گزینه «لیست بازی‌ها» استفاده کنید)\n\n"
            "برای لغو /cancel",
            parse_mode="HTML",
            reply_markup=ReplyKeyboardMarkup([["❌ لغو"]], resize_keyboard=True)
        )

        return DELETE_GAME

    async def admin_delete_game_process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        text = update.message.text

        if text == "❌ لغو":
            await update.message.reply_text("❌ عملیات لغو شد", reply_markup=ReplyKeyboardRemove())
            return ConversationHandler.END

        try:
            game_id = int(text)

            cursor = db.connection.cursor(dictionary=True)
            cursor.execute("SELECT title FROM games WHERE id = %s", (game_id,))
            game = cursor.fetchone()
            cursor.close()

            if not game:
                await update.message.reply_text(
                    f"❌ بازی با آیدی {game_id} یافت نشد!\n"
                    "لطفاً آیدی معتبر وارد کنید یا /cancel بزنید.",
                    reply_markup=ReplyKeyboardMarkup(
                        [["❌ لغو"]], resize_keyboard=True)
                )
                return DELETE_GAME

            success = db.delete_game(game_id)

            if success:
                await update.message.reply_text(
                    f"✅ بازی **{game['title']}** (آیدی: {game_id}) با موفقیت حذف شد!\n\n"
                    f"📝 بازی از گالری مخفی شد.",
                    parse_mode="HTML",
                    reply_markup=ReplyKeyboardRemove()
                )

                db.add_admin_log(user.id, "DELETE_GAME",
                                 game_id, f"Deleted: {game['title']}")
            else:
                await update.message.reply_text(
                    f"❌ خطا در حذف بازی!\n"
                    "ممکن است بازی قبلاً حذف شده باشد.",
                    reply_markup=ReplyKeyboardRemove()
                )

            return ConversationHandler.END

        except ValueError:
            await update.message.reply_text(
                "❌ آیدی باید عدد باشد!\n"
                "لطفاً عدد وارد کنید یا /cancel بزنید.",
                reply_markup=ReplyKeyboardMarkup(
                    [["❌ لغو"]], resize_keyboard=True)
            )
            return DELETE_GAME

    # ============ افزودن بازی ============
    async def start_add_game(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        if user.id != config.ADMIN_ID:
            await query.answer("❌ دسترسی رد شد", show_alert=True)
            return

        await query.message.reply_text(
            "🎮 افزودن بازی جدید\n\nلطفاً عکس بازی را ارسال کنید:",
            reply_markup=ReplyKeyboardMarkup([["❌ لغو"]], resize_keyboard=True)
        )

        return ADD_GAME_PHOTO

    async def add_game_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message.photo:
            await update.message.reply_text("❌ لطفاً یک عکس ارسال کنید!")
            return ADD_GAME_PHOTO

        photo = update.message.photo[-1]
        context.user_data['game_photo'] = photo.file_id

        await update.message.reply_text(
            "✅ عکس دریافت شد\n\n📝 لطفاً عنوان و توضیحات بازی را به این فرمت ارسال کنید:\n\nعنوان بازی\nتوضیحات بازی"
        )

        return ADD_GAME_DESC

    async def add_game_description(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = update.message.text

        if not text or '\n' not in text:
            await update.message.reply_text("❌ فرمت اشتباه! لطفاً در دو خط جداگانه ارسال کنید.")
            return ADD_GAME_DESC

        lines = text.split('\n', 1)
        title = lines[0].strip()
        description = lines[1].strip()

        game_id = db.add_game(
            title=title,
            description=description,
            photo_id=context.user_data['game_photo'],
            added_by=update.effective_user.id
        )

        if config.CHANNEL_ID:
            try:
                channel_text = f"""
🎮 بازی جدید اضافه شد!

🏷️ {title}
📝 {description[:100]}...

👇 برای مشاهده در ربات کلیک کنید:
                """

                keyboard = InlineKeyboardMarkup([
                    [InlineKeyboardButton(
                        "🎮 مشاهده در ربات",
                        url=f"https://t.me/{(await context.bot.get_me()).username}?start=game_{game_id}"
                    )]
                ])

                await context.bot.send_photo(
                    chat_id=config.CHANNEL_ID,
                    photo=context.user_data['game_photo'],
                    caption=channel_text,
                    reply_markup=keyboard
                )
            except Exception as e:
                logger.error(f"خطا در ارسال به کانال: {e}")

        await update.message.reply_text(
            f"✅ بازی با موفقیت اضافه شد!\n\n🏷️ {title}\n🆔 کد: {game_id}",
            reply_markup=ReplyKeyboardRemove()
        )

        context.user_data.clear()
        return ConversationHandler.END

    async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = update.effective_user

        keyboard = self.create_main_menu(user.id == config.ADMIN_ID)

        await query.edit_message_text(
            config.MESSAGES['welcome'],
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("❌ عملیات لغو شد.", reply_markup=ReplyKeyboardRemove())
        if 'game_photo' in context.user_data:
            context.user_data.clear()
        return ConversationHandler.END

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        text = update.message.text

        if text not in ["❌ لغو"]:
            keyboard = self.create_main_menu(user.id == config.ADMIN_ID)
            await update.message.reply_text(
                config.MESSAGES['welcome'],
                reply_markup=keyboard,
                parse_mode="HTML"
            )

    # ============ تنظیم هندلرها ============
    def setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(
            CommandHandler("support", self.support_command))

        add_game_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(
                self.start_add_game, pattern='^admin_add_game$')],
            states={
                ADD_GAME_PHOTO: [
                    MessageHandler(filters.PHOTO, self.add_game_photo),
                    MessageHandler(filters.TEXT & ~
                                   filters.COMMAND, self.add_game_photo)
                ],
                ADD_GAME_DESC: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND,
                                   self.add_game_description)
                ]
            },
            fallbacks=[CommandHandler("cancel", self.cancel)],
            allow_reentry=True
        )
        self.application.add_handler(add_game_conv)

        broadcast_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(
                self.admin_broadcast_start, pattern='^admin_broadcast$')],
            states={
                BROADCAST: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND,
                                   self.admin_broadcast_send)
                ]
            },
            fallbacks=[CommandHandler("cancel", self.cancel)],
            allow_reentry=True
        )
        self.application.add_handler(broadcast_conv)

        delete_game_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(
                self.admin_delete_game_input, pattern='^admin_delete_game$')],
            states={
                DELETE_GAME: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND,
                                   self.admin_delete_game_process)
                ]
            },
            fallbacks=[CommandHandler("cancel", self.cancel)],
            allow_reentry=True
        )
        self.application.add_handler(delete_game_conv)

        self.application.add_handler(
            CallbackQueryHandler(self.handle_callback))
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, self.handle_message))

    def run(self):
        try:
            self.application = Application.builder().token(config.BOT_TOKEN).build()
            self.setup_handlers()

            print("🤖 ربات در حال اجرا...")
            print(f"👑 ادمین: {config.ADMIN_ID}")
            print(f"📢 کانال: {config.CHANNEL_ID}")
            print(f"📞 پشتیبانی: {config.SUPPORT_USERNAME}")
            print("🔧 برای توقف ربات از Ctrl+C استفاده کنید")

            self.application.run_polling(allowed_updates=Update.ALL_TYPES)

        except Exception as e:
            print(f"❌ خطا در اجرای ربات: {e}")


if __name__ == "__main__":
    if not config.BOT_TOKEN:
        print("❌ توکن ربات تنظیم نشده است!")
        exit(1)

    bot = TelegramBot()
    bot.run()
