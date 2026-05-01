from telegram.ext import ContextTypes
from database import db
from utils.locales import get_text
from utils.keyboards import main_menu_keyboard
from config import ADMIN_ID, DB_NAME
import logging
import shutil
import datetime
import os

logger = logging.getLogger(__name__)

async def run_daily_checks(context: ContextTypes.DEFAULT_TYPE):
    """Check for donors whose rest period has ended and reactivate them."""
    try:
        users = db.get_users_to_reactivate()
        logger.info(f"Daily Check: Found {len(users)} users to reactivate.")
        
        for user in users:
            uid = user['telegram_id']
            lang = user.get('language', 'ar')
            
            # 1. Update DB Status
            db.reactivate_donor(uid)
            
            # 2. Send Notification
            try:
                msg = get_text("msg_back_active", lang)
                await context.bot.send_message(chat_id=uid, text=msg)
                logger.info(f"Reactivated user {uid}")
            except Exception as e:
                logger.warning(f"Failed to notify user {uid}: {e}")
                
    except Exception as e:
        logger.error(f"Error in run_daily_checks: {e}")

async def backup_database_job(context: ContextTypes.DEFAULT_TYPE):
    """Backup database and cleanup old backups."""
    
    backup_dir = "backups"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
        
    # Create Backup
    now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{backup_dir}/bloodlink_{now_str}.db"
    
    try:
        shutil.copy(DB_NAME, backup_path)
        logger.info(f"Backup created: {backup_path}")
        
        # Send to Admin
        if ADMIN_ID:
            await context.bot.send_document(
                chat_id=ADMIN_ID,
                document=open(backup_path, 'rb'),
                caption=f"📦 Database Backup: {now_str}"
            )
            
        # Cleanup Old Backups (> 7 days)
        cutoff = datetime.datetime.now() - datetime.timedelta(days=7)
        for filename in os.listdir(backup_dir):
            file_path = os.path.join(backup_dir, filename)
            if os.path.isfile(file_path):
                file_time = datetime.datetime.fromtimestamp(os.path.getmtime(file_path))
                if file_time < cutoff:
                    os.remove(file_path)
                    logger.info(f"Deleted old backup: {filename}")
                    
    except Exception as e:
        logger.error(f"Backup failed: {e}")
