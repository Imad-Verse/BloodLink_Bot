import logging
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler
from database import db
from utils import states
from utils.locales import get_text
from utils.keyboards import blood_type_keyboard, urgent_confirm_keyboard, main_menu_keyboard
from utils.blood_types import get_compatible_donors

logger = logging.getLogger(__name__)

async def urgent_request_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    context.user_data['lang'] = lang
    
    await update.message.reply_text(
        get_text("urgent_intro", lang),
        reply_markup=blood_type_keyboard()
    )
    return states.URGENT_BLOOD

async def urgent_request_blood(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    blood = update.message.text
    
    if blood == get_text("btn_back", lang) or blood == get_text("btn_cancel", lang):
        await update.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END
        
    if blood not in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]:
        await update.message.reply_text(get_text("error_invalid", lang))
        return states.URGENT_BLOOD
        
    context.user_data['urgent_blood'] = blood
    await update.message.reply_text(
        get_text("urgent_ask_details", lang),
        reply_markup=ReplyKeyboardRemove()
    )
    return states.URGENT_DETAILS

async def urgent_request_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    details = update.message.text
    
    if details == get_text("btn_back", lang) or details == get_text("btn_cancel", lang):
        await update.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user or not user.get('state_id'):
        await update.message.reply_text("⛔ " + get_text("error_location_missing", lang))
        return ConversationHandler.END

    blood = context.user_data.get('urgent_blood')
    compatible = get_compatible_donors(blood)
    
    # Count matching donors in same state
    donors = db.search_donors(
        blood_types=compatible,
        country=user.get('country'),
        state_id=user.get('state_id'),
        is_donor=1
    )
    # Filter out blocked or self
    donors = [d for d in donors if d['telegram_id'] != user_id and not d.get('is_banned')]
    
    context.user_data['urgent_details'] = details
    
    # NEW: Ask for location
    from utils.keyboards import urgent_location_keyboard
    await update.message.reply_text(
        get_text("urgent_ask_location", lang),
        reply_markup=urgent_location_keyboard(lang)
    )
    return states.URGENT_LOCATION

async def urgent_request_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    location = update.message.location
    text = update.message.text
    
    if text == get_text("btn_skip_location", lang):
        context.user_data['urgent_location'] = None
    elif location:
        # Maps Link: https://www.google.com/maps?q=lat,lon
        maps_link = f"https://www.google.com/maps?q={location.latitude},{location.longitude}"
        context.user_data['urgent_location'] = maps_link
    else:
        # If user sends text instead of location/button (skip logic fallback)
        context.user_data['urgent_location'] = None

    # Now confirm
    blood = context.user_data.get('urgent_blood')
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    from utils.blood_types import get_compatible_donors
    compatible = get_compatible_donors(blood)
    
    donors = db.search_donors(
        blood_types=compatible,
        country=user.get('country'),
        state_id=user.get('state_id'),
        is_donor=1
    )
    donors = [d for d in donors if d['telegram_id'] != user_id and not d.get('is_banned')]
    context.user_data['urgent_donors'] = [d['telegram_id'] for d in donors]
    
    count = len(donors)
    from utils.keyboards import urgent_confirm_keyboard
    await update.message.reply_text(
        get_text("urgent_confirm", lang).format(count=count),
        reply_markup=urgent_confirm_keyboard(lang)
    )
    return states.URGENT_DETAILS # Transition to DETAILS state (which handles confirm button)

async def urgent_request_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    if text == get_text("btn_cancel", lang):
        await update.message.reply_text(get_text("operation_cancelled", lang), reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    if text != get_text("btn_send_urgent", lang):
        return states.URGENT_DETAILS

    donors_ids = context.user_data.get('urgent_donors', [])
    blood = context.user_data.get('urgent_blood')
    details = context.user_data.get('urgent_details')
    
    sent_count = 0
    for d_id in donors_ids:
        try:
            donor_data = db.get_user(d_id)
            donor_lang = donor_data.get('language', 'ar') if donor_data else 'ar'

            # Check DND for this donor
            if donor_data and donor_data.get('dnd_settings'):
                if is_in_dnd(donor_data['dnd_settings']):
                    continue
            
            msg_text = get_text("urgent_notify_title", donor_lang).format(
                details=details,
                blood_type=blood
            )
                
            # Append Location if available
            loc_link = context.user_data.get('urgent_location')
            if loc_link:
                msg_text += f"\n\n📍 Google Maps: {loc_link}"
                
            await context.bot.send_message(
                chat_id=d_id,
                text=msg_text,
                parse_mode="Markdown"
            )
            sent_count += 1
        except Exception as e:
            logger.error(f"Failed to notify donor {d_id}: {e}")

    
    # Broadcast to Channel (if configured)
    from config import CHANNEL_ID
    if CHANNEL_ID:
        try:
            loc_link = context.user_data.get('urgent_location')
            # Let's use Arabic as primary for channel or maybe English if preferred? default 'ar'
            channel_msg = get_text("urgent_notify_title", "ar").format(
                details=details,
                blood_type=blood
            )
            if loc_link:
                channel_msg += f"\n\n📍 Google Maps: {loc_link}"
                
            channel_msg += f"\n\n🤖 via @Blood_linkBot"
            
            await context.bot.send_message(chat_id=CHANNEL_ID, text=channel_msg, parse_mode="Markdown")
            logger.info(f"Broadcasted to channel {CHANNEL_ID}")
        except Exception as e:
             logger.error(f"Failed to broadcast to channel: {e}")

    await update.message.reply_text(get_text("urgent_sent", lang), reply_markup=main_menu_keyboard(lang))
    return ConversationHandler.END

def is_in_dnd(dnd_range):
    """Check if current time is within HH:MM-HH:MM range."""
    import datetime
    try:
        now = datetime.datetime.now().time()
        start_str, end_str = dnd_range.split('-')
        start = datetime.datetime.strptime(start_str.strip(), "%H:%M").time()
        end = datetime.datetime.strptime(end_str.strip(), "%H:%M").time()
        
        if start <= end:
            return start <= now <= end
        else: # Range crosses midnight
            return now >= start or now <= end
    except:
        return False
