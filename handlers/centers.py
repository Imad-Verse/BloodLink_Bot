import json
import os
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard
from utils import states

# Load centers data
CENTERS_FILE = os.path.join("data", "centers_dz.json")
centers_data = []

def load_centers():
    global centers_data
    if os.path.exists(CENTERS_FILE):
        with open(CENTERS_FILE, 'r', encoding='utf-8') as f:
            centers_data = json.load(f)

load_centers()

async def show_centers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    from database import db
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    # Simple list for now. In future, filter by state.
    msg = get_text("centers_title", lang) + "\n\n"
    
    # Filter by user's state if available to prioritize?
    # For now, just show all or top 5.
    
    for center in centers_data:
        name = center.get(f'name_{lang}') or center.get('name_en')
        phone = center.get('phone')
        city = center.get('city_ar') # Default to Arabic city name for now or map it
        
        msg += f"🏥 *{name}*\n"
        msg += f"📍 {city}\n"
        msg += f"📞 {phone}\n\n"
        
    await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=main_menu_keyboard(lang))
