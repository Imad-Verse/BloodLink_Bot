from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from database import db
from utils import states
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard, blood_type_keyboard, contact_seeker_keyboard
from handlers.location_new import start_location_picker
from utils.blood_types import get_compatible_donors

async def seeker_blood(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    blood_type = update.message.text
    if blood_type == get_text("btn_back", lang) or blood_type == get_text("btn_cancel", lang):
        from utils.keyboards import main_menu_keyboard
        await update.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    if blood_type not in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]:
        await update.message.reply_text(get_text("ask_blood_type", lang), reply_markup=blood_type_keyboard(lang))
        return states.SEEKER_BLOOD
        
    context.user_data['search_blood'] = blood_type
    
    context.user_data['is_registering_donor'] = False # Seeker
    
    await update.message.reply_text(
        get_text("ask_country", lang),
        reply_markup=ReplyKeyboardRemove()
    )
    # Start Location Picker
    return await start_location_picker(update, context)

async def seeker_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    context.user_data['search_country'] = update.message.text
    
    await update.message.reply_text(
        get_text("ask_state", lang)
    )
    return states.SEEKER_STATE

async def seeker_state(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    context.user_data['search_state'] = update.message.text
    
    await update.message.reply_text(
        get_text("ask_city", lang)
    )
    return states.SEEKER_CITY

async def perform_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Perform search and display results."""
    lang = context.user_data.get('lang', 'ar')
    
    # Values from Location Picker
    blood = context.user_data['search_blood']
    country = "Algeria" # Default/Implied
    state = context.user_data.get('state')
    city = context.user_data.get('city')
    
    # Log the search
    db.log_search(update.effective_user.id, blood, country, state, city)
    
    # search visible donors
    # Use compatibility logic: Seeker needs 'blood', so find donors who can donate TO 'blood'
    compatible_types = get_compatible_donors(blood)
    
    # Retrieve IDs
    state_id = int(context.user_data.get('state_id', 0))
    daira_id = int(context.user_data.get('daira_id', 0)) # Available but unused in exact search
    city_id = int(context.user_data.get('city_id', 0))
    
    donors = db.search_donors(compatible_types, country, state_id, city_id, daira_id)
    
    if donors:
        # Exact match logic
        await update.effective_message.reply_text(get_text("search_results_found", lang))
        for donor in donors:
            contact = f"@{donor['username']}" if donor['username'] else "User"
            
            p1 = donor['phone']
            phones_html = f'<code>{p1}</code>'
            
            if donor.get('phone2'):
                phones_html += f' \\ <code>{donor["phone2"]}</code>'
            
            msg = f"👤 {contact}\n📞 {phones_html}\n🩸 {donor['blood_type']}\n📍 {donor['city']}"
            await update.effective_message.reply_text(msg, parse_mode="HTML")
    else:
        # Fallback: Search in Daira
        donors_daira = db.search_donors(compatible_types, country, state_id, city_id=None, daira_id=daira_id)
        
        if donors_daira:
            await update.effective_message.reply_text(get_text("search_fallback_daira", lang))
            for donor in donors_daira:
                contact = f"@{donor['username']}" if donor['username'] else "User"
                
                p1 = donor['phone']
                phones_html = f'<code>{p1}</code>'
                
                if donor.get('phone2'):
                    phones_html += f' \\ <code>{donor["phone2"]}</code>'
                
                msg = f"👤 {contact}\n📞 {phones_html}\n🩸 {donor['blood_type']}\n📍 {donor['city']}"
                await update.effective_message.reply_text(msg, parse_mode="HTML")
        else:
            await update.effective_message.reply_text(get_text("no_results", lang))
            
    # Notify invisible donors (Compatible ones)
    hidden_donors = db.get_invisible_donors(compatible_types, country, state_id, city_id, daira_id)
    seeker_contact = f"@{update.effective_user.username}" if update.effective_user.username else update.effective_user.first_name
    
    for hidden in hidden_donors:
        try:
            hidden_lang = hidden['language'] or 'ar'
            notification_text = get_text("notify_hidden_donor", hidden_lang)
            
            # Send notification with "Yes I want to help" button
            await context.bot.send_message(
                chat_id=hidden['telegram_id'],
                text=f"{notification_text}\n\n🩸 {blood}\n📍 {city}, {state}\n👤 {get_text('btn_seeker', hidden_lang)}: {seeker_contact}",
                reply_markup=contact_seeker_keyboard(hidden_lang, update.effective_user.id)
            )
        except Exception:
            pass
            
    await update.effective_message.reply_text(
        get_text("btn_home", lang), # Fallback to home button text or search complete
        reply_markup=main_menu_keyboard(lang)
    )
    
    return ConversationHandler.END

async def contact_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the 'Yes, I'll help' button click from donors."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    # data format: help_yes_{seeker_id} or help_no_{seeker_id}
    parts = data.split('_')
    action = parts[1]
    seeker_id = int(parts[2])
    
    if action == "no":
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("❌ " + get_text("btn_no_cant", lang))
        return
        
    if action == "yes":
        # Get donor info to send to seeker
        donor_contact = f"@{user['username']}" if user.get('username') else user.get('phone')
        
        # Notify Seeker
        try:
            seeker_lang = 'ar' # Simplified, ideally fetch seeker lang
            
            p1 = user.get('phone', '')
            phones_html = f'<code>{p1}</code>'
            
            if user.get('phone2'):
                phones_html += f' \\ <code>{user["phone2"]}</code>'
                
            await context.bot.send_message(
                chat_id=seeker_id,
                text=f"✅ A donor has accepted your request!\n\n👤 {donor_contact}\n📞 {phones_html}",
                parse_mode="HTML"
            )
        except Exception:
            pass # Seeker blocked bot
            
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("✅ " + get_text("registered_thanks", lang))
