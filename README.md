# Gemma-Flow Translator 🚀

A production-ready, cross-platform AI translator powered by **Gemma 3** (local) with a seamless online fallback.

## Features
- **Floating Action Button (FAB):** A modern, draggable button that stays on top of all windows. Click it to translate whatever is in your clipboard.
- **Local AI Engine:** Privacy-first translation using Ollama's `gemma3:1b`.
- **Hybrid Fallback:** Seamlessly switches to Google Translate if the local model is unavailable.
- **Smart Overlay:** Translations appear in a fade-in/fade-out bubble near your cursor.
- **System Tray Integration:** Minimize the app to the system tray for a clutter-free experience.
- **Configurable:** Easily change the target language and model through a simple settings menu.

## Prerequisites

### 1. Install Ollama
Download and install Ollama from [ollama.com](https://ollama.com).

### 2. Download the Gemma 3 Model
Open your terminal and run:
```bash
ollama run gemma3:1b
```
*(You can close the terminal once the download is complete; the app will communicate with the Ollama background service.)*

## Installation

1. **Clone the repository** (or download the files).
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the App
Run the following command in your terminal:
```bash
python setup.py --run
```

## Stopping the App
To cleanly shut down the application, the system tray icon, and the background Ollama engine:
```bash
python setup.py --stop
```
Alternatively, you can **Right-click** the system tray icon and select **Quit**.

## Building the Executable
To compile the application into a standalone Windows executable:
1. Run the build command:
   ```bash
   python setup.py --build
   ```
2. Find the output in the `dist/` folder.

## Usage
1. Copy any text to your clipboard.
2. Click the **Gemma-Flow** floating button at the bottom right of your screen.
3. The translation will appear near your mouse cursor.
4. **Right-click** the button for Settings or to Quit.

## Configuration
You can modify `config.json` manually or use the settings menu in the app:
- `target_language`: The language you want to translate to (default: English).
- `local_model`: Change to `gemma3n:e2b` for a different version if available.
- `bubble_duration`: How long the translation stays visible (in seconds).

## Troubleshooting

### Icon Not Visible
If the floating button appears as a solid blue circle without an icon:
1. Ensure `icon.png` is in the same directory as `main.py`.
2. Delete the `build` and `dist` folders and re-run the build command.
3. Check if your antivirus is blocking local file access for the application.

### Local Translation Not Working
1. Ensure Ollama is running (`ollama serve`).
2. Verify the model is downloaded: `ollama list`.
3. If the app asks to use "Online Translation", it means it cannot reach the local Ollama server (usually on port 11434).

### Button Positioning
If the FAB is off-screen, right-click the system tray icon and select "Open" to reset its position to the bottom-right corner.
