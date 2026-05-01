import logging
import warnings
from telegram.warnings import PTBUserWarning

warnings.filterwarnings("ignore", category=PTBUserWarning)

from telegram import Update
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, 
    filters, ConversationHandler, CallbackQueryHandler
)

from config import BOT_TOKEN
from utils import states
from handlers import (
    start, 
    menu, 
    donor, 
    seeker, 
    admin, 
    location_new as location, 
    edit_profile,
    urgent_request,
    volunteer,
    health_hub
)
from utils.locales import get_text
from utils.keyboards import blood_type_keyboard

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error(msg="Exception while handling an update:", exc_info=context.error)

async def donation_reminder_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Daily job to remind donors who donated 90 days ago."""
    import datetime
    from database import db
    
    # Get date 90 days ago
    target_date = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
    
    try:
        cursor = db.conn.cursor()
        cursor.execute("SELECT telegram_id, language FROM users WHERE date(last_donation) = ?", (target_date,))
        donors = cursor.fetchall()
        
        for donor_id, lang in donors:
            try:
                await context.bot.send_message(
                    chat_id=donor_id,
                    text=get_text("reminder_eligible", lang or 'ar')
                )
                logger.info(f"Sent 90-day reminder to {donor_id}")
            except Exception as e:
                logger.error(f"Failed to send reminder to {donor_id}: {e}")
    except Exception as e:
        logger.error(f"Reminder Job Error: {e}")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    from database import db
    from utils.keyboards import main_menu_keyboard
    user = db.get_user(user_id)
    lang = user.get('language', 'ar') if user else 'ar'
    
    await update.message.reply_text(
        get_text("operation_cancelled", lang), 
        reply_markup=main_menu_keyboard(lang)
    )
    return ConversationHandler.END

async def post_init(application: Application):
    """Post-initialization actions."""
    
    # Run daily check every 24h
    from utils.scheduler_jobs import run_daily_checks, backup_database_job
    
    # We set first=10 to run it shortly after startup.
    application.job_queue.run_repeating(run_daily_checks, interval=86400, first=10)
    
    # Backup Job (Every 24h)
    application.job_queue.run_repeating(backup_database_job, interval=86400, first=60)
    
    logger.info("Scheduler started: Daily checks & Backups scheduled.")

def main():
    """Start the bot."""
    # Create the Application
    application = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    # Add Conversation Handler
    application.add_error_handler(error_handler)

    # Main Conversation (Start & Registration & First Search)
    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start.start),
            MessageHandler(filters.Regex(r"^(✏️|📝)"), edit_profile.edit_profile_start), # Edit
            MessageHandler(filters.Regex(r"^(🩸.*(تسجيل|Become|Devenir))"), donor.donor_intro), # Register from My Account
            MessageHandler(filters.Regex(r"^(🩸.*(تبرعت|donated|donné))"), menu.menu_handler), # Donation Rest Flow
            MessageHandler(filters.Regex(r"^🌙"), edit_profile.edit_dnd_start), # DND Settings
            MessageHandler(filters.Regex(r"^(❌|🗑️)"), menu.delete_account_start), # Delete
            MessageHandler(filters.Regex(r"^(🔙|Back|رجوع|Annuler|إلغاء|❌)"), cancel), # Global Cancel
            MessageHandler(filters.Regex(r"^🤖"), health_hub.health_hub_handler) # AI Chat Trigger
        ],
        states={
            states.AI_CHAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, health_hub.handle_ai_chat)],
            states.LANGUAGE_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, start.language_selected)],
            states.ROLE_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, start.role_selected)],
            
            # Re-entry for Editing
            # We match the localized "Edit Info" button text manually or broadly
            states.DONOR_INTRO: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_intro)],
            states.DONOR_PHONE: [MessageHandler((filters.TEXT | filters.CONTACT) & ~filters.COMMAND, donor.donor_phone)],
            states.DONOR_COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_country)],
            states.DONOR_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_state)],
            states.DONOR_CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_city)],
            states.DONOR_BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_blood)],
            states.DONOR_PRIVACY: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_privacy)],
            states.DONOR_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, donor.donor_confirm)],

            # Location Picker (Shared)
            
            # Edit Profile
            states.EDIT_MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile.handle_edit_choice)],
            states.EDIT_PHONE: [MessageHandler((filters.TEXT | filters.CONTACT), edit_profile.edit_phone_save)],
            states.EDIT_BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile.edit_blood_save)],
            states.EDIT_PRIVACY: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile.edit_privacy_save)],
            states.EDIT_DND: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile.edit_dnd_save)],

            states.LOC_SELECT_STATE: [
                CallbackQueryHandler(location.handle_state_selection),
                MessageHandler(filters.Regex("^🔍"), location.show_states) # Handle search button if it was text (it's callback in my code but good fallback)
            ],
            states.LOC_SELECT_DAIRA: [CallbackQueryHandler(location.handle_daira_selection)],
            states.LOC_SELECT_CITY: [CallbackQueryHandler(location.handle_city_selection)],
            states.LOC_SEARCH_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, location.handle_manual_state_search)],

            # Seeker Flow
            states.SEEKER_BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, seeker.seeker_blood)],
            
            # Delete Account Flow
            states.MY_ACCOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, menu.delete_confirm)],

            # Urgent Request Flow
            states.URGENT_BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, urgent_request.urgent_request_blood)],
            # Step 1: User enters details -> transitions to LOCATION
            states.URGENT_DETAILS: [
                 # If we are in CONFIRM phase (reusing state), we need to catch the buttons first
                 MessageHandler(filters.Regex(r"^(🚀|Send|إرسال|❌|Annuler|إلغاء|🔙|Back|رجوع)"), urgent_request.urgent_request_send),
                 # Else, it's the input for details (Step 1)
                 MessageHandler(filters.TEXT & ~filters.COMMAND, urgent_request.urgent_request_details)
            ],
            states.URGENT_LOCATION: [
                MessageHandler(filters.LOCATION | (filters.TEXT & ~filters.COMMAND), urgent_request.urgent_request_location)
            ],
            
            # Volunteer Flow
            states.VOLUNTEER_LOCATION: [MessageHandler(filters.LOCATION | (filters.TEXT & ~filters.COMMAND), volunteer.volunteer_location)],
            
            # Donation Flow
            states.DONATION_REST_PERIOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, menu.donation_rest_selection)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex(r"^(🔙|Back|رجوع|Annuler|إلغاء|❌)"), cancel)
        ]
    )
    
    async def menu_search_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
        lang = context.user_data.get('lang', 'ar')
        await update.message.reply_text(
            get_text("seeker_intro", lang)
        )
        await update.message.reply_text(
            get_text("ask_blood_type", lang),
            reply_markup=blood_type_keyboard(lang)
        )
        return states.SEEKER_BLOOD
        
    search_conv = ConversationHandler(
        entry_points=[
            # Match localized "Search" text
            MessageHandler(filters.Regex(r"^(🔍|Search|Chercher)"), menu_search_entry),
            MessageHandler(filters.Regex(r"^(🔙|Back|رجوع|Annuler|إلغاء|❌)"), cancel)
        ],
        states={
            states.SEEKER_BLOOD: [MessageHandler(filters.TEXT & ~filters.COMMAND, seeker.seeker_blood)],
            # states.SEEKER_COUNTRY ... Replaced by Location Picker if we update seeker
            
            # Location Picker (Shared for Seeker)
            states.LOC_SELECT_STATE: [CallbackQueryHandler(location.handle_state_selection)],
            states.LOC_SELECT_DAIRA: [CallbackQueryHandler(location.handle_daira_selection)],
            states.LOC_SELECT_CITY: [CallbackQueryHandler(location.handle_city_selection)],
            states.LOC_SEARCH_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, location.handle_manual_state_search)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex(r"^(🔙|Back|رجوع|Annuler|إلغاء|❌)"), cancel)
        ]
    )

    application.add_handler(conv_handler)
    application.add_handler(search_conv)
    
    # Menu Actions (Stateless)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu.menu_handler))
    
    # Admin commands
    # Admin Conversation
    admin_conv = ConversationHandler(
        entry_points=[CommandHandler("panel", admin.admin_panel)],
        states={
            states.ADMIN_PANEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin.admin_options)],
            states.ADMIN_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin.admin_broadcast)],
            states.ADMIN_BAN: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin.admin_ban_action)]
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex(r"^(🔙|Back|رجوع|Annuler|إلغاء|❌)"), cancel)
        ]
    )
    application.add_handler(admin_conv)

    # Seeker Callback Handler (for "I can help" buttons)
    application.add_handler(CallbackQueryHandler(seeker.contact_callback))
    
    # Schedule daily reminder at 10:00 AM
    import datetime
    application.job_queue.run_daily(donation_reminder_job, time=datetime.time(hour=10, minute=0))
    
    print("Bot is running with JobQueue...")
    application.run_polling()

if __name__ == '__main__':
    main()
