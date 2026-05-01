from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from database import db
from utils import states
from utils.locales import get_text
from utils.keyboards import lang_keyboard, blood_type_keyboard, donor_intro_keyboard, main_menu_keyboard

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry point: Update user info and show language selection."""
    user = update.effective_user
    db.add_or_update_user(user.id, username=user.username)
    
    # Check if user is already a registered donor
    user_data = db.get_user(user.id)
    if user_data and user_data.get('is_donor'):
        lang = user_data.get('language', 'ar')
        context.user_data['lang'] = lang
        
        # Welcome Back Sequence
        await update.message.reply_text(
            get_text("welcome_back_1", lang),
            parse_mode='Markdown'
        )
        await update.message.reply_text(
            get_text("account_info", lang), # Or just a simple "🏠" or menu prompt
            reply_markup=main_menu_keyboard(lang)
        )
        return ConversationHandler.END

    await update.message.reply_text(
        get_text("select_lang", "en"),
        reply_markup=lang_keyboard()
    )
    return states.LANGUAGE_SELECT

async def language_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle language selection and proceed to role selection."""
    text = update.message.text
    lang_map = {
        "🇩🇿 العربية": "ar",
        "🇬🇧 English": "en",
        "🇫🇷 Français": "fr"
    }
    
    lang = lang_map.get(text)
    if not lang:
        # Check if they sent the text without emoji (fallback)
        if "العربية" in text: lang = "ar"
        elif "English" in text: lang = "en"
        elif "Français" in text: lang = "fr"
        
    if not lang:
        await update.message.reply_text("Please select a valid language from the buttons.")
        return states.LANGUAGE_SELECT
    
    db.add_or_update_user(update.effective_user.id, language=lang)
    context.user_data['lang'] = lang
    
    # Show welcome message
    await update.message.reply_text(
        get_text("welcome", lang)
    )
    
    # Role Selection Buttons
    btns = [
        [get_text("btn_donor", lang)],
        [get_text("btn_seeker", lang)],
        [get_text("btn_volunteer", lang)]
    ]
    markup = ReplyKeyboardMarkup(btns, resize_keyboard=True, one_time_keyboard=True)
    
    await update.message.reply_text(
        get_text("are_you_donor", lang),
        reply_markup=markup
    )
    return states.ROLE_SELECT

async def role_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Route user based on role selection."""
    text = update.message.text
    lang = context.user_data.get('lang', 'ar')
    user_id = update.effective_user.id
    
    if text == get_text("btn_donor", lang):
        # Check if already a donor
        user_data = db.get_user(user_id)
        if user_data and user_data.get('is_donor'):
            await update.message.reply_text(
                get_text("account_info", lang),
                reply_markup=main_menu_keyboard(lang)
            )
            return ConversationHandler.END
            
        # Go to Donor Intro
        await update.message.reply_text(
            get_text("donor_intro", lang),
            reply_markup=donor_intro_keyboard(lang)
        )
        return states.DONOR_INTRO
        
    elif text == get_text("btn_seeker", lang):
        # Go to Seeker Intro
        await update.message.reply_text(
            get_text("seeker_intro", lang),
            reply_markup=ReplyKeyboardRemove()
        )
        # Directly ask for blood type after seeker intro? 
        # The prompt says Seeker Intro text then ask for blood type.
        await update.message.reply_text(
            get_text("ask_blood_type", lang),
            reply_markup=blood_type_keyboard()
        )
        return states.SEEKER_BLOOD

    elif text == get_text("btn_volunteer", lang):
        from handlers import volunteer
        await volunteer.volunteer_start(update, context)
        return states.VOLUNTEER_LOCATION
        
    else:
        await update.message.reply_text("Please select using the buttons.")
        return states.ROLE_SELECT
