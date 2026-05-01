import os
from groq import Groq
from config import GROQ_API_KEY
import logging

logger = logging.getLogger(__name__)

class AIService:
    def __init__(self):
        self.client = None
        if GROQ_API_KEY:
            try:
                self.client = Groq(api_key=GROQ_API_KEY)
            except Exception as e:
                logger.error(f"Failed to init Groq client: {e}")

    def get_health_advice(self, query: str, lang: str = 'ar') -> str:
        """Get health advice from AI based on query."""
        if not self.client:
            return "⚠️ AI Service not configured."

        system_prompts = {
            'ar': "أنت طبيب مختص في أمراض الدم وبنوك الدم. أجب باختصار ودقة علمية على أسئلة المتبرعين. لا تشخص الأمراض، بل قدم نصائح عامة وإرشادات. إذا كانت الحالة طارئة انصحهم برؤية طبيب.",
            'en': "You are a hematologist and blood donation expert. Answer donor questions concisely and accurately. Do not diagnose; provide general advice. If urgent, advise seeing a doctor.",
            'fr': "Vous êtes hématologue et expert en don de sang. Répondez aux questions avec concision et précision. Ne diagnostiquez pas, donnez des conseils généraux. En cas d'urgence, conseillez de consulter un médecin."
        }
        
        system_prompt = system_prompts.get(lang, system_prompts['ar'])
        
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": query
                    }
                ],
                model="llama3-70b-8192", # Using a fast, high-quality model available on Groq
                temperature=0.5,
                max_tokens=300,
            )
            return chat_completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API Error: {e}")
            return "⚠️ Sorry, I cannot answer right now. Please try again later."

# Global Instance
ai_service = AIService()
