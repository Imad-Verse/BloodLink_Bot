from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler
from database import db
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard
from utils import states

async def volunteer_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    
    # Request Location for volunteer activity area
    # Create simple keyboard for location
    from telegram import KeyboardButton, ReplyKeyboardMarkup
    btns = [
        [KeyboardButton(get_text("btn_share_location", lang), request_location=True)],
        [KeyboardButton(get_text("btn_cancel", lang))]
    ]
    kb = ReplyKeyboardMarkup(btns, resize_keyboard=True, one_time_keyboard=True)
    
    await update.message.reply_text(
        get_text("volunteer_intro", lang),
        reply_markup=kb
    )
    return states.VOLUNTEER_LOCATION

async def volunteer_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lang = context.user_data.get('lang', 'ar')
    
    # Check for text (Back/Cancel)
    if update.message.text in [get_text("btn_cancel", lang), get_text("btn_back", lang), "❌", "🔙"]:
        await update.message.reply_text(get_text("operation_cancelled", lang), reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    location = update.message.location
    if not location:
         await update.message.reply_text(get_text("ask_city", lang), reply_markup=main_menu_keyboard(lang)) # Fallback if no location and not cancel
         return ConversationHandler.END
    
    # We could do reverse geocoding here to get state, but for now we just register them.
    # We might assume they are in the same country/region structure as donors if we had that logic reusable.
    # For now, simplistic registration.
    
    # Update User as Volunteer
    db.add_or_update_user(
        user.id, 
        is_volunteer=1,
        # Potentially store lat/long if columns existed, or map to closest state.
        # Since I didn't add lat/long to users table, I'll just mark them as volunteer.
        # Ideally we'd ask for State manually like donors if we need filtering.
        # But Phase 9 instructions said "Volunteer registration flow" - keeping it simple for now.
    )
    
    await update.message.reply_text(
        get_text("volunteer_registered", lang),
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END
