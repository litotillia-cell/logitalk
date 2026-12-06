import base64
import io
import threading
import uuid
from socket import socket, AF_INET, SOCK_STREAM

from PIL import Image
from customtkinter import *

HOST = 'localhost'
PORT = 8080


class MainWindow(CTk):
    def __init__(self):
        super().__init__()

        self.geometry('400x300')
        self.title("Chat Client LogiTalk")

        self.username = "new user"
        self.messages = {}
        self.reaction_emoji = "👍"

        self.label = None
        self.menu_frame = CTkFrame(self, width=30, height=300)
        self.menu_frame.pack_propagate(False)
        self.menu_frame.place(x=0, y=0)

        self.is_show_menu = False
        self.speed_animate_menu = -20

        self.btn = CTkButton(self, text='▶️', command=self.toggle_show_menu, width=30)
        self.btn.place(x=0, y=0)

        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.place(x=0, y=0)

        self.message_entry = CTkEntry(self, placeholder_text='Введіть повідомлення:', height=40)
        self.message_entry.place(x=0, y=0)

        self.send_button = CTkButton(self, text='➡️', width=50, height=40, command=self.send_message)
        self.send_button.place(x=0, y=0)

        self.open_img_button = CTkButton(self, text='📎', width=50, height=40, command=self.open_image)
        self.open_img_button.place(x=0, y=0)

        self.adaptive_ui()

        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect((HOST, PORT))

            hello = f"TEXT@SYSTEM@{self.username}@{self.username} приєднався(лась) до чату!\n"
            self.sock.sendall(hello.encode('utf-8'))

            threading.Thread(target=self.recv_message, daemon=True).start()

        except Exception as e:
            self.add_message(f"Не вдалося підключитися до сервера: {e}", reaction_enabled=False)

    def toggle_show_menu(self):
        if self.is_show_menu:
            self.is_show_menu = False
            self.speed_animate_menu *= -1
            self.btn.configure(text='▶️')
            self.show_menu()
        else:
            self.is_show_menu = True
            self.speed_animate_menu *= -1
            self.btn.configure(text='◀️')
            self.show_menu()

            self.label = CTkLabel(self.menu_frame, text='Імʼя')
            self.label.pack(pady=30)

            self.entry = CTkEntry(self.menu_frame, placeholder_text="Ваш нік...")
            self.entry.pack()

            self.save_button = CTkButton(self.menu_frame, text="Зберегти", command=self.save_name)
            self.save_button.pack()

    def show_menu(self, *args):
        self.menu_frame.configure(width=self.menu_frame.winfo_width() + self.speed_animate_menu)

        if not self.menu_frame.winfo_width() >= 200 and self.is_show_menu:
            self.after(10, self.show_menu, *args)
        elif self.menu_frame.winfo_width() >= 60 and not self.is_show_menu:
            self.after(10, self.show_menu, *args)

            if self.label:
                self.label.destroy()
            if getattr(self, "entry", None):
                self.entry.destroy()
            if getattr(self, "save_button", None):
                self.save_button.destroy()

    def save_name(self):
        new_name = self.entry.get().strip()
        if new_name and new_name != self.username:
            old_name = self.username
            self.username = new_name
            self.add_message(f"[SYSTEM] Ви змінили нік з {old_name} на {new_name}", reaction_enabled=False)
            data = f"TEXT@SYSTEM@SYSTEM@{old_name} змінив(ла) нік на {new_name}\n"
            try:
                self.sock.sendall(data.encode('utf-8'))
            except:
                pass

    def adaptive_ui(self, *args):
        self.menu_frame.configure(height=self.winfo_height())
        self.chat_field.place(x=self.menu_frame.winfo_width())
        self.chat_field.configure(
            width=self.winfo_width() - self.menu_frame.winfo_width() - 20,
            height=self.winfo_height() - 40
        )
        self.send_button.place(x=self.winfo_width() - 50, y=self.winfo_height() - 40)
        self.message_entry.place(x=self.menu_frame.winfo_width(), y=self.send_button.winfo_y())
        self.message_entry.configure(width=self.winfo_width() - self.menu_frame.winfo_width() - 110)
        self.open_img_button.place(x=self.winfo_width() - 105, y=self.send_button.winfo_y())

        self.after(50, self.adaptive_ui, *args)

    def add_message(self, message, img=None, message_id=None, author=None, reaction_enabled=True):
        message_frame = CTkFrame(self.chat_field, fg_color='grey')
        message_frame.pack(pady=5, anchor='w')

        wraplength_size = self.winfo_width() - self.menu_frame.winfo_width() - 40

        label = CTkLabel(
            message_frame,
            text=message,
            wraplength=wraplength_size,
            text_color='white',
            image=img,
            compound='top',
            justify='left'
        ) if img else CTkLabel(
            message_frame,
            text=message,
            wraplength=wraplength_size,
            text_color='white',
            justify='left'
        )
        label.pack(padx=10, pady=5)

        if reaction_enabled and message_id:
            self.messages[message_id] = {
                "frame": message_frame,
                "reaction_button": None,
                "reaction_label": None,
                "count": 0,
                "reacted": False,
                "author": author
            }
            self.add_reaction_button(message_frame, message_id)

    def add_reaction_button(self, frame, message_id):
        reaction_frame = CTkFrame(frame, fg_color='transparent')
        reaction_frame.pack(pady=(0, 5))

        reaction_button = CTkButton(
            reaction_frame,
            text=self.reaction_emoji,
            text_color="black",
            font=(None,25),
            width=25,
            height=25,
            fg_color='transparent',
            hover_color='grey',
            command=lambda: self.toggle_reaction(message_id)
        )
        reaction_button.pack(side='left')

        reaction_label = CTkLabel(reaction_frame, text="0", width=20)
        reaction_label.pack(side='left', padx=(2, 5))

        self.messages[message_id]["reaction_button"] = reaction_button
        self.messages[message_id]["reaction_label"] = reaction_label

    def toggle_reaction(self, message_id):
        if message_id not in self.messages:
            return
        message = self.messages[message_id]
        if message["reacted"]:
            action = "remove"
            message["reacted"] = False
            message["count"] = max(0, message["count"] - 1)
        else:
            action = "add"
            message["reacted"] = True
            message["count"] += 1
        self.update_reaction_counter(message_id)
        data = f"REACTION@{message_id}@{self.reaction_emoji}@{action}@{self.username}\n"
        try:
            self.sock.sendall(data.encode('utf-8'))
        except:
            pass

    def update_reaction_counter(self, message_id):
        if message_id not in self.messages:
            return
        message = self.messages[message_id]
        message["reaction_label"].configure(text=str(message["count"]))

        message["reaction_button"].configure(text_color="yellow") if message["reacted"] else message["reaction_button"].configure(text_color="black")

    def send_message(self):
        message = self.message_entry.get().strip()
        if message:
            message_id = str(uuid.uuid4())
            self.add_message(f"{self.username}: {message}", message_id=message_id, author=self.username)
            data = f"TEXT@{message_id}@{self.username}@{message}\n"
            try:
                self.sock.sendall(data.encode('utf-8'))
            except:
                pass
        self.message_entry.delete(0, END)

    def recv_message(self):
        buffer = ""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode('utf-8', errors='ignore')
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    self.after(0, self.handle_line, line.strip())
            except:
                break
        try:
            self.sock.close()
        except:
            pass

    def handle_line(self, line):
        if not line:
            return
        if line.startswith("REACTION@"):
            parts = line.split("@", 4)
            if len(parts) >= 5:
                message_id = parts[1]
                emoji = parts[2]
                action = parts[3]
                username = parts[4]
                self.handle_reaction(message_id, emoji, action, username)
            return

        parts = line.split("@", 3)
        msg_type = parts[0]
        if msg_type == "TEXT":
            if len(parts) >= 4:
                message_id = parts[1]
                author = parts[2]
                message = parts[3]
                if message_id == "SYSTEM":
                    self.add_message(f"[SYSTEM] {message}", reaction_enabled=False)
                else:
                    self.add_message(f"{author}: {message}", message_id=message_id, author=author)
        elif msg_type == "IMAGE":
            parts = line.split("@", 4)
            if len(parts) >= 5:
                message_id = parts[1]
                author = parts[2]
                filename = parts[3]
                b64_img = parts[4]
                try:
                    img_data = base64.b64decode(b64_img)
                    pil_img = Image.open(io.BytesIO(img_data))
                    ctk_img = CTkImage(pil_img, size=(300, 300))
                    self.add_message(
                        f"{author} надіслав(ла) зображення: {filename}",
                        img=ctk_img,
                        message_id=message_id,
                        author=author
                    )

                except Exception as e:
                    self.add_message(f"Помилка відображення зображення: {e}", reaction_enabled=False)
        else:
            self.add_message(line, reaction_enabled=False)

    def handle_reaction(self, message_id, emoji, action, username):
        if message_id not in self.messages:
            return
        message = self.messages[message_id]
        if username == self.username:
            return
        if action == "add":
            message["count"] += 1
        elif action == "remove":
            message["count"] = max(0, message["count"] - 1)
        self.update_reaction_counter(message_id)

    def open_image(self):
        file_name = filedialog.askopenfilename()
        if not file_name:
            return
        try:
            message_id = str(uuid.uuid4())
            with open(file_name, "rb") as f:
                raw = f.read()
            b64_data = base64.b64encode(raw).decode()
            short_name = os.path.basename(file_name)
            data = f"IMAGE@{message_id}@{self.username}@{short_name}@{b64_data}\n"
            self.sock.sendall(data.encode('utf-8'))
            self.add_message(f"Ви надіслали зображення: {short_name}", img=CTkImage(
                light_image=Image.open(file_name),
                size=(300, 300)), message_id=message_id, author=self.username)

        except Exception as e:
            self.add_message(f"Не вдалося надіслати зображення: {e}", reaction_enabled=False)

if __name__ == "__main__":
    win = MainWindow()
    win.mainloop()