laptop to insta# Personal Jarvis (Voice Command Assistant)

A small Windows Python project that listens to your microphone, converts speech to text, matches the text to commands, and then runs actions (open apps like Chrome/Spotify/WhatsApp/Notepad).

## Requirements
- Windows 10/11
- Python 3.9+ recommended

## Setup
Open **Command Prompt** in this folder:

```bat
cd C:\Users\naman\Desktop\personal-jarvis
```

Run the installer script to create a virtual environment and install dependencies:

```bat
install.bat
```

If you prefer manual setup or the default Python store package is missing audio modules, use:

```bat
py -3.10 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> Notes:
> - `pyaudio` requires the correct build tools on Windows. If installation fails, install Visual C++ Build Tools and re-run `pip install`.
> - This uses Google Web Speech via `SpeechRecognition`.

## Run
After install, start the assistant with:

```bat
run.bat
```

Or manually:

```bat
.venv\Scripts\activate
python jarvis.py
```

## Remote phone control
Once Jarvis starts, it will print a local network URL like:

```text
Remote control available at http://192.168.x.x:8000
```

Open that URL from your Android phone browser on the same Wi-Fi network to send commands remotely.

From another device, you can also use the HTTP API:

```http
GET /run?command=open%20chrome
POST /run
Content-Type: application/json
{
  "command": "open chrome"
}
```

## Android and phone connectivity
- This project runs on Windows and exposes a local web interface.
- Your Android phone can connect over the same Wi-Fi network.
- Bluetooth is not included in this version; a dedicated mobile app or Bluetooth bridge would be required for that.

## Build a Windows executable
Optional: create a single-file executable with PyInstaller:

```bat
build_exe.bat
```

This will generate `dist\jarvis.exe` if successful.

## Voice commands (initial set)
You can say:
- **"open chrome"**
- **"open spotify"**
- **"open whatsapp"**
- **"open notepad"**

To stop:
- **"exit"** / **"quit"** / **"stop jarvis"**

## Customizing commands
Edit `commands.py`:
- Add new triggers (phrases)
- Provide an `action` function

The command matcher checks if the recognized text **equals** a trigger or **contains** it.

