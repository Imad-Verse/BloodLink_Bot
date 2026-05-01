import re
import logging
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from database import db
from utils import states
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard, blood_type_keyboard, privacy_keyboard, request_phone_keyboard, dnd_keyboard
from handlers.location_new import start_location_picker

logger = logging.getLogger(__name__)

async def edit_profile_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry point for Edit Profile."""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    context.user_data['lang'] = lang
    
    # Check if user is donor
    if not user or not user.get('is_donor'):
        await update.message.reply_text("⛔ " + get_text("error_not_donor", lang))
        return ConversationHandler.END

    btns = [
        [get_text("btn_edit_phone", lang), get_text("btn_edit_location", lang)],
        [get_text("btn_edit_blood", lang), get_text("btn_edit_privacy", lang)],
        [get_text("btn_back", lang)]
    ]
    kb = ReplyKeyboardMarkup(btns, resize_keyboard=True)
    
    await update.message.reply_text(get_text("edit_menu_inst", lang), reply_markup=kb)
    return states.EDIT_MENU

async def handle_edit_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    if text == get_text("btn_back", lang):
        await update.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    if text == get_text("btn_edit_phone", lang):
        await update.message.reply_text(
            get_text("edit_phone_prompt", lang), 
            reply_markup=request_phone_keyboard(lang)
        )
        return states.EDIT_PHONE
        
    elif text == get_text("btn_edit_location", lang):
        context.user_data['is_editing'] = True
        context.user_data['is_registering_donor'] = False
        
        # Start location picker
        # We assume start_location_picker initializes correctly
        return await start_location_picker(update, context)
        
    elif text == get_text("btn_edit_blood", lang):
        await update.message.reply_text(
            get_text("ask_blood_type", lang),
            reply_markup=blood_type_keyboard()
        )
        return states.EDIT_BLOOD
        
    elif text == get_text("btn_edit_privacy", lang):
        await update.message.reply_text(
            get_text("ask_privacy", lang),
            reply_markup=privacy_keyboard(lang)
        )
        return states.EDIT_PRIVACY
        
    else:
        # Unknown, show menu again
        await update.message.reply_text("?", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

async def edit_phone_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    user_id = update.effective_user.id
    text = update.message.text
    
    if text == get_text("btn_back", lang):
        return await edit_profile_start(update, context)
    
    phone1 = None
    phone2 = None
    
    if update.message.contact:
        phone1 = update.message.contact.phone_number
    else:
        text = update.message.text
        # Support multiple separators: \ / | ,
        # We also need to be careful with + and spaces
        parts = re.split(r'[\\/|,]', text)
        parts = [p.strip() for p in parts if p.strip()]
        
        if not parts:
            await update.message.reply_text(get_text("error_invalid_phone", lang))
            return states.EDIT_PHONE
            
        phone1 = parts[0]
        if len(parts) > 1:
            phone2 = parts[1]
            
        # Validate both
        phone_regex = r'^\+?[\d\s\-]{8,15}$'
        if not re.match(phone_regex, phone1):
            await update.message.reply_text(get_text("error_invalid_phone", lang))
            return states.EDIT_PHONE
            
        if phone2 and not re.match(phone_regex, phone2):
            await update.message.reply_text(f"⚠️ {phone2} " + get_text("error_invalid_phone", lang))
            return states.EDIT_PHONE
            
    db.add_or_update_user(user_id, phone=phone1, phone2=phone2)
    await update.message.reply_text(get_text("edit_success", lang), reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END

async def edit_blood_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    user_id = update.effective_user.id
    blood = update.message.text
    
    if blood == get_text("btn_back", lang):
        return await edit_profile_start(update, context)
    
    if blood not in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]:
        await update.message.reply_text(get_text("error_invalid", lang))
        return states.EDIT_BLOOD
        
    db.add_or_update_user(user_id, blood_type=blood)
    await update.message.reply_text(get_text("edit_success", lang), reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END

async def edit_privacy_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    user_id = update.effective_user.id
    choice = update.message.text
    
    if choice == get_text("btn_back", lang):
        return await edit_profile_start(update, context)
    
    is_visible = 1
    if choice == get_text("privacy_hidden", lang):
        is_visible = 0
        
    db.add_or_update_user(user_id, is_visible=is_visible)
    await update.message.reply_text(get_text("edit_success", lang), reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END

async def edit_dnd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    context.user_data['lang'] = lang
    
    btns = [
        [get_text("btn_dnd_sleep", lang)],
        [get_text("btn_dnd_off", lang)],
        [get_text("btn_back", lang)]
    ]
    # We should use account_keyboard or dnd_keyboard
    from utils.keyboards import dnd_keyboard
    await update.message.reply_text(
        get_text("dnd_prompt", lang),
        reply_markup=dnd_keyboard(lang)
    )
    return states.EDIT_DND

async def edit_dnd_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    user_id = update.effective_user.id
    text = update.message.text
    
    if text == get_text("btn_back", lang):
        # Go back to account menu? Or edit menu?
        # Since DND is in Account Menu now, let's go back to Account Menu
        from utils.keyboards import account_keyboard
        await update.message.reply_text("👤", reply_markup=account_keyboard(lang))
        return ConversationHandler.END

    dnd_val = None
    if text == get_text("btn_dnd_off", lang):
        dnd_val = None
    elif text == get_text("btn_dnd_sleep", lang):
        dnd_val = "23:00-07:00"
    else:
        # Regex check for 24h range: HH:MM-HH:MM
        if re.match(r'^\d{2}:\d{2}-\d{2}:\d{2}$', text):
            dnd_val = text
        else:
            await update.message.reply_text(get_text("error_invalid", lang))
            return states.EDIT_DND
            
    db.add_or_update_user(user_id, dnd_settings=dnd_val)
    await update.message.reply_text(get_text("dnd_success", lang), reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END
