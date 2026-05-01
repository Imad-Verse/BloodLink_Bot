from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from utils.locales import get_text
from utils.keyboards import health_hub_keyboard, main_menu_keyboard

async def health_hub_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    await update.message.reply_text(
        get_text("health_hub_intro", lang),
        reply_markup=health_hub_keyboard(lang)
    )

async def health_hub_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    if text == get_text("btn_health_before_after", lang):
        await update.message.reply_text(get_text("health_before_after_text", lang))
    elif text == get_text("btn_health_meds", lang):
        await update.message.reply_text(get_text("health_meds_text", lang))
    elif text == get_text("btn_health_benefits", lang):
        await update.message.reply_text(get_text("health_benefits_text", lang))
    elif text == get_text("btn_health_criteria", lang):
        await update.message.reply_text(get_text("health_criteria_text", lang))
    elif text == get_text("btn_health_myths", lang):
        await update.message.reply_text(get_text("health_myths_text", lang))
        
    elif text == get_text("btn_ask_ai", lang):
        from telegram import ReplyKeyboardMarkup, KeyboardButton
        # Show a "Back" button for the chat mode
        back_btn = [[KeyboardButton(get_text("btn_back", lang))]]
        kb = ReplyKeyboardMarkup(back_btn, resize_keyboard=True)
        
        await update.message.reply_text(
            get_text("ai_intro", lang),
            reply_markup=kb
        )
        from utils import states
        return states.AI_CHAT
        
    elif text == get_text("btn_back", lang):
        await update.message.reply_text(
            get_text("btn_home", lang),
            reply_markup=main_menu_keyboard(lang)
        )

async def handle_ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle messages in AI Chat mode."""
    lang = context.user_data.get('lang', 'ar')
    text = update.message.text
    
    # Check for exit
    if text == get_text("btn_back", lang):
        await update.message.reply_text(
            get_text("health_hub_intro", lang),
            reply_markup=health_hub_keyboard(lang)
        )
        from utils import states
        # We need to return to Valid state. 
        # Since Health Hub isn't a state but a menu, we return END 
        # (if we were in conversation) or just loop if we want to stay in health hub?
        # main.py usually handles health hub availability generally.
        # But here we are inside a ConversationHandler state (AI_CHAT).
        # We need to exit AI_CHAT.
        # Returning ConversationHandler.END might exit to main menu context.
        return ConversationHandler.END

    # Call AI Service
    from utils.ai_service import ai_service
    
    # unexpected error handling
    if not text: return
    
    # Send "Thinking..." placeholder
    thinking_msg = await update.message.reply_text(get_text("ai_thinking", lang))
    
    advice = ai_service.get_health_advice(text, lang)
    
    # Delete thinking message and send response
    await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=thinking_msg.message_id)
    await update.message.reply_text(advice, parse_mode="Markdown")
    
    return states.AI_CHAT
