# Minecraft Image Builder
 
A Streamlit app that turns 2D images into 3D Minecraft builds. Upload an image, and the app converts it into a block schematic and sends it to a bot server that places the blocks in-game.
# Minecraft Image Builder
 
A Streamlit app that turns 2D images into 3D Minecraft builds. Upload an image, and the app converts it into a block schematic and sends it to a Flask bot server, which uses a Mineflayer bot to place the blocks in-game.
 
Built for the MSU AI Club. Won 1st place at the Final Showcase.
 
## How it works
 
1. **Resize and sharpen.** The image is scaled down (Low / Medium / High quality = 36 / 39 / 43 pixels max) with Lanczos resampling and sharpened so edges survive.
2. **Reduce colors.** The image is quantized to 28 colors with Pillow.
3. **Pixels to blocks.** Each pixel is matched to the closest of 48 Minecraft blocks (concrete, wool, and terracotta in 16 colors each) using a weighted color distance plus a brightness correction.
4. **Smoothing.** Empty cells surrounded by the same block type are filled in.
5. **Depth.** Depth Anything V2 Small runs locally (Hugging Face `transformers`) to estimate depth. The depth map is normalized with NumPy and scaled to up to 11 block layers (set by the 3D Effect option: Flat / Normal / Strong).
6. **Schematic.** The blocks and their x, y, z positions are exported as a JSON schematic. Builds are capped at 1,150 blocks.
7. **Build.** The schematic is posted to the Flask bot server, which places the blocks in Minecraft.
An optional **Enhance with AI** checkbox sends the schematic to the Claude API for modification. If the response can't be parsed, the app falls back to a local method that adds a depth layer behind each block. The core pipeline runs locally and does not need an API key.
 
## Tech stack
 
Python, Streamlit, Flask, Pillow, NumPy, Hugging Face Transformers, Depth Anything V2 Small, Mineflayer (Node.js), Claude API (optional)
 
## Setup
 
**Requirements:** Python 3, Node.js 18 or newer, and a Minecraft Java account.
 
1. Clone the repo and create a virtual environment:
```bash
git clone https://github.com/m-sindhav/Minecraft-2D-to-3D-AI-Builder.git
cd Minecraft-2D-to-3D-AI-Builder
python -m venv .venv
```
 
   Activate it (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on Mac/Linux).
 
2. Install the Python dependencies:
```bash
pip install -r requirements.txt
```
 
3. Install the bot's Node dependencies:
```bash
cd bot
npm install
cd ..
```
 
4. (Optional) To use "Enhance with AI", create a `.env` file in the project root with your key:
```
ANTHROPIC_API_KEY=your_key_here
```
 
5. Start the bot server (runs on `http://localhost:5000`):
```bash
python app.py
```
 
6. In a second terminal, start the web app:
```bash
streamlit run main.py
```
 
The depth model (about 100 MB) downloads from Hugging Face the first time you run the app.
 
## Usage
 
1. Open a Minecraft world or server for the bot to join.
2. Enter your Minecraft username in the app and click **Start Bot**.
3. Pick a quality level and 3D effect.
4. Upload an image and check the processed and block previews.
5. Click **BUILD** to place it in-game.
Transparent PNGs work best, since the background is left empty. Images without transparency (like JPGs) will have their backgrounds built as blocks too.
 
## Project structure
 
```
main.py           Streamlit interface and image-to-schematic pipeline
app.py            Flask server (/bot, /build) that controls the Minecraft bot
utils.py          Image processing, block matching, schematic export
claude_client.py  Optional Claude API step with local fallback
bot/              Mineflayer bot and block-placing logic
```
 
## Notes
 
- The bot server (`app.py`) must be running before you click **Start Bot** or **BUILD**.
- Large builds are trimmed to 1,150 blocks to keep placement fast and safe for the bot.
 
Built for the MSU AI Club. Won 1st place at the Final Showcase.
 
## How it works
 
1. **Resize and sharpen.** The image is scaled down (Low / Medium / High quality = 36 / 39 / 43 pixels max) with Lanczos resampling and sharpened so edges survive.
2. **Reduce colors.** The image is quantized to 28 colors with Pillow.
3. **Pixels to blocks.** Each pixel is matched to the closest of 48 Minecraft blocks (concrete, wool, and terracotta in 16 colors each) using a weighted color distance plus a brightness correction.
4. **Smoothing.** Empty cells surrounded by the same block type are filled in.
5. **Depth.** Depth Anything V2 Small runs locally (Hugging Face `transformers`) to estimate depth. The depth map is normalized with NumPy and scaled to up to 11 block layers (set by the 3D Effect option: Flat / Normal / Strong).
6. **Schematic.** The blocks and their x, y, z positions are exported as a JSON schematic. Builds are capped at 1,150 blocks.
7. **Build.** The schematic is posted to the bot server, which places the blocks in Minecraft.
An optional **Enhance with AI** checkbox sends the schematic to the Claude API for modification. If the response can't be parsed, the app falls back to a local method that adds a depth layer behind each block. The core pipeline runs locally and does not need an API key.
 
## Tech stack
 
Python, Streamlit, Pillow, NumPy, Hugging Face Transformers, Depth Anything V2 Small, Claude API (optional)
 
## Setup
 
1. Clone the repo and create a virtual environment:
```bash
git clone https://github.com/m-sindhav/minecraft-image-builder.git
cd minecraft-image-builder
python -m venv .venv
```
 
   Activate it (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on Mac/Linux).
 
2. Install dependencies:
```bash
pip install streamlit pillow numpy requests transformers torch anthropic python-dotenv
```
 
3. (Optional) To use "Enhance with AI", copy `.env.example` to `.env` and add your key:
```
ANTHROPIC_API_KEY=your_key_here
```
 
4. Start the bot server: `python main.py` (runs on `http://localhost:5000`).
5. In a second terminal, start the app:
```bash
streamlit run app.py
```
 
The depth model (about 100 MB) downloads from Hugging Face the first time you run the app.
 
## Usage
 
1. Enter your Minecraft username and click **Start Bot**.
2. Pick a quality level and 3D effect.
3. Upload an image and check the processed and block previews.
4. Click **BUILD** to place it in-game.
Transparent PNGs work best, since the background is left empty. Images without transparency (like JPGs) will have their backgrounds built as blocks too.
 
## Project structure
 
```
app.py            Streamlit interface and main pipeline
utils.py          Image processing, block matching, schematic export
claude_client.py  Optional Claude API step with local fallback
main.py           Bot server entry point
bot/              Bot logic and data models
```
 
## Notes
 
- The bot server and a Minecraft world must be running before you click BUILD.
- Large builds are trimmed to 1,150 blocks to keep placement fast and safe for the bot.
 
