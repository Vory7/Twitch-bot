import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
import threading
import asyncio
import json
import os
from Bot import TwitchBot

SAVED_DATA = "res/saved_data.json"

class BotInterface:
    def __init__(self):
        self.main_window = tk.Tk()
        self.main_window.title("Подключение к аккаунту Twitch")
        self.main_window.geometry("400x160+800+400")
        self.main_window.resizable(False, False)

        self.label = ttk.Label(self.main_window, text="Введите никнейм своего канала:")
        self.label.pack()

        self.channel_entry = ttk.Entry(self.main_window)
        self.channel_entry.pack()

        self.label = ttk.Label(self.main_window, text="Введите oath token своего канала:")
        self.label.pack()

        self.oath_entry = ttk.Entry(self.main_window)
        self.oath_entry.pack()

        self.label = ttk.Label(self.main_window, text="Введите client id своего канала:")
        self.label.pack()

        self.id_entry = ttk.Entry(self.main_window)
        self.id_entry.pack()

        self.load_settings()

        self.btn = ttk.Button(self.main_window, text="Запустить бот", command=self.start_bot)
        self.btn.pack()

        self.main_window.protocol("WM_DELETE_WINDOW", self.stop_bot)
        self.main_window.mainloop()

    def load_settings(self):
        if os.path.exists(SAVED_DATA):
            with open(SAVED_DATA, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.channel_entry.insert(0, data.get("channel", ""))
                self.oath_entry.insert(0, data.get("oath", ""))
                self.id_entry.insert(0, data.get("id", ""))

    def save_settings(self):
        data = {
            "channel": self.channel_entry.get(),
            "oath": self.oath_entry.get(),
            "id": self.id_entry.get()
        }
        with open(SAVED_DATA, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def start_bot(self):
        channel = self.channel_entry.get()
        oath = self.oath_entry.get()
        id = self.id_entry.get()
        if not channel or not oath or not id:
            messagebox.showwarning("Ошибка", "Введите все необходимые данные")
            return

        self.save_settings()
        threading.Thread(target=self.run_bot_thread, args=(channel, oath, id,)).start()
        self.create_bot_interface()

    def create_bot_interface(self):
        self.main_window.geometry("800x380+800+400")
        self.main_window.title("Бот-модератор")
        for widget in self.main_window.winfo_children():
            widget.destroy()

        # Часть с запрещенными словами
        self.words_frame = ttk.Frame(self.main_window)
        self.words_frame.grid(row=0, column=0, rowspan=2, ipadx=6, ipady=6, padx=5, pady=5)

        ttk.Label(self.words_frame, text="Добавить запрещенное слово:").pack(anchor="nw")
        self.word_entry = ttk.Entry(self.words_frame)
        self.word_entry.pack(anchor="nw")

        ttk.Button(self.words_frame, text="Добавить слово", command=self.add_word).pack(anchor="nw")

        self.banned_words_listbox = tk.Listbox(self.words_frame)
        self.banned_words_listbox.pack(anchor="nw")

        ttk.Button(self.words_frame, text="Удалить выбранное слово", command=self.remove_word).pack(anchor="nw")

        # Часть с собственными командами
        self.commands_frame = ttk.Frame(self.main_window)
        self.commands_frame.grid(row=0, column=1, ipadx=6, ipady=6, padx=5, pady=5)

        self.commands_label = ttk.Label(self.commands_frame, text="Собственные команды:")
        self.commands_label.pack()

        self.commands_listbox = tk.Listbox(self.commands_frame, width=50, height=10)
        self.commands_listbox.pack(pady=5)

        self.edit_frame = ttk.Frame(self.commands_frame)
        self.edit_frame.pack(pady=5)

        self.command_name_label = ttk.Label(self.edit_frame, text="Имя команды:")
        self.command_name_label.grid(row=0, column=0, padx=5)

        self.command_name_entry = ttk.Entry(self.edit_frame, width=30)
        self.command_name_entry.grid(row=0, column=1, padx=5)

        self.command_description_label = ttk.Label(self.edit_frame, text="Содержание команды:")
        self.command_description_label.grid(row=1, column=0, padx=5)

        self.command_description_entry = ttk.Entry(self.edit_frame, width=30)
        self.command_description_entry.grid(row=1, column=1, padx=5)

        self.add_button = ttk.Button(self.edit_frame, text="Добавить команду", command=self.add_command)
        self.add_button.grid(row=2, column=0, columnspan=2, pady=5)

        self.delete_button = ttk.Button(self.edit_frame, text="Удалить команду", command=self.remove_command)
        self.delete_button.grid(row=3, column=0, columnspan=2, pady=5)

        # Часть с разрешенными ссылками
        self.urls_frame = ttk.Frame(self.main_window)
        self.urls_frame.grid(row=0, column=2, rowspan=2, ipadx=6, ipady=6, padx=5, pady=5)

        ttk.Label(self.urls_frame, text="Добавить разрешенную ссылку:").pack(anchor="nw")
        self.url_entry = ttk.Entry(self.urls_frame)
        self.url_entry.pack(anchor="nw")

        ttk.Button(self.urls_frame, text="Добавить ссылку",
        command=self.add_url).pack(anchor="nw")
        self.whitelisted_urls_listbox = tk.Listbox(self.urls_frame)
        self.whitelisted_urls_listbox.pack(anchor="nw")

        ttk.Button(self.urls_frame, text="Удалить выбранную ссылку", command=self.remove_url).pack(anchor="nw")
        self.update_commands_listbox()
        self.update_banned_words_listbox()
        self.update_whitelisted_urls_listbox()

        ttk.Button(self.main_window, text="Остановить бота", command=self.stop_bot).grid(row=2, column=0, columnspan=3)

    def run_bot_thread(self, channel, oath, id):
        new_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(new_loop)
        new_loop.run_until_complete(self.run_bot(channel, oath, id))

    async def run_bot(self, channel, oath, id):
        self.bot = TwitchBot(channel, oath, id)
        self.bot.loop = asyncio.get_event_loop()
        await self.bot.start()

    def add_word(self):
        word = self.word_entry.get()
        if word.strip() == "":
            messagebox.showwarning("Пустое слово", "Введите слово для добавления.")
            return
        
        self.bot.add_word(word)
        messagebox.showinfo("Слово добавлено", f"Слово '{word}' добавлено в список запрещенных.")
        self.update_banned_words_listbox()
    
    def remove_word(self):
        selected_words = self.banned_words_listbox.curselection()
        if not selected_words:
            messagebox.showwarning("Нет выбора", "Выберите слово для удаления.")
            return
        
        for index in selected_words:
            word = self.banned_words_listbox.get(index)
            self.bot.remove_word(word)

        self.update_banned_words_listbox()
        messagebox.showinfo("Слово удалено", "Выбранные слова удалены из списка запрещенных.")
    
    def update_banned_words_listbox(self):
        self.banned_words_listbox.delete(0, tk.END)
        for word in self.bot.get_banned_words():
            self.banned_words_listbox.insert(tk.END, word)
        self.bot.update()

    def add_url(self):
        url = self.url_entry.get()
        if url.strip() == "":
            messagebox.showwarning("Пустая ссылка", "Введите ссылку для добавления.")
            return
        
        self.bot.add_whitelisted_url(url)
        messagebox.showinfo("Ссылка добавлена", f"Ссылка '{url}' добавлена в список разрешенных.")
        self.update_whitelisted_urls_listbox()

    def remove_url(self):
        selected_urls = self.whitelisted_urls_listbox.curselection()
        if not selected_urls:
            messagebox.showwarning("Нет выбора", "Выберите ссылку для удаления.")
            return
        
        for index in selected_urls:
            url = self.whitelisted_urls_listbox.get(index)
            self.bot.remove_whitelisted_url(url)

        self.update_whitelisted_urls_listbox()
        messagebox.showinfo("Ссылка удалена", "Выбранные ссылки удалены из списка разрешенных.")
    
    def update_whitelisted_urls_listbox(self):
        self.whitelisted_urls_listbox.delete(0, tk.END)
        for url in self.bot.get_whitelisted_urls():
            self.whitelisted_urls_listbox.insert(tk.END, url)
        self.bot.update()

    def add_command(self):
        command_name = self.command_name_entry.get()
        command_description = self.command_description_entry.get()

        if not command_name or not command_description:
            messagebox.showwarning("Пустая команда", "Введите имя и содержание команды.")
            return
        
        self.bot.add_custom_command(command_name, command_description)
        messagebox.showinfo("Команда добавлена", f"Команда '{command_name}' добавлена в список.")
        self.update_commands_listbox()

    def remove_command(self):
        selected_commands = self.commands_listbox.curselection()
        if not selected_commands:
            messagebox.showwarning("Нет выбора", "Выберите команду для удаления.")
            return
        
        for index in selected_commands:
            command_info = self.commands_listbox.get(index)
            command_name = command_info.split(":")[0].strip()
            self.bot.remove_custom_command(command_name)

        self.update_commands_listbox()
        messagebox.showinfo("Команда удалена", "Выбранные команды удалены из списка.")

    def update_commands_listbox(self):
        self.commands_listbox.delete(0, tk.END)
        for command, description in self.bot.get_custom_commands().items():
            self.commands_listbox.insert(tk.END, f"{command}: {description}")
        self.bot.update()

    def stop_bot(self):
        if hasattr(self, 'bot') and self.bot.loop.is_running():
            self.bot.loop.call_soon_threadsafe(self.bot.loop.stop)
        self.main_window.destroy()


if __name__ == "__main__":
 BotInterface()