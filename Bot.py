import json
import os
from twitchio.ext import commands
import botconfig as config
import re

BANNED_WORDS_FILE = "res/banned_words.json"
COMMANDS_FILE = "res/custom_commands.json"
WHITELISTED_URLS_FILE = "res/whitelisted_urls.json"
BAN_DURATION = 600

class TwitchBot(commands.Bot):
    def __init__(self, channel, oauth_token, client_id):
        super().__init__(token=oauth_token, client_id=client_id, nick=channel, prefix='!', initial_channels=[channel])
        self.banned_words = self.load_banned_words()
        self.custom_commands = self.load_custom_commands()
        self.whitelisted_urls =self.load_whitelisted_urls()
        self.url_pattern = re.compile(r'http[s]?://(?:[azA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fAF]))+')
        self.greeted_users = set()
    
        async def event_ready(self):
            print(f'Logged in as | {self.nick}')
            print(f'User id is | {self.user_id}')
            channel = self.get_channel(config.CHANNEL)
            if channel:
                await channel.send('Бот запущен и готов к работе!')
                await channel.send(f'/mod {self.nick}')
        
        async def event_message(self, message):
            print(f'{message.content}')
            await self.handle_commands(message)
            if message.content.startswith('!add_banned_word'):
                return


            if (not message.author.is_mod) or (message.author.name.lower() != config.CHANNEL.lower()):
                if any(banned_word in message.content.lower() for banned_word in self.banned_words):
                    await self.timeout_user(message.channel, message.author.name, BAN_DURATION)
                    await message.channel.send(f'{message.author.name} был временно забанен за использование запрещенных слов.')
                    return
                elif self.url_pattern.search(message.content):
                    urls = self.url_pattern.findall(message.content)
                    if not any(url in self.whitelisted_urls for url in urls):
                        await self.timeout_user(message.channel, message.author.name, 1)
                        await message.channel.send(f"@{message.author.name}, ссылки запрещены в чате.")
                        return

            if message.content.startswith("!"):
                command = message.content.split(" ")[0][1:]
                if command in self.custom_commands:
                    await message.channel.send(self.custom_commands[command])

            if message.author.name.lower() != self.nick.lower() and message.author.name.lower() not in self.greeted_users:
                self.greeted_users.add(message.author.name.lower())
                await message.channel.send(f'Привет, {message.author.name}!')

        async def timeout_user(self, channel, user, time):
            await channel.send(f'/timeout {user} {time}')

        def update(self):
            self.banned_words = self.load_banned_words()
            self.custom_commands = self.load_custom_commands()
            self.whitelisted_urls = self.load_whitelisted_urls()


        @commands.command(name='commands')
        async def list_commands(self, ctx):
            commands_list = "\n".join([f"!{command} " for command, description in self.custom_commands.items()])
            await ctx.send(f"Информационные команды: {commands_list}")

        def load_custom_commands(self):
            if os.path.exists(COMMANDS_FILE) and os.path.getsize(COMMANDS_FILE) > 0:
                with open(COMMANDS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return {}
            
        def save_custom_commands(self):
            with open(COMMANDS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.custom_commands, f, ensure_ascii=False, indent=4)

        def add_custom_command(self, command, description):
            self.custom_commands[command] = description
            self.save_custom_commands()
        
        def remove_custom_command(self, command):
            if command in self.custom_commands:
                del self.custom_commands[command]
                self.save_custom_commands()

        def get_custom_commands(self):
            return self.custom_commands

        #Банворды
        @commands.command(name='banword')
        async def banword(self, ctx):
            if ctx.author.is_mod or ctx.author.name.lower() == config.CHANNEL.lower():
                new_word = ctx.message.content[len(ctx.prefix) + len(ctx.command.name):].strip().lower()
                if new_word and new_word not in self.banned_words:
                    self.banned_words.append(new_word)
                    self.save_banned_words()
                    await ctx.send(f'Слово "{new_word}" добавлено в список запрещенных.')
                else:
                    await ctx.send(f'Слово "{new_word}" уже есть в списке запрещенных или оно некорректно.')
            else:
                await ctx.send('У вас нет прав для выполнения этой команды.')

        def load_banned_words(self):
            if os.path.exists(BANNED_WORDS_FILE) and os.path.getsize(BANNED_WORDS_FILE) > 0:
                with open(BANNED_WORDS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return []

        def add_word(self, word):
            if word.lower() not in self.banned_words:
                self.banned_words.append(word.lower())
                self.save_banned_words()

        def remove_word(self, word):
            if word.lower() in self.banned_words:
                self.banned_words.remove(word.lower())
                self.save_banned_words()

        def get_banned_words(self):
            return self.banned_words

        def save_banned_words(self):
            with open(BANNED_WORDS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.banned_words, f, ensure_ascii=False, indent=4)

 #Белые ссылки
        def load_whitelisted_urls(self):
            if os.path.exists(WHITELISTED_URLS_FILE) and os.path.getsize(WHITELISTED_URLS_FILE) > 0:
                with open(WHITELISTED_URLS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return []

        def save_whitelisted_urls(self):
            with open(WHITELISTED_URLS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.whitelisted_urls, f, ensure_ascii=False, indent=4)

        def add_whitelisted_url(self, url):
            if url not in self.whitelisted_urls:
                self.whitelisted_urls.append(url)
                self.save_whitelisted_urls()

        def remove_whitelisted_url(self, url):
            if url in self.whitelisted_urls:
                self.whitelisted_urls.remove(url)
                self.save_whitelisted_urls()

        def get_whitelisted_urls(self):
            return self.whitelisted_urls
