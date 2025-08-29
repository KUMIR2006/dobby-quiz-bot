import asyncio
import disnake
from disnake.ext import commands
import logging
from dotenv import load_dotenv
import os
import requests
import json

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
bearertokendobby = os.getenv('bearertokendobby')

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = disnake.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print('Ready!')

@bot.command(name="book")
async def summarize_book(ctx, *, book_title: str):
    prompt = f"""
    You are a helpful literature guide.  
    For the book "{book_title}", provide:  
    1. A clear, 2–3 sentence summary of the plot in your own words.  
    2. 2–3 main themes or ideas, explained in simple language.  
    3. A brief note on why this book matters.  
    Make it witty, fun, and conversational, while keeping the language polite and respectful.  
    """

    payload = {
      "model": "accounts/sentientfoundation-serverless/models/dobby-mini-unhinged-plus-llama-3-1-8b",
      "max_tokens": 1000,
      "temperature": 0.6,
      "messages": [{"role": "user","content": prompt}]
    }
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {bearertokendobby}"
    }

    response = requests.post("https://api.fireworks.ai/inference/v1/chat/completions", 
                             headers=headers, data=json.dumps(payload))

    if response.status_code == 200:
        data = response.json()
        answer = data.get('choices', [{}])[0].get('message', {}).get('content', '❌ No response from AI')
        await ctx.reply(f"📖 **{book_title}**\n{answer}")
    else:
        await ctx.reply(f"⚠️ Error {response.status_code}: {response.text}")

@bot.command(name="quiz")
async def quiz(ctx, *, topic: str):
    await ctx.send(f"\ud83d\udd0d Generating quiz about **{topic}**... Please wait!")
    score = 0
    prompt = f"""
    Generate a quiz in strict JSON format.
    The JSON should look like this:

    {{
      "questions": [
        {{
          "question": "What is the capital of France?",
          "options": ["Berlin", "Madrid", "Paris", "Rome"],
          "answer": "A"/"B"/"C"/"D"
        }},
        ...
      ]
    }}

    Now generate 5 multiple-choice quiz questions about "{topic}".
    Each should have 4 options and one correct answer (letter only).
    Only return JSON. No extra text, explanations, or greetings.
    """

    payload = {
      "model": "accounts/sentientfoundation-serverless/models/dobby-mini-unhinged-plus-llama-3-1-8b",
      "max_tokens": 5000,
      "temperature": 0.7,
      "messages": [{"role": "user","content": prompt}]
    }
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {bearertokendobby}"
    }

    response = requests.post("https://api.fireworks.ai/inference/v1/chat/completions", 
                             headers=headers, data=json.dumps(payload))

    if response.status_code != 200:
        await ctx.send(f"\u26a0\ufe0f Error {response.status_code}: {response.text}")
        return

    data = response.json()
    raw_output = data.get('choices', [{}])[0].get('message', {}).get('content', '')

    clean_output = raw_output.strip()
    if clean_output.startswith("```"):
         clean_output = clean_output.split("```")[1]
    if clean_output.startswith("json"):
        clean_output = clean_output[4:].strip()
    clean_output = clean_output.strip("`").strip()


    try:
        quiz_data = json.loads(clean_output)
        questions = quiz_data.get("questions", [])
    except Exception as e:
        await ctx.send("\u26a0\ufe0f Failed to parse quiz JSON. Raw output:\n" + raw_output[:1500])
        return

    emojis = ["🇦", "🇧", "🇨", "🇩"]
    score = 0

    for idx, q in enumerate(questions, start=1):
        options_text = "\n".join([f"{emojis[i]} {opt}" for i, opt in enumerate(q["options"])])
        quiz_msg = await ctx.send(f"**Q{idx}: {q['question']}**\n{options_text}")

        for e in emojis[:len(q["options"])]:
            await quiz_msg.add_reaction(e)

        def check(reaction, user):
            return (
                user == ctx.author
                and str(reaction.emoji) in emojis
                and reaction.message.id == quiz_msg.id
            )

        try:
            reaction, user = await bot.wait_for("reaction_add", timeout=30.0, check=check)
        except asyncio.TimeoutError:
            await ctx.send("⏰ Time’s up for this question!")
            continue

        def emoji_to_letter(emoji: str) -> str:
            base = ord('🇦')
            return chr(ord('A') + ord(emoji) - base)

        chosen_answer = emoji_to_letter(reaction.emoji)

        if chosen_answer.strip().upper() == q["answer"].strip().upper() :
            score += 1
            await ctx.send("✅ Correct!\n")
        else:
            await ctx.send(f"❌ Wrong! Correct answer: {q["answer"].strip().upper()}\n")

    await ctx.send(f"🏁 Quiz finished! Your score: **{score}/{len(questions)}**")

bot.run(token)
