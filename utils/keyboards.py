from telegram import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from utils.locales import get_text

def lang_keyboard():
    keyboard = [
        [KeyboardButton("🇩🇿 العربية"), KeyboardButton("🇺🇸 English"), KeyboardButton("🇫🇷 Français")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def donor_intro_keyboard(lang):
    keyboard = [[KeyboardButton(get_text("btn_continue", lang))]]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def request_phone_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_share_phone", lang), request_contact=True)]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def blood_type_keyboard(lang=None):
    types = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    # 4 per row
    keyboard = [types[i:i + 4] for i in range(0, len(types), 4)]
    
    if lang:
        keyboard.append([KeyboardButton(get_text("btn_back", lang))])
        
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def privacy_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("privacy_visible", lang))],
        [KeyboardButton(get_text("privacy_hidden", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def consent_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_agree", lang)), KeyboardButton(get_text("btn_disagree", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def main_menu_keyboard(lang, is_donor=False):
    keyboard = [
        [KeyboardButton(get_text("menu_search", lang))],
        [KeyboardButton(get_text("btn_become_donor", lang)) if not is_donor else KeyboardButton(get_text("btn_i_donated", lang))],
        [KeyboardButton(get_text("btn_menu_health", lang)), KeyboardButton(get_text("btn_centers", lang))],
        [KeyboardButton(get_text("menu_stats", lang)), KeyboardButton(get_text("menu_my_account", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def donation_rest_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_1_week", lang)), KeyboardButton(get_text("btn_1_month", lang))],
        [KeyboardButton(get_text("btn_3_months", lang))],
        [KeyboardButton(get_text("btn_back", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

def account_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_i_donated", lang))],
        [KeyboardButton(get_text("btn_edit_data", lang)), KeyboardButton(get_text("btn_change_availability", lang))],
        [KeyboardButton(get_text("btn_dnd_settings", lang)), KeyboardButton(get_text("btn_delete_account", lang))],
        [KeyboardButton(get_text("btn_back", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def availability_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_available", lang)), KeyboardButton(get_text("btn_unavailable", lang))],
        [KeyboardButton(get_text("btn_check_status", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def contact_seeker_keyboard(lang, seeker_id):
    keyboard = [
        [InlineKeyboardButton(get_text("btn_yes_help", lang), callback_data=f"help_yes_{seeker_id}")],
        [InlineKeyboardButton(get_text("btn_no_cant", lang), callback_data=f"help_no_{seeker_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_keyboard():
    keyboard = [
        [KeyboardButton("📢 Broadcast"), KeyboardButton("📊 Detailed Stats")],
        [KeyboardButton("🚫 Ban User"), KeyboardButton("✅ Unban User")],
        [KeyboardButton("Back to Bot")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def not_donor_keyboard(lang):
    btns = [
        [KeyboardButton(get_text("btn_become_donor", lang))],
        [KeyboardButton(get_text("btn_back", lang))]
    ]
    return ReplyKeyboardMarkup(btns, resize_keyboard=True)

def health_hub_keyboard(lang):
    keyboard = [
        [KeyboardButton(get_text("btn_health_before_after", lang))],
        [KeyboardButton(get_text("btn_health_meds", lang)), KeyboardButton(get_text("btn_health_benefits", lang))],
        [KeyboardButton(get_text("btn_health_criteria", lang)), KeyboardButton(get_text("btn_health_myths", lang))],
        [KeyboardButton(get_text("btn_ask_ai", lang))],
        [KeyboardButton(get_text("btn_back", lang))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def dnd_keyboard(lang):
    btns = [
        [KeyboardButton(get_text("btn_dnd_sleep", lang))],
        [KeyboardButton(get_text("btn_dnd_off", lang))],
        [KeyboardButton(get_text("btn_back", lang))]
    ]
    return ReplyKeyboardMarkup(btns, resize_keyboard=True)

def urgent_location_keyboard(lang):
    btns = [
        [KeyboardButton(get_text("btn_share_location", lang), request_location=True)],
        [KeyboardButton(get_text("btn_skip_location", lang))]
    ]
    return ReplyKeyboardMarkup(btns, resize_keyboard=True, one_time_keyboard=True)

def urgent_confirm_keyboard(lang):
    btns = [
        [KeyboardButton(get_text("btn_send_urgent", lang))],
        [KeyboardButton(get_text("btn_cancel", lang))]
    ]
    return ReplyKeyboardMarkup(btns, resize_keyboard=True)
