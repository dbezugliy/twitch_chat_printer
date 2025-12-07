import os
import requests
from dotenv import load_dotenv
from twitchio.ext import commands
import generate
import print as printer_script
import subprocess
from PIL import Image

ANIMATED_EMOTES = False
CACHE_DIR = 'cache'

load_dotenv()
TOKEN = os.getenv('ACCESS_TOKEN')
CHANNEL_NAME = os.getenv('TWITCH_ACCOUNT')
CLIENT_ID = os.getenv('CLIENT_ID')

TOKEN = f"oauth:{TOKEN}"

if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

emote_map = {}
badge_map = {}
http = requests.Session()

def download_image(url, filename):
    path = os.path.join(CACHE_DIR, filename)
    if os.path.exists(path):
        return path
    try:
        r = http.get(url, timeout=5)
        if r.status_code == 200:
            with open(path, 'wb') as f:
                f.write(r.content)
            return path
    except Exception as e:
        print(f"[WARN] Failed to download {filename}: {e}")
    return None

def load_assets(channel_id):
    headers = {'Client-ID': CLIENT_ID, 'Authorization': f"Bearer {TOKEN.replace('oauth:', '')}"}

    #Badges
    for url in ['https://api.twitch.tv/helix/chat/badges/global', f'https://api.twitch.tv/helix/chat/badges?broadcaster_id={channel_id}']:
        try:
            r = http.get(url, headers=headers)
            if r.status_code == 200:
                for set_data in r.json().get('data', []):
                    set_id = set_data['set_id']
                    for v in set_data['versions']:
                        badge_map[f"{set_id}/{v['id']}"] = v['image_url_2x']
        except: pass

    #7TV
    try:
        r = http.get(f"https://7tv.io/v3/users/twitch/{channel_id}")
        if r.status_code == 200:
            for e in r.json().get('emote_set', {}).get('emotes', []):
                emote_map[e['name']] = {'url': f"https:{e['data']['host']['url']}/2x.webp", 'filename': f"7tv_{e['id']}.webp"}
    except: pass

    #BTTV
    try:
        r = http.get(f"https://api.betterttv.net/3/cached/users/twitch/{channel_id}")
        if r.status_code == 200:
            data = r.json()
            for e in data.get('channelEmotes', []) + data.get('sharedEmotes', []):
                emote_map[e['code']] = {'url': f"https://cdn.betterttv.net/emote/{e['id']}/2x", 'filename': f"bttv_{e['id']}.png"}
    except: pass

    #FFZ
    try:
        r = http.get(f"https://api.frankerfacez.com/v1/room/id/{channel_id}")
        if r.status_code == 200:
            for s in r.json().get('sets', {}).values():
                for e in s.get('emoticons', []):
                    u = e.get('urls', {})
                    url = u.get('2', u.get('1'))
                    if url: emote_map[e['name']] = {'url': f"https:{url}" if url.startswith('//') else url, 'filename': f"ffz_{e['id']}.png"}
    except: pass
    
    print(f"Assets Loaded: {len(emote_map)} Emotes, {len(badge_map)} Badges")

class Bot(commands.Bot):
    def __init__(self):
        super().__init__(token=TOKEN, prefix='!', initial_channels=[CHANNEL_NAME])

    async def event_ready(self):
        print(f'Logged in as | {self.nick}')
        try:
            users = await self.fetch_users(names=[CHANNEL_NAME])
            if users: load_assets(users[0].id)
        except Exception as e: print(f"Setup Error: {e}")
        print('Ready')

    async def event_message(self, message):
        if message.echo: return
        
        # 1. Badges
        badge_files = []
        if message.tags and message.tags.get('badges'):
            b_data = message.tags['badges']
            if isinstance(b_data, str): 
                b_data = {k:v for k,v in [b.split('/') for b in b_data.split(',')]}
            
            if isinstance(b_data, dict):
                for k, v in b_data.items():
                    key = f"{k}/{v}"
                    if key in badge_map:
                        path = download_image(badge_map[key], f"badge_{k}_{v}.png")
                        if path: badge_files.append(path)

        # 2. Parse Twitch native emotes from message tags
        word_to_twitch_emote = {}
        if message.tags and 'emotes' in message.tags and message.tags['emotes']:
            try:
                #"emoteid:start-end,start-end/emoteid2:start-end"
                for emote_data in message.tags['emotes'].split('/'):
                    emote_id, positions = emote_data.split(':')
                    for pos in positions.split(','):
                        start, end = map(int, pos.split('-'))
                        emote_text = message.content[start:end+1]
                        word_to_twitch_emote[emote_text] = emote_id
            except Exception as e:
                print(f"[WARN] Failed to parse Twitch emotes: {e}")

        # 3. Message Parsing
        content_parts = []
        for word in message.content.split():
            #twitch native emote
            if word in word_to_twitch_emote:
                emote_id = word_to_twitch_emote[word]
                url = f"https://static-cdn.jtvnw.net/emoticons/v2/{emote_id}/default/dark/2.0"
                path = download_image(url, f"twitch_{emote_id}.png")
                if path:
                    try:
                        with Image.open(path) as img:
                            img.seek(0)
                            content_parts.append({'type': 'image', 'path': path, 'width': img.width, 'height': img.height})
                    except: 
                        content_parts.append(word)
                else: 
                    content_parts.append(word)
            #third-party emotes
            elif word in emote_map:
                e = emote_map[word]
                path = download_image(e['url'], e['filename'])
                if path:
                    try:
                        with Image.open(path) as img:
                            img.seek(0)
                            content_parts.append({'type': 'image', 'path': path, 'width': img.width, 'height': img.height})
                    except: content_parts.append(word)
                else: content_parts.append(word)
            else: 
                content_parts.append(word)

        print(f"[CHAT] {message.author.name}: {message.content}")

        # 4. Print
        try:
            generate.create_ticket(
                title=content_parts,
                sender=message.author.name,
                badges=badge_files,
                animate=ANIMATED_EMOTES
            )
            subprocess.run(['python', 'print.py'])
        except Exception as e:
            print(f"[ERROR] {e}")

if __name__ == "__main__":
    bot = Bot()
    bot.run()