from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from database import db
from config import ADMIN_ID
from utils import states
from utils.keyboards import admin_keyboard, main_menu_keyboard
from utils.locales import get_text

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry point for admin panel."""
    # Security check
    if update.effective_user.id != ADMIN_ID:
        return
    
    await update.message.reply_text(
        "🛠 Admin Panel",
        reply_markup=admin_keyboard()
    )
    return states.ADMIN_PANEL

async def admin_options(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin menu choices."""
    text = update.message.text
    
    if text == "📢 Broadcast":
        await update.message.reply_text(
            "Enter the message to broadcast to all users:",
            reply_markup=ReplyKeyboardRemove()
        )
        return states.ADMIN_BROADCAST
        
    elif text == "📊 Detailed Stats":
        stats = db.get_stats()
        blood_counts = stats.get('blood_counts', {})
        
        msg = f"📊 **Detailed Statistics**\n\n"
        msg += f"👥 Total Users: {stats['total_users']}\n"
        msg += f"🩸 Total Donors: {stats['total_donors']}\n\n"
        msg += "**Donors by Blood Type:**\n"
        
        for blood, count in blood_counts.items():
            msg += f"- {blood}: {count}\n"
            
        await update.message.reply_text(msg, parse_mode='Markdown')
        return states.ADMIN_PANEL
        
    elif text == "🚫 Ban User":
        await update.message.reply_text(
            "Enter the Telegram ID of the user to ban:",
            reply_markup=ReplyKeyboardRemove()
        )
        return states.ADMIN_BAN
        
    elif text == "✅ Unban User":
         # Re-use ban state but set a flag? Or just handle same logic. 
         # Let's make it simple: asking for ID to unban.
         context.user_data['ban_action'] = 'unban'
         await update.message.reply_text(
            "Enter the Telegram ID of the user to UNBAN:",
            reply_markup=ReplyKeyboardRemove()
        )
         return states.ADMIN_BAN

    elif text == "Back to Bot":
        # Check user lang to show correct menu
        user = db.get_user(update.effective_user.id)
        lang = user.get('language', 'ar') if user else 'ar'
        await update.message.reply_text("🔙 Main Menu", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    else:
        await update.message.reply_text("Select an option.", reply_markup=admin_keyboard())
        return states.ADMIN_PANEL

async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send broadcast message."""
    message = update.message.text
    
    # Get all users
    users = db.get_all_users()
    count = 0
    
    status_msg = await update.message.reply_text(f"🚀 Sending broadcast to {len(users)} users...")
    
    for user_id in users:
        try:
            await context.bot.send_message(chat_id=user_id, text=message)
            count += 1
        except Exception:
            pass # Blocked or deleted
            
    await update.message.reply_text(
        f"✅ Broadcast complete.\nSuccessfully sent to {count}/{len(users)} users.",
        reply_markup=admin_keyboard()
    )
    return states.ADMIN_PANEL

async def admin_ban_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Process ban/unban."""
    try:
        user_id = int(update.message.text)
    except ValueError:
        await update.message.reply_text("Invalid ID. Please enter a number.")
        return states.ADMIN_BAN
        
    action = context.user_data.get('ban_action', 'ban')
    
    if action == 'unban':
        db.unban_user(user_id)
        await update.message.reply_text(f"✅ User {user_id} has been UNBANNED.", reply_markup=admin_keyboard())
    else:
        db.ban_user(user_id)
        await update.message.reply_text(f"🚫 User {user_id} has been BANNED.", reply_markup=admin_keyboard())
    
    # Reset action
    context.user_data['ban_action'] = 'ban'
    return states.ADMIN_PANEL
