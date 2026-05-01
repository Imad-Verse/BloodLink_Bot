from telegram import Update
from telegram.ext import ContextTypes
from database import db
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard

async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    # Get Data
    stats = db.get_detailed_stats()
    top_donors = db.get_top_donors(limit=5)
    total_active = sum(stats.values())
    
    # Build Stats Text
    msg = get_text("stats_title", lang).format(total=total_active)
    
    # Visual Bars
    max_val = max(stats.values()) if stats.values() and max(stats.values()) > 0 else 1
    
    for blood, count in stats.items():
        percentage = int((count / max_val) * 10) # range 0-10
        bar = "█" * percentage + "░" * (10 - percentage)
        msg += f"🅰️ {blood}: {bar} ({count})\n"
        
    msg += "\n" + "_"*20 + "\n\n"
    
    # Build Leaderboard Text
    msg += get_text("leaderboard_title", lang)
    
    if not top_donors:
        msg += "..."
    else:
        for i, donor in enumerate(top_donors, 1):
            name = donor.get('username') or "Hero"
            if name == "Hero" and donor.get('phone'):
                # Mask phone: 0123***89
                phone = str(donor['phone'])
                if len(phone) > 6:
                    name = f"{phone[:3]}***{phone[-2:]}"
                else:
                    name = "Anonymous"
            
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🎗️"
            count = donor.get('donation_count', 0)
            msg += f"{medal} {i}. {name} — {count} 🩸\n"

    await update.message.reply_text(msg, reply_markup=main_menu_keyboard(lang))
