from flask import Flask, jsonify, request
from bot.bot import BuilderBot

import json
from utils import complete_schematic
from bot.bot_skills import build_from_json

app = Flask(__name__)

BOT_INSTANCE = None  # global bot instance


@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"


@app.route("/spawn_bot")
def spawn_bot():
    global BOT_INSTANCE

    username = request.args.get("username")

    if BOT_INSTANCE is None:
        BOT_INSTANCE = BuilderBot(username)
        print("✅ Bot started")
        return jsonify({"status": "Bot started"})
    else:
        return jsonify({"status": "Bot already running"})


@app.route("/build", methods=["POST"])
def build():

    global BOT_INSTANCE

    if BOT_INSTANCE is None:
        print("❌ No bot instance")
        return jsonify({"error": "no_bot"}), 400

    data = request.get_json()
    print("📥 RECEIVED DATA:", data)

    data = complete_schematic(data)

    if data is None:
        print("❌ Invalid JSON after cleanup")
        return jsonify({"error": "invalid_json"}), 400

    print("✅ VALID DATA")

    build_from_json(BOT_INSTANCE.bot, data)

    num_blocks = len(data.get("blocks", []))
    print(f"🚧 Building {num_blocks} blocks")

    return jsonify({"status": "built", "blocks": num_blocks})


if __name__ == "__main__":
    app.run(debug=True)