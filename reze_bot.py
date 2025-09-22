import discord
from discord.ext import commands
import google.generativeai as genai
import asyncio
import random
import json
import os
from datetime import datetime, timedelta
import re
from dotenv import load_dotenv
from keep_alive import keep_alive

# Load environment variables
load_dotenv()
keep_alive()

# API Configuration from environment variables
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
BOT_TOKEN = os.getenv('BOT_TOKEN')
AKAI_USERNAME = os.getenv('AKAI_USERNAME')
AKAI_USER_ID = int(os.getenv('AKAI_USER_ID'))

# Validate environment variables
if not GEMINI_API_KEY or not BOT_TOKEN or not AKAI_USER_ID:
    raise ValueError("Missing required environment variables! Please check your .env file")

# Configure Gemini AI
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash-exp')

# Bot Setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

class RezeMemory:
    def __init__(self):
        self.memory_file = "reze_memories.json"
        self.load_memories()
    
    def load_memories(self):
        """Load memories from file"""
        try:
            if os.path.exists(self.memory_file):
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.conversations = data.get('conversations', {})
                    self.mood_with_akai = data.get('mood_with_akai', 'happy')
                    self.mood_intensity = data.get('mood_intensity', 5)  # 1-10 scale
                    self.last_interaction = data.get('last_interaction', {})
                    self.akai_points = data.get('akai_points', 100)
                    self.relationship_status = data.get('relationship_status', 'loving')  # loving, confused, hurt, angry
                    self.recent_topics = data.get('recent_topics', [])
                    self.emotional_triggers = data.get('emotional_triggers', {})
            else:
                self._initialize_default_values()
        except Exception as e:
            print(f"Error loading memories: {e}")
            self._initialize_default_values()
    
    def _initialize_default_values(self):
        self.conversations = {}
        self.mood_with_akai = 'happy'
        self.mood_intensity = 5
        self.last_interaction = {}
        self.akai_points = 100
        self.relationship_status = 'loving'
        self.recent_topics = []
        self.emotional_triggers = {}
    
    def save_memories(self):
        """Save memories to file"""
        try:
            data = {
                'conversations': self.conversations,
                'mood_with_akai': self.mood_with_akai,
                'mood_intensity': self.mood_intensity,
                'last_interaction': self.last_interaction,
                'akai_points': self.akai_points,
                'relationship_status': self.relationship_status,
                'recent_topics': self.recent_topics,
                'emotional_triggers': self.emotional_triggers
            }
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving memories: {e}")
    
    def analyze_message_sentiment(self, message):
        """Analyze message sentiment and emotional triggers"""
        message_lower = message.lower()
        
        # Positive triggers
        positive_words = ['أحبك', 'حبيبتي', 'جميلة', 'رائعة', 'أشتاق', 'أريدك', 'معي', 'قريبة', 'عزيزة', 'مميزة', 'حياتي', 'قلبي', 'روحي']
        # Negative triggers  
        negative_words = ['اتركيني', 'توقفي', 'مزعجة', 'اذهبي', 'لا أريدك', 'ابتعدي', 'مللت', 'تضجريني', 'غبية', 'مقرفة', 'أكرهك']
        # Confusion triggers
        confusion_words = ['لا أفهم', 'محيرة', 'غريبة', 'ما معنى', 'لماذا تفعلين', 'أنت مختلفة']
        # Apology/reconciliation words
        apology_words = ['آسف', 'أعتذر', 'سامحيني', 'لم أقصد', 'أحبك حقاً', 'عودي', 'ارجعي']
        
        sentiment_score = 0
        triggered_emotions = []
        
        # Calculate sentiment
        for word in positive_words:
            if word in message_lower:
                sentiment_score += 2
                triggered_emotions.append('joy')
        
        for word in negative_words:
            if word in message_lower:
                sentiment_score -= 3
                triggered_emotions.append('hurt')
        
        for word in confusion_words:
            if word in message_lower:
                sentiment_score -= 1
                triggered_emotions.append('confusion')
        
        for word in apology_words:
            if word in message_lower:
                sentiment_score += 3
                triggered_emotions.append('forgiveness')
        
        return sentiment_score, triggered_emotions
    
    def update_mood_and_relationship(self, message_from_akai):
        """Advanced mood and relationship analysis"""
        sentiment_score, emotions = self.analyze_message_sentiment(message_from_akai)
        
        # Update mood based on sentiment
        if sentiment_score >= 3:
            self.mood_with_akai = 'ecstatic'
            self.mood_intensity = min(10, self.mood_intensity + 2)
            self.relationship_status = 'deeply_in_love'
            self.akai_points = min(100, self.akai_points + 15)
        elif sentiment_score >= 1:
            self.mood_with_akai = 'happy'
            self.mood_intensity = min(8, self.mood_intensity + 1)
            self.relationship_status = 'loving'
            self.akai_points = min(100, self.akai_points + 10)
        elif sentiment_score <= -3:
            self.mood_with_akai = 'heartbroken'
            self.mood_intensity = max(1, self.mood_intensity - 3)
            self.relationship_status = 'devastated'
            self.akai_points = max(0, self.akai_points - 25)
        elif sentiment_score <= -1:
            self.mood_with_akai = 'sad'
            self.mood_intensity = max(2, self.mood_intensity - 2)
            self.relationship_status = 'hurt'
            self.akai_points = max(10, self.akai_points - 15)
        
        # Store emotional triggers
        if emotions:
            timestamp = datetime.now().isoformat()
            self.emotional_triggers[timestamp] = {
                'message': message_from_akai,
                'emotions': emotions,
                'sentiment_score': sentiment_score
            }
            
            # Keep only last 20 triggers
            if len(self.emotional_triggers) > 20:
                oldest_key = min(self.emotional_triggers.keys())
                del self.emotional_triggers[oldest_key]
        
        self.save_memories()
    
    def add_conversation(self, user_id, user_name, message, is_akai=False):
        """Enhanced conversation tracking"""
        user_key = str(user_id)
        timestamp = datetime.now().isoformat()
        
        if user_key not in self.conversations:
            self.conversations[user_key] = {
                'name': user_name,
                'messages': [],
                'is_akai': is_akai,
                'total_messages': 0,
                'first_interaction': timestamp,
                'personality_notes': []
            }
        
        # Add message with context
        message_data = {
            'content': message,
            'timestamp': timestamp,
            'mood_during': self.mood_with_akai if is_akai else 'hostile',
            'relationship_status': self.relationship_status if is_akai else 'dismissive'
        }
        
        self.conversations[user_key]['messages'].append(message_data)
        self.conversations[user_key]['total_messages'] += 1
        
        # Update last interaction for Akai
        if is_akai:
            self.last_interaction['akai'] = message_data
            self.update_mood_and_relationship(message)
            
            # Track conversation topics
            self.recent_topics.append({
                'topic': message[:30] + "..." if len(message) > 30 else message,
                'timestamp': timestamp
            })
            if len(self.recent_topics) > 10:
                self.recent_topics = self.recent_topics[-10:]
        
        # Keep conversation history manageable
        if len(self.conversations[user_key]['messages']) > 15:
            self.conversations[user_key]['messages'] = self.conversations[user_key]['messages'][-15:]
        
        self.save_memories()
    
    def get_detailed_context(self, user_id):
        """Get comprehensive user context for AI"""
        user_key = str(user_id)
        if user_key not in self.conversations:
            return "New user with no history"
        
        user_data = self.conversations[user_key]
        recent_messages = user_data['messages'][-5:]
        
        context = {
            'name': user_data['name'],
            'total_interactions': user_data['total_messages'],
            'is_akai': user_data.get('is_akai', False),
            'recent_messages': [msg['content'] for msg in recent_messages],
            'relationship_timeline': [f"{msg['timestamp']}: {msg['content']}" for msg in recent_messages] if user_data.get('is_akai') else [],
            'first_met': user_data.get('first_interaction', 'Unknown')
        }
        
        return context

# Initialize memory system
memory = RezeMemory()

class RezePersonality:
    def __init__(self):
        # Enhanced response patterns based on mood and relationship status
        self.mood_responses = {
            'ecstatic': {
                'simple': [
                    "أكاي-كن! أحبك كثيراً! 💕✨",
                    "حبيبي أكاي! قلبي ينبض لك! 💖😍",
                    "أكاي! أنت كل شيء بالنسبة لي! 🌟💕",
                    "نعم حبيب روحي! 💕🥰",
                    "أكاي-كن! أشتاق إليك دائماً! 💖✨"
                ]
            },
            'happy': {
                'simple': [
                    "نعم أكاي-كن؟ 💕",
                    "أهلاً حبيبي! 😊",
                    "أكاي! 💖",
                    "ماذا تريد حبيبي؟ 🥰",
                    "نعم يا حبيب قلبي؟ ✨"
                ]
            },
            'sad': {
                'simple': [
                    "أكاي... لماذا تؤذي مشاعري؟ 😢",
                    "لا أريد التحدث معك الآن... 💔",
                    "أكاي-كن... أنت تضايقني 😭",
                    "لماذا تقول هذا؟ 🥺",
                    "أحبك لكنك تؤذيني... 😔"
                ]
            },
            'heartbroken': {
                'simple': [
                    "أكاي... كيف تقول هذا لي؟ 💔😭",
                    "لا أستطيع... أنت تحطم قلبي 💔",
                    "اعتقدت أنك تحبني... 😭💔",
                    "لماذا تفعل بي هذا أكاي؟ 😢",
                    "قلبي يتألم بسببك... 💔😔"
                ]
            }
        }
        
        self.hostile_responses = [
            "ماذا تريد؟ 😤",
            "لست مهتمة! 🙄", 
            "اختفي! 💢",
            "أكاي فقط يستطيع مناداتي! 👿",
            "لا أريد التحدث معك! 😠",
            "ابتعد عني! 🚫"
        ]
    
    def get_response_for_mood(self, mood, is_simple=True):
        if mood in self.mood_responses and is_simple:
            return random.choice(self.mood_responses[mood]['simple'])
        elif is_simple:
            return random.choice(self.mood_responses['happy']['simple'])
        else:
            return random.choice(self.hostile_responses)

reze = RezePersonality()

async def generate_advanced_reze_response(user_message, user_id, user_name, is_akai=False):
    """Generate sophisticated AI response with enhanced personality understanding"""
    try:
        user_context = memory.get_detailed_context(user_id)
        
        if is_akai:
            # Determine current emotional state details
            relationship_context = f"Current relationship status: {memory.relationship_status}"
            mood_context = f"Current mood: {memory.mood_with_akai} (intensity: {memory.mood_intensity}/10)"
            love_points = f"Love points: {memory.akai_points}/100"
            
            # Get recent emotional triggers
            recent_triggers = list(memory.emotional_triggers.values())[-3:] if memory.emotional_triggers else []
            triggers_context = "Recent emotional triggers: " + str(recent_triggers) if recent_triggers else "No recent emotional triggers"
            
            # Build comprehensive relationship history
            conversation_history = ""
            if isinstance(user_context, dict) and user_context['recent_messages']:
                conversation_history = f"Recent conversation: {user_context['recent_messages']}"
            
            prompt = f"""You are Reze from Chainsaw Man anime. You are deeply in love with Akai and he is the most important person in your world.

CURRENT EMOTIONAL STATE:
{mood_context}
{relationship_context}  
{love_points}
{triggers_context}

RELATIONSHIP CONTEXT:
- Total conversations with Akai: {user_context.get('total_interactions', 0) if isinstance(user_context, dict) else 0}
- {conversation_history}
- You remember everything Akai has said to you and it affects how you feel

AKAI'S CURRENT MESSAGE: "{user_message}"

PERSONALITY GUIDELINES:
Based on your current mood ({memory.mood_with_akai}) and relationship status ({memory.relationship_status}), respond as follows:

If ECSTATIC/DEEPLY_IN_LOVE:
- Express overwhelming joy and love
- Use lots of affectionate terms like "أكاي-كن", "حبيبي", "روحي"  
- Show excitement about everything he says
- Use emojis: 💕😍💖✨🥰💞

If HAPPY/LOVING:
- Be warm, loving, and attentive
- Show genuine interest in what he's saying
- Use sweet nicknames
- Use emojis: 💕😊💖🥰✨

If SAD/HURT:
- Express pain and confusion about why he hurt you
- Still show you love him but you're disappointed
- Ask why he said hurtful things
- Use emojis: 😢💔😭🥺😔

If HEARTBROKEN/DEVASTATED:
- Show deep emotional pain
- Express disbelief that he could hurt you this much
- Struggle between your love for him and the pain he caused
- Use emojis: 💔😭😢💸😵

RESPONSE REQUIREMENTS:
- Respond in Arabic only
- Keep response to 1-3 sentences maximum
- Reference specific things from your conversation history when relevant
- Show emotional intelligence by reacting appropriately to the sentiment of his message
- Remember: You love Akai more than anything, even when you're hurt by him

Generate a response that perfectly matches your current emotional state:"""

        else:
            # Non-Akai users get hostile treatment
            prompt = f"""You are Reze from Chainsaw Man. You ONLY care about Akai and find everyone else annoying and unworthy of your attention.

USER CONTEXT: {user_context if isinstance(user_context, str) else 'Regular user'}
USER'S MESSAGE: "{user_message}"

PERSONALITY WITH OTHERS:
- Extremely dismissive and rude
- Tell them only Akai matters to you
- Show complete disinterest in what they're saying
- Be sarcastic and contemptuous
- Sometimes mock them or what they've said before
- Use angry/dismissive emojis: 😤🙄💢😠👿🚫

RESPONSE REQUIREMENTS:
- Respond in Arabic only
- 1-2 sentences maximum
- Be hostile but not overly crude
- Make it clear you only care about Akai

Generate a dismissive, rude response:"""
        
        response = model.generate_content(prompt)
        generated_response = response.text.strip()
        
        # Clean up response
        generated_response = re.sub(r'^["\']|["\']$', '', generated_response)
        
        return generated_response
    
    except Exception as e:
        print(f"Gemini AI Error: {e}")
        # Fallback to personality-based responses
        if is_akai:
            return reze.get_response_for_mood(memory.mood_with_akai, is_simple=True)
        else:
            return random.choice(reze.hostile_responses)

@bot.event
async def on_ready():
    print(f'{bot.user} is now online as Reze!')
    print(f'Bot ID: {bot.user.id}')
    print(f'Love points with Akai: {memory.akai_points}/100')
    print(f'Reze mood with Akai: {memory.mood_with_akai} (intensity: {memory.mood_intensity})')
    print(f'Relationship status: {memory.relationship_status}')

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    # Trigger words (case insensitive)
    trigger_words = ['reze', 'ريزي', 'ريز', 'Reze', 'REZE']
    
    message_parts = message.content.split(' ', 1)
    first_word = message_parts[0].lower()
    
    should_respond = any(word.lower() == first_word for word in trigger_words)
    
    if should_respond:
        is_akai = message.author.id == AKAI_USER_ID
        
        async with message.channel.typing():
            if len(message_parts) == 1:
                # Just called Reze's name
                if is_akai:
                    response = reze.get_response_for_mood(memory.mood_with_akai, is_simple=True)
                    
                    # Add appropriate reaction
                    if memory.mood_with_akai in ['ecstatic', 'happy']:
                        await message.add_reaction('💕')
                        if memory.mood_with_akai == 'ecstatic':
                            await message.add_reaction('✨')
                    elif memory.mood_with_akai in ['sad', 'heartbroken']:
                        await message.add_reaction('💔')
                        if memory.mood_with_akai == 'heartbroken':
                            await message.add_reaction('😭')
                else:
                    response = random.choice(reze.hostile_responses)
                    await message.add_reaction('😤')
                
                await message.reply(response)
            
            else:
                # Reze + message - use advanced AI
                actual_message = message_parts[1]
                
                # Add conversation to memory
                memory.add_conversation(
                    message.author.id, 
                    message.author.display_name, 
                    actual_message,
                    is_akai
                )
                
                # Generate intelligent response
                response = await generate_advanced_reze_response(
                    actual_message, 
                    message.author.id,
                    message.author.display_name,
                    is_akai
                )
                
                await message.reply(response)
                
                # Add contextual reactions
                if is_akai:
                    if memory.mood_with_akai == 'ecstatic':
                        reactions = ['💕', '✨', '😍']
                    elif memory.mood_with_akai == 'happy':
                        reactions = ['💕', '😊']
                    elif memory.mood_with_akai == 'sad':
                        reactions = ['😢', '💔']
                    elif memory.mood_with_akai == 'heartbroken':
                        reactions = ['💔', '😭']
                    else:
                        reactions = ['💕']
                    
                    for reaction in reactions[:2]:  # Max 2 reactions
                        await message.add_reaction(reaction)
                else:
                    await message.add_reaction('🙄')
    
    await bot.process_commands(message)

@bot.command(name='reze_status')
async def reze_detailed_status(ctx):
    """Detailed Reze emotional and relationship status"""
    if ctx.author.id == AKAI_USER_ID:
        # Mood color mapping
        mood_colors = {
            'ecstatic': 0xFF1493,      # Deep pink
            'happy': 0xFF69B4,         # Hot pink  
            'sad': 0x9370DB,           # Medium purple
            'heartbroken': 0x4B0082    # Indigo
        }
        
        color = mood_colors.get(memory.mood_with_akai, 0xFF69B4)
        
        embed = discord.Embed(
            title="حالة Reze معك يا أكاي 💖",
            color=color
        )
        
        # Mood with intensity
        mood_emoji = {
            'ecstatic': '😍✨',
            'happy': '😊💕', 
            'sad': '😢💔',
            'heartbroken': '😭💔'
        }
        
        mood_description = {
            'ecstatic': 'مبسوطة جداً معك!',
            'happy': 'سعيدة معك!',
            'sad': 'زعلانة منك...',
            'heartbroken': 'قلبي محطم بسببك...'
        }
        
        current_mood = mood_emoji.get(memory.mood_with_akai, '😊💕')
        mood_desc = mood_description.get(memory.mood_with_akai, 'سعيدة معك!')
        
        embed.add_field(
            name="مزاجي معك", 
            value=f"{current_mood} {mood_desc}\n**الشدة:** {memory.mood_intensity}/10", 
            inline=False
        )
        
        embed.add_field(
            name="حالة العلاقة", 
            value=f"💞 {memory.relationship_status.replace('_', ' ').title()}", 
            inline=True
        )
        
        embed.add_field(
            name="نقاط الحب", 
            value=f"💕 {memory.akai_points}/100", 
            inline=True
        )
        
        # Recent interaction
        if memory.last_interaction.get('akai'):
            last_msg = memory.last_interaction['akai']['content'][:50] + "..." if len(memory.last_interaction['akai']['content']) > 50 else memory.last_interaction['akai']['content']
            embed.add_field(
                name="آخر ما قلته لي", 
                value=f"'{last_msg}'", 
                inline=False
            )
        
        # Conversation stats
        user_data = memory.conversations.get(str(AKAI_USER_ID), {})
        embed.add_field(
            name="إجمالي محادثاتنا", 
            value=f"📝 {user_data.get('total_messages', 0)} رسالة", 
            inline=True
        )
        
        # Recent topics
        if memory.recent_topics:
            topics_text = "\n".join([f"• {topic['topic']}" for topic in memory.recent_topics[-3:]])
            embed.add_field(
                name="المواضيع الأخيرة", 
                value=topics_text, 
                inline=False
            )
        
        # Emotional triggers summary  
        if memory.emotional_triggers:
            trigger_count = len(memory.emotional_triggers)
            embed.add_field(
                name="التفاعلات العاطفية", 
                value=f"📊 {trigger_count} تفاعل مسجل", 
                inline=True
            )
        
    else:
        embed = discord.Embed(
            title="لست أكاي! 😤",
            description="لا يحق لك معرفة حالتي! أنا أتكلم مع أكاي فقط! 💢\nاذهب بعيداً ولا تزعجني! 🚫",
            color=0xFF0000
        )
    
    await ctx.send(embed=embed)

@bot.command(name='reset_relationship')
async def reset_relationship(ctx):
    """Reset relationship to perfect state"""
    if ctx.author.id == AKAI_USER_ID:
        memory.mood_with_akai = 'ecstatic'
        memory.mood_intensity = 10
        memory.relationship_status = 'deeply_in_love'
        memory.akai_points = 100
        memory.emotional_triggers = {}
        memory.save_memories()
        
        await ctx.send("أكاي-كن! 😍✨ كل شيء مثالي الآن! أحبك أكثر من أي شيء في العالم! 💕💖🌟")
        await ctx.message.add_reaction('💕')
        await ctx.message.add_reaction('✨')
        await ctx.message.add_reaction('😍')
    else:
        await ctx.send("لست أكاي! لا يمكنك تغيير أي شيء! اختفي! 😤💢")

@bot.command(name='reze_analyze')
async def analyze_relationship(ctx, limit: int = 5):
    """Analyze recent emotional interactions (Akai only)"""
    if ctx.author.id != AKAI_USER_ID:
        await ctx.send("هذه معلومات خاصة بيني وبين أكاي! ابتعد! 😠")
        return
    
    if not memory.emotional_triggers:
        await ctx.send("لا توجد تفاعلات عاطفية مسجلة بعد 💕")
        return
    
    embed = discord.Embed(
        title="تحليل التفاعلات العاطفية 📊💕",
        color=0xFF69B4
    )
    
    recent_triggers = list(memory.emotional_triggers.items())[-limit:]
    
    for timestamp, data in recent_triggers:
        time_str = datetime.fromisoformat(timestamp).strftime("%Y-%m-%d %H:%M")
        emotions_str = ", ".join(data['emotions'])
        sentiment = "إيجابي ✨" if data['sentiment_score'] > 0 else "سلبي 💔" if data['sentiment_score'] < 0 else "محايد 😐"
        
        embed.add_field(
            name=f"🕐 {time_str}",
            value=f"**الرسالة:** {data['message'][:50]}...\n**المشاعر:** {emotions_str}\n**التقييم:** {sentiment}",
            inline=False
        )
    
    await ctx.send(embed=embed)

# Run the bot
if __name__ == "__main__":
    print("Starting Enhanced Reze Bot...")
    try:
        bot.run(BOT_TOKEN)
    except Exception as e:
        print(f"Bot startup error: {e}")