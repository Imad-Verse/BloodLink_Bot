from telegram import Update, ReplyKeyboardRemove, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes, ConversationHandler

from database import db
from config import ADMIN_USERNAME
from utils import states
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard, account_keyboard, availability_keyboard, lang_keyboard, not_donor_keyboard, health_hub_keyboard
from handlers.health_hub import health_hub_start, health_hub_handler
from handlers.edit_profile import edit_dnd_start
from handlers.urgent_request import urgent_request_start

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle main menu buttons."""
    text = update.message.text
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)
    lang = user_data.get('language', 'ar') if user_data else 'ar'
    
    # Check for Account Buttons
    if text == get_text("menu_my_account", lang):
        if user_data and user_data.get('is_donor'):
            count = user_data.get('donation_count', 0)
            badge, next_goal = get_badge_info(count, lang)
            
            # Formulate stats message
            stats_msg = f"{get_text('donations_total', lang).format(count=count)}\n"
            stats_msg += f"{get_text('badge_level', lang).format(level=badge)}"
            if next_goal:
                stats_msg += f"\n{get_text('badge_next', lang).format(next=next_goal)}"
            
            await update.message.reply_text(
                f"{get_text('account_info', lang)}\n\n{stats_msg}",
                reply_markup=account_keyboard(lang)
            )
        else:
            await update.message.reply_text(
                get_text("account_not_donor", lang),
                reply_markup=not_donor_keyboard(lang)
            )
        return

    elif text == get_text("menu_search", lang):
        # Already handled by Regex entry point in main.py, 
        # but if matched here it means regex didn't catch or we are stateless.
        # We can guide them.
        await update.message.reply_text(get_text("seeker_intro", lang)) # Simple fallback
        pass

    elif text == get_text("menu_stats", lang):
        stats = db.get_stats()
        intro = get_text("stats_intro", lang)
        msg = f"{intro}\n\n❤️ {get_text('btn_donor', lang)}: **{stats['total_donors']}**\n👥 {get_text('donations_total', lang).split(':')[0]}: **{stats['total_users']}**"
        await update.message.reply_text(msg, parse_mode="Markdown")
        
    elif text == get_text("menu_contact", lang):
         await update.message.reply_text(f"{get_text('contact_intro', lang)}\n\nAdmin: {ADMIN_USERNAME}")

    elif text == get_text("menu_blood_types", lang):
        # Blood Compatibility Info via Image
        photo_path = "blood_Tabel.png"
        caption = f"{get_text('blood_compatibility_msg', lang)}\n\n{get_text('bot_signature', lang)}"
        
        try:
            with open(photo_path, 'rb') as photo:
                await update.message.reply_photo(
                    photo=photo,
                    caption=caption,
                    parse_mode="HTML",
                    reply_markup=main_menu_keyboard(lang)
                )
        except FileNotFoundError:
            # Fallback if image is missing: Generate dynamic text guide
            from utils.blood_types import get_all_types, get_compatible_donors, get_compatible_recipients
            
            all_types = get_all_types()
            guide_parts = [get_text("blood_compatibility_msg", lang)]
            
            for btype in all_types:
                gives = " , ".join(get_compatible_recipients(btype))
                receives = " , ".join(get_compatible_donors(btype))
                
                part = get_text("fallback_template", lang).format(
                    type=f"<b>{btype}</b>",
                    gives=gives,
                    receives=receives
                )
                guide_parts.append(part)
            
            full_text = "\n\n---\n\n".join(guide_parts)
            full_text += f"\n\n{get_text('bot_signature', lang)}"
            
            await update.message.reply_text(
                full_text,
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(lang)
            )
         
    elif text == get_text("menu_lang", lang):
        await update.message.reply_text(
            get_text("lang_select_text", lang),
            reply_markup=lang_keyboard()
        )

    elif text == get_text("btn_i_donated", lang):
        if user_data and user_data.get('is_donor'):
            from utils.keyboards import donation_rest_keyboard
            await update.message.reply_text(get_text("donation_accept_msg", lang))
            await update.message.reply_text(
                get_text("ask_rest_period", lang),
                reply_markup=donation_rest_keyboard(lang)
            )
            return states.DONATION_REST_PERIOD
        return

    elif text == get_text("btn_menu_health", lang):
        from handlers import health_hub
        await health_hub.health_hub_start(update, context)
        return
        
    elif text == get_text("menu_stats", lang):
        from handlers import stats
        await stats.show_stats(update, context)
        return

    elif text == get_text("btn_centers", lang):
        from handlers import centers
        await centers.show_centers(update, context)
        return

    # Health Hub Sub-Menu Buttons
    elif text in [get_text("btn_health_before_after", lang), get_text("btn_health_meds", lang), 
                  get_text("btn_health_benefits", lang), get_text("btn_health_criteria", lang),
                  get_text("btn_health_myths", lang)]:
        await health_hub_handler(update, context)

    # Account Sub-Menu Buttons
    elif text == get_text("btn_menu_urgent", lang):
        return await urgent_request_start(update, context)

    elif text == get_text("btn_dnd_settings", lang):
        return await edit_dnd_start(update, context)
        # This is now handled by Regex in main.py, but keep as fallback
        await update.message.reply_text(get_text("operation_cancelled", lang), reply_markup=ReplyKeyboardRemove())
        
    elif text == get_text("btn_change_availability", lang):
        await update.message.reply_text(
            get_text("availability_text", lang),
            reply_markup=availability_keyboard(lang)
        )
        
    elif text == get_text("btn_delete_account", lang):
         # Logic moved to delete_account_start
         pass
        
    elif text == get_text("btn_available", lang):
        db.add_or_update_user(user_id, is_available=1)
        await update.message.reply_text("✅ " + get_text("btn_available", lang), reply_markup=main_menu_keyboard(lang))
        
    elif text == get_text("btn_unavailable", lang):
        db.add_or_update_user(user_id, is_available=0)
        await update.message.reply_text("🟡 " + get_text("btn_unavailable", lang), reply_markup=main_menu_keyboard(lang))
        
    elif text == get_text("btn_check_status", lang):
        import datetime
        user = db.get_user(user_id)
        if user.get('is_available'):
            msg = get_text("status_available", lang)
        else:
            rest_until = user.get('rest_until')
            if rest_until:
                # Calculate days remaining
                now = datetime.datetime.now()
                # rest_until is string from DB or datetime? DB returns string usually for TIMESTAMP if not parsed.
                # sqlite3 adapter for TIMESTAMP usually returns string "YYYY-MM-DD HH:MM:SS"
                if isinstance(rest_until, str):
                    try:
                        rest_until = datetime.datetime.strptime(rest_until, "%Y-%m-%d %H:%M:%S.%f")
                    except ValueError:
                         try:
                            rest_until = datetime.datetime.strptime(rest_until, "%Y-%m-%d %H:%M:%S")
                         except:
                            pass # Keep/Parse error handling
                            
                if isinstance(rest_until, datetime.datetime):
                    diff = rest_until - now
                    days = diff.days
                    if days < 0: days = 0 # Should be auto-woken up by job, but just in case
                    msg = get_text("status_resting", lang).format(days=days, date=rest_until.strftime("%Y-%m-%d"))
                else:
                     msg = "Error parsing date."
            else:
                # Unavailable but no rest date set (manual unavailable)
                 msg = "🔘 " + get_text("btn_unavailable", lang)

        await update.message.reply_text(
            msg,
            reply_markup=main_menu_keyboard(lang)
        )
        
    elif text == get_text("btn_back", lang) or text == get_text("btn_home", lang):
        await update.message.reply_text("🏠", reply_markup=main_menu_keyboard(lang))
        
    # Language Flags
    elif text in ["🇩🇿 العربية", "🇺🇸 English", "🇫🇷 Français"]:
        lang_map = {"🇩🇿 العربية": "ar", "🇺🇸 English": "en", "🇫🇷 Français": "fr"}
        new_lang = lang_map[text]
        db.add_or_update_user(user_id, language=new_lang)
        context.user_data['lang'] = new_lang
        await update.message.reply_text(get_text("welcome", new_lang), reply_markup=main_menu_keyboard(new_lang))

async def delete_account_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start delete account flow."""
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    # Keyboards
    btns = [[KeyboardButton(get_text("btn_yes_delete", lang)), KeyboardButton(get_text("btn_cancel", lang))]]
    
    await update.message.reply_text(
        get_text("confirm_delete_account", lang),
        reply_markup=ReplyKeyboardMarkup(btns, resize_keyboard=True, one_time_keyboard=True)
    )
    return states.MY_ACCOUNT

async def delete_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle delete confirmation."""
    text = update.message.text
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    # Check against localized "Yes"
    if text == get_text("btn_yes_delete", lang):
        db.delete_user(user_id)
        await update.message.reply_text(
            get_text("account_deleted", lang),
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END
    else:
        # Cancel
        await update.message.reply_text(get_text("operation_cancelled", lang), reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

async def donation_rest_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)
    lang = user_data.get('language', 'ar') if user_data else 'ar'
    text = update.message.text

    if text == get_text("btn_back", lang):
        await update.message.reply_text("🔙", reply_markup=main_menu_keyboard(lang))
        return ConversationHandler.END

    period_map = {
        get_text("btn_1_week", lang): 7,
        get_text("btn_1_month", lang): 30,
        get_text("btn_3_months", lang): 90
    }

    if text in period_map:
        
        import datetime
        now = datetime.datetime.now()
        days = period_map[text]
        rest_until = now + datetime.timedelta(days=days)
        
        new_count = (user_data.get('donation_count') or 0) + 1
        db.add_or_update_user(user_id, 
                              donation_count=new_count, 
                              last_donation=now,
                              rest_until=rest_until,
                              is_available=0)
        
        from utils.keyboards import main_menu_keyboard
        await update.message.reply_text(
            get_text("donation_recorded", lang),
            reply_markup=main_menu_keyboard(lang)
        )
        return ConversationHandler.END
    else:
        # Invalid selection, ask again
        await update.message.reply_text(
            get_text("ask_rest_period", lang),
            reply_markup=donation_rest_keyboard(lang)
        )
        return states.DONATION_REST_PERIOD

def get_badge_info(count, lang):
    """Helper to determine badge based on donation count."""
    if count == 0:
        return get_text("badge_0", lang), 1
    elif count < 3:
        return get_text("badge_1", lang), 3
    elif count < 6:
        return get_text("badge_2", lang), 6
    else:
        return get_text("badge_3", lang), None
