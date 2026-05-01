import json
import logging
from math import ceil
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from utils import states
from utils.locales import get_text
from utils.blood_types import get_compatible_donors
from database import db  # Need DB to update user with IDs

logger = logging.getLogger(__name__)

# Load Location Data
DATA = {}
try:
    with open('data/algeria_cities.json', 'r', encoding='utf-8') as f:
        DATA = json.load(f)
except Exception as e:
    logger.error(f"Failed to load location data: {e}")

# Constants
PAGE_SIZE = 15 # 3 columns * 5 rows

# ----------------- Helpers -----------------

def get_states_list():
    try:
        return DATA['Algeria']['DZ']
    except KeyError:
        return []

def get_dairas_list(state_id):
    # Returns list of districts for a state
    states_list = get_states_list()
    state = next((s for s in states_list if str(s['state_id']) == str(state_id).zfill(2)), None)
    if not state: return []
    return state.get('districts', [])

def get_cities_list(state_id, daira_id):
    # Returns list of cities for a daira
    dairas = get_dairas_list(state_id)
    daira = next((d for d in dairas if str(d['district_id']) == str(daira_id)), None)
    if not daira: return []
    return daira.get('cities', [])

def get_name_by_id(items, item_id, id_key, name_key_prefix, lang):
    item = next((i for i in items if str(i[id_key]) == str(item_id)), None)
    if not item: return "Unknown"
    return item.get(f'{name_key_prefix}_{lang}', "Unknown")

def build_keyboard(items, page, total_pages, callback_prefix, lang, extra_btn=None):
    keyboard = []
    row = []
    
    for item in items:
        # Determine keys
        if 'district_name_ar' in item:
            name = item.get(f'district_name_{lang}')
            item_id = item.get('district_id')
        elif 'city_name_ar' in item:
            name = item.get(f'city_name_{lang}')
            item_id = item.get('city_id')
        else:
            name = item.get(f'state_name_{lang}')
            item_id = item.get('state_id')
            
        cb_data = f"{callback_prefix}{item_id}"
        row.append(InlineKeyboardButton(name or "Unknown", callback_data=cb_data))
        
        if len(row) == 3:
            keyboard.append(row)
            row = []
            
    if row:
        keyboard.append(row)
        
    # Navigation
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️", callback_data=f"{callback_prefix}PAGE_{page-1}"))
    
    nav_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="noop"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("➡️", callback_data=f"{callback_prefix}PAGE_{page+1}"))
        
    keyboard.append(nav_row)
    
    if extra_btn:
        keyboard.append([InlineKeyboardButton(extra_btn[0], callback_data=extra_btn[1])])
        
    # Always add Cancel
    cancel_text = "❌ Cancel" if lang == 'en' else "❌ إلغاء"
    if lang == 'fr': cancel_text = "❌ Annuler"
    keyboard.append([InlineKeyboardButton(cancel_text, callback_data="loc_cancel")])
        
    return InlineKeyboardMarkup(keyboard)

# ----------------- Handlers -----------------

async def start_location_picker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['country'] = 'Algeria'
    context.user_data['loc_state_page'] = 0
    await show_states(update, context)
    return states.LOC_SELECT_STATE

async def show_states(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    page = context.user_data.get('loc_state_page', 0)
    
    all_states = get_states_list()
    total_pages = ceil(len(all_states) / PAGE_SIZE)
    
    start_idx = page * PAGE_SIZE
    end_idx = start_idx + PAGE_SIZE
    page_items = all_states[start_idx:end_idx]
    
    search_text = "🔍 البحث برقم الولاية" if lang == 'ar' else "🔍 Search by ID"
    if lang == 'fr': search_text = "🔍 Par matricule"
    
    kb = build_keyboard(
        page_items, page, total_pages, 
        callback_prefix="loc_st_", 
        lang=lang,
        extra_btn=(search_text, "loc_search_id")
    )
    
    msg_text = get_text("ask_state", lang)
    if update.callback_query:
        await update.callback_query.edit_message_text(text=msg_text, reply_markup=kb)
    else:
        await update.message.reply_text(text=msg_text, reply_markup=kb)

async def handle_state_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    lang = context.user_data.get('lang', 'ar')
    
    if "PAGE_" in data:
        page = int(data.split("_")[-1])
        context.user_data['loc_state_page'] = page
        await show_states(update, context)
        return states.LOC_SELECT_STATE
    
    if data == "loc_search_id":
        prompt = "أدخل رقم الولاية (1-58):" if lang == 'ar' else "Enter User ID (1-58):" 
        if lang == 'en': prompt = "Enter State Number (1-58):"
        if lang == 'fr': prompt = "Entrez le numéro (1-58):"
        await query.message.reply_text(prompt)
        return states.LOC_SEARCH_STATE
        
    if data == "loc_cancel":
        await query.message.delete()
        await query.message.reply_text("❌", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    state_id = data.replace("loc_st_", "")
    context.user_data['state_id'] = state_id
    context.user_data['state'] = get_name_by_id(get_states_list(), state_id, 'state_id', 'state_name', lang)
    
    # Go to Daira
    context.user_data['loc_daira_page'] = 0
    await show_dairas(update, context)
    return states.LOC_SELECT_DAIRA

async def show_dairas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    state_id = context.user_data.get('state_id')
    page = context.user_data.get('loc_daira_page', 0)
    
    dairas = get_dairas_list(state_id)
    total_pages = ceil(len(dairas) / PAGE_SIZE)
    
    start_idx = page * PAGE_SIZE
    end_idx = start_idx + PAGE_SIZE
    page_items = dairas[start_idx:end_idx]
    
    back_text = get_text("btn_back", lang)
    
    kb = build_keyboard(
        page_items, page, total_pages,
        callback_prefix="loc_da_",
        lang=lang,
        extra_btn=(back_text, "loc_back_state")
    )
    
    state_name = context.user_data.get('state')
    # Maybe localization for "Select Daira"? reusing "ask_state" or generic text?
    # "Select District / اختر الدائرة"
    ask_daira = "اختر الدائرة 📍" if lang == 'ar' else "Select District 📍"
    if lang == 'fr': ask_daira = "Sélectionnez la Daïra 📍"
    
    msg_text = f"📍 {state_name}\n\n{ask_daira}"
    
    try:
        await update.callback_query.edit_message_text(text=msg_text, reply_markup=kb)
    except:
        await update.message.reply_text(text=msg_text, reply_markup=kb)

async def handle_daira_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    lang = context.user_data.get('lang', 'ar')
    
    if "PAGE_" in data:
        page = int(data.split("_")[-1])
        context.user_data['loc_daira_page'] = page
        await show_dairas(update, context)
        return states.LOC_SELECT_DAIRA
    
    if data == "loc_back_state":
        await show_states(update, context)
        return states.LOC_SELECT_STATE
    
    if data == "loc_cancel":
        await query.message.delete()
        await query.message.reply_text("❌", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    daira_id = data.replace("loc_da_", "")
    context.user_data['daira_id'] = daira_id
    state_id = context.user_data.get('state_id')
    
    # Go to City
    context.user_data['loc_city_page'] = 0
    await show_cities(update, context)
    return states.LOC_SELECT_CITY

async def show_cities(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    state_id = context.user_data.get('state_id')
    daira_id = context.user_data.get('daira_id')
    page = context.user_data.get('loc_city_page', 0)
    
    cities = get_cities_list(state_id, daira_id)
    total_pages = ceil(len(cities) / PAGE_SIZE)
    
    start_idx = page * PAGE_SIZE
    end_idx = start_idx + PAGE_SIZE
    page_items = cities[start_idx:end_idx]
    
    back_text = get_text("btn_back", lang)
    
    kb = build_keyboard(
        page_items, page, total_pages,
        callback_prefix="loc_ct_",
        lang=lang,
        extra_btn=(back_text, "loc_back_daira")
    )
    
    city_lbl = get_text("ask_city", lang)
    msg_text = f"🏘️ {city_lbl}" # Shorten context if needed
    
    await update.callback_query.edit_message_text(text=msg_text, reply_markup=kb)

async def handle_city_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    lang = context.user_data.get('lang', 'ar')

    if "PAGE_" in data:
        page = int(data.split("_")[-1])
        context.user_data['loc_city_page'] = page
        await show_cities(update, context)
        return states.LOC_SELECT_CITY
    
    if data == "loc_back_daira":
        await show_dairas(update, context)
        return states.LOC_SELECT_DAIRA
    
    if data == "loc_cancel":
        await query.message.delete()
        await query.message.reply_text("❌", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    city_id = data.replace("loc_ct_", "")
    context.user_data['city_id'] = city_id
    
    # Resolve names for display
    state_id = context.user_data.get('state_id')
    daira_id = context.user_data.get('daira_id')
    cities = get_cities_list(state_id, daira_id)
    
    city_name = get_name_by_id(cities, city_id, 'city_id', 'city_name', lang)
    context.user_data['city'] = city_name
    
    final_text = f"✅ {city_name}"
    try:
        await query.edit_message_text(text=final_text)
    except: pass

    # Finish
    user_id = update.effective_user.id
    
    if context.user_data.get('is_editing'):
        # Save to DB immediately
        db.add_or_update_user(
            user_id,
            state=context.user_data.get('state'),
            city=context.user_data.get('city'),
            state_id=int(context.user_data.get('state_id', 0)),
            daira_id=int(context.user_data.get('daira_id', 0)),
            city_id=int(context.user_data.get('city_id', 0)),
        )
        await query.message.reply_text(get_text("edit_success", lang))
        # Return to main menu or edit menu?
        # Since we are in a conversation (Edit Profile), we might want to return to EDIT_MENU.
        # But this location picker reuses generic states. 
        # If edit_conv uses LOC states, we can return EDIT_MENU state index if valid?
        # Simpler: End conversation and show main menu.
        from utils.keyboards import main_menu_keyboard
        await query.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    if context.user_data.get('is_registering_donor'):
        from utils.keyboards import blood_type_keyboard
        await query.message.reply_text(
            get_text("ask_blood_type", lang),
            reply_markup=blood_type_keyboard()
        )
        return states.DONOR_BLOOD
    else:
        # Seeker
        from handlers import seeker
        return await seeker.perform_search(update, context)

async def handle_manual_state_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    # Handle Cancel/Back text
    if text in [get_text("btn_cancel", lang), get_text("btn_back", lang), "❌", "🔙", "Cancel", "cancel"]:
        await update.message.reply_text("❌", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    if not text.isdigit():
        await update.message.reply_text("⚠️ 1-58")
        return states.LOC_SEARCH_STATE
        
    state_id = int(text)
    if state_id < 1 or state_id > 58:
        await update.message.reply_text("⚠️ 1-58")
        return states.LOC_SEARCH_STATE
        
    context.user_data['state_id'] = str(state_id).zfill(2)
    context.user_data['state'] = get_name_by_id(get_states_list(), state_id, 'state_id', 'state_name', lang)
    
    context.user_data['loc_daira_page'] = 0
    await show_dairas(update, context)
    return states.LOC_SELECT_DAIRA
