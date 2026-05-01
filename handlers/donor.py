from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler
import re

from database import db
from utils import states
from utils.locales import get_text
from utils.keyboards import blood_type_keyboard, privacy_keyboard, main_menu_keyboard, consent_keyboard, request_phone_keyboard
from handlers.location_new import start_location_picker

async def donor_intro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    
    await update.message.reply_text(
        get_text("ask_phone", lang),
        reply_markup=request_phone_keyboard(lang)
    )
    return states.DONOR_PHONE

async def donor_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    
    if update.message.contact:
        phone = update.message.contact.phone_number
        context.user_data['auto_phone'] = phone
        await update.message.reply_text(
            get_text("ask_phone_verify", lang),
            reply_markup=ReplyKeyboardRemove()
        )
        return states.DONOR_PHONE
        
    phone_manual = update.message.text
    
    # Input Validation: Check if manual phone is digits and reasonable length
    if not re.match(r'^\+?[\d\s\-]{8,15}$', phone_manual):
        await update.message.reply_text(
            f"{get_text('ask_phone', lang)}\n\n{get_text('error_invalid_phone', lang)}",
            reply_markup=request_phone_keyboard(lang)
        )
        return states.DONOR_PHONE

    auto_phone = context.user_data.get('auto_phone')
    
    if auto_phone:
        if str(auto_phone) == str(phone_manual):
            context.user_data['phone'] = auto_phone
            context.user_data['phone2'] = None
        else:
            context.user_data['phone'] = auto_phone
            context.user_data['phone2'] = phone_manual
    else:
        context.user_data['phone'] = phone_manual
        context.user_data['phone2'] = None
    
    context.user_data['is_registering_donor'] = True # Flag for location handler
    
    # Start Interactive Location Picker
    # Shows country (Algeria implied) and States list immediately
    # await update.message.reply_text(get_text("ask_country", lang)) # Optional: "Select Country" msg, keeping flow natural
    # Actually, start_location_picker will send message "Select State".
    # User requested: "Show country... then list". 
    # Let's verify start_location_picker behavior.
    return await start_location_picker(update, context)

async def donor_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    context.user_data['country'] = update.message.text
    
    await update.message.reply_text(
        get_text("ask_state", lang)
    )
    return states.DONOR_STATE

async def donor_state(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    context.user_data['state'] = update.message.text
    
    await update.message.reply_text(
        get_text("ask_city", lang)
    )
    return states.DONOR_CITY

async def donor_city(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    context.user_data['city'] = update.message.text
    
    await update.message.reply_text(
        get_text("ask_blood_type", lang),
        reply_markup=blood_type_keyboard()
    )
    return states.DONOR_BLOOD

async def donor_blood(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    blood_type = update.message.text
    if blood_type not in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]:
        await update.message.reply_text(get_text("ask_blood_type", lang), reply_markup=blood_type_keyboard())
        return states.DONOR_BLOOD
        
    context.user_data['blood_type'] = blood_type
    
    await update.message.reply_text(
        get_text("ask_privacy", lang),
        reply_markup=privacy_keyboard(lang)
    )
    return states.DONOR_PRIVACY

async def donor_privacy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    choice = update.message.text
    
    is_visible = 1
    if choice == get_text("privacy_hidden", lang):
        is_visible = 0
    
    context.user_data['is_visible'] = is_visible
    
    await update.message.reply_text(
        get_text("terms", lang),
        reply_markup=consent_keyboard(lang)
    )
    return states.DONOR_CONFIRM

async def donor_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    if text == get_text("btn_disagree", lang):
        await update.message.reply_text(
            get_text("operation_cancelled", lang),
            reply_markup=main_menu_keyboard(lang)
        )
        return ConversationHandler.END
        
    # Save everything to DB
    db.add_or_update_user(
        telegram_id=update.effective_user.id,
        phone=context.user_data.get('phone'),
        phone2=context.user_data.get('phone2'),
        country=context.user_data.get('country'),
        state=context.user_data.get('state'),
        city=context.user_data.get('city'),
        state_id=int(context.user_data.get('state_id', 0)),
        daira_id=int(context.user_data.get('daira_id', 0)),
        city_id=int(context.user_data.get('city_id', 0)),
        blood_type=context.user_data.get('blood_type'),
        is_visible=(1 if context.user_data.get('privacy') == 'visible' else 0),
        is_donor=1
    )
    
    await update.message.reply_text(
        get_text("registered_thanks", lang),
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END
