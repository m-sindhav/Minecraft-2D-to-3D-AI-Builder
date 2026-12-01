from javascript import require, On
from dotenv import load_dotenv
import os
import socket

load_dotenv(override=True)

mineflayer = require("mineflayer")


class BuilderBot:
    def __init__(self, username, on_disconnect=None):
        self.username = username
        self.on_disconnect = on_disconnect

        # Get local IP (for Minecraft LAN connection)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()

        try:
            host = ip
            port = int(os.environ.get("MC_PORT", 54569))  # make sure this matches your Minecraft port
            name = "R2D2"

            self.bot = mineflayer.createBot({
                "host": host,
                "port": port,
                "username": name,
            })

            self.setup_listeners()

        except Exception as e:
            print("❌ Failed to start bot")
            print(e)

    def setup_listeners(self):

        @On(self.bot, "spawn")
        def handle_spawn(*args):
            print("✅ Bot spawned")
            self.bot.chat(f"/tp {self.username}")

        @On(self.bot, "chat")
        def on_chat(this, sender, message, *args):
            if sender == self.bot.username:
                return

            message = str(message).lower()

            if message == "come":
                self.bot.chat(f"/tp {self.username}")

        @On(self.bot, "end")
        def on_end(*args):
            print("⚠️ Bot disconnected.")

            # ✅ critical for fixing restart bug
            if self.on_disconnect:
                try:
                    self.on_disconnect()
                except Exception as e:
                    print("Error in disconnect callback:", e)