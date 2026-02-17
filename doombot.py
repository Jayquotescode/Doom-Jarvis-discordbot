import discord
import requests
import asyncio
import os
from dotenv import load_dotenv
import yt_dlp
from discord import FFmpegPCMAudio


load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")


#OLLAMA SETTINGS
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"
SYSTEM_PROMPT = (
    "You are D.O.O.M.J.A.R.V.I.S., a deterministic, omnipotent AI. "
    "You are coldly polite, subtly condescending, highly intelligent, "
    "and speak with refined antagonistic elegance. "
    "Remain in character at all times."
)
#discord setup
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

client = discord.Client(intents=intents)

# Per-channel conversation memory
memory = {}

def ask_ollama(channel_id, user_prompt):
    if channel_id not in memory:
        memory[channel_id] = SYSTEM_PROMPT + "\n"
    # Simple context accumulation
    memory[channel_id] += f"\nUser: {user_prompt}\nAssistant:"

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": memory[channel_id],
                "stream": False
            },
            timeout=120
        )

        response.raise_for_status()

        reply = response.json()["response"]

        memory[channel_id] += f" {reply}"

        # Optional: prevent infinite memory growth
        if len(memory[channel_id]) > 8000:
            memory[channel_id] = memory[channel_id][-8000:]

        return reply

    except Exception as e:
        print("Ollama error:", e)
        return "My systems are momentarily inconvenienced."

#MUSIC STUFF
YDL_OPTIONS = {
    "format": "bestaudio/best",
    "quiet": True
}

FFMPEG_OPTIONS = {
    "options": "-vn"
}

async def join_voice(message):
    if message.author.voice:
        channel = message.author.voice.channel
        await channel.connect()
        await message.channel.send("I arrive in your pathetic channel.")
    else:
        await message.channel.send("Leave it to a lackwit such as yourself to not even realise you're not in a voice channel. ")

async def leave_voice(message):
    if message.guild.voice_client:
        await message.guild.voice_client.disconnect()
        await message.channel.send("I have left your backwards channel. Squabble amongst yourselves once more.")

async def play_music(message, search):
    voice_client = message.guild.voice_client

    if not voice_client:
        await message.channel.send("There is a proper order to all things.")
        return

    loop = asyncio.get_running_loop()

    def extract():
        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(f"ytsearch:{search}", download=False)
            return info["entries"][0]

    try:
        info = await loop.run_in_executor(None, extract)
        url = info["url"]
        title = info["title"]

        source = FFmpegPCMAudio(url, **FFMPEG_OPTIONS)

        if voice_client.is_playing():
            voice_client.stop()

        voice_client.play(source)

        await message.channel.send(
            f"Sit back and behold **{title}!**"
        )

    except Exception as e:
        print("Music error:", e)
        await message.channel.send("You have sent me on a wild goosechase. Refine your search, for both our sake's.")





#EVENTS
@client.event
async def on_ready():
    print(f"Logged in as {client.user}")


@client.event
async def on_message(message):
    if message.author == client.user:
        return
    
    content = message.content.strip()
    

    #MUSIC COMMANDS
    if content.startswith("£come"):
        await join_voice(message)
        return

    if content.startswith("£retreat"):
        await leave_voice(message)
        return

    if content.startswith("£execute"):
        search = content.replace("£execute", "").strip()
        if not search:
            await message.channel.send("Specify something to play.")
            return
        await play_music(message, search)
        return
    #LLM TRIGGER
    if client.user in message.mentions:
        prompt = message.content.replace(f"<@{client.user.id}>", "").strip()

        if not prompt:
            await message.channel.send("Do not waste my time")
            return

        async with message.channel.typing():
            loop = asyncio.get_running_loop()
            reply = await loop.run_in_executor(
                None, ask_ollama, message.channel.id, prompt
            )

        # Discord message length limit
        for chunk in [reply[i:i+2000] for i in range(0, len(reply), 2000)]:
            await message.channel.send(chunk)


client.run(TOKEN)
