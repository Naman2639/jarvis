from __future__ import annotations

import json
import mimetypes
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from typing import Iterable, Optional
from urllib.parse import parse_qs, urlparse

import pyttsx3
import speech_recognition as sr

from commands import build_commands, match_command

HOST = "0.0.0.0"
PORT = 8000
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

mimetypes.init()

jarvis_state = {
    "listening": False,
    "last_heard": "",
    "last_response": "Awaiting command...",
    "remote_command_count": 0,
}

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class JarvisRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/run":
            self.respond_json({"error": "Not found"}, 404)
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            self.respond_json({"error": "Invalid JSON"}, 400)
            return

        command_text = payload.get("command") if isinstance(payload, dict) else None
        if not command_text:
            self.respond_json({"error": "Missing command field"}, 400)
            return

        self.respond_json(run_remote_command(command_text, self.server.commands))

    def log_message(self, format: str, *args: object) -> None:
        # Silence the default HTTP server log output.
        return

    def get_query_param(self, query: dict[str, list[str]], key: str) -> str | None:
        values = query.get(key)
        if not values:
            return None
        return values[0]

    def serve_static(self, path: str) -> None:
        safe_path = os.path.normpath(os.path.join(STATIC_DIR, path.lstrip("/")))
        if not safe_path.startswith(os.path.abspath(STATIC_DIR)) or not os.path.isfile(safe_path):
            self.respond_json({"error": "Not found"}, 404)
            return

        content_type, _ = mimetypes.guess_type(safe_path)
        content_type = content_type or "application/octet-stream"
        with open(safe_path, "rb") as static_file:
            data = static_file.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in {"/", "/index.html"}:
            return self.serve_static("index.html")

        if path.startswith("/static/"):
            return self.serve_static(path[len("/static/"):])

        if path == "/status":
            self.respond_json(
                {
                    "status": "running",
                    "voice_listener": jarvis_state["listening"],
                    "last_heard": jarvis_state["last_heard"],
                    "last_response": jarvis_state["last_response"],
                    "remote_command_count": jarvis_state["remote_command_count"],
                    "commands": [trigger for cmd in self.server.commands for trigger in cmd.triggers],
                }
            )
            return

        if path == "/commands":
            self.respond_json(
                [
                    {
                        "triggers": cmd.triggers,
                        "help_text": cmd.help_text,
                    }
                    for cmd in self.server.commands
                ]
            )
            return

        if path == "/run":
            text = self.get_query_param(query, "command")
            if not text:
                self.respond_json({"success": False, "error": "Missing command parameter"}, 400)
                return
            self.respond_json(run_remote_command(text, self.server.commands))
            return

        self.respond_json({"error": "Not found"}, 404)

    def respond_json(self, data: dict, status: int = 200) -> None:
        encoded = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def respond_html(self, html: str) -> None:
        encoded = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def choose_jarvis_voice(engine: pyttsx3.Engine) -> None:
    voices = engine.getProperty("voices")
    preferred = ["zira", "david", "allan", "heather", "microsoft"]
    for candidate in preferred:
        for voice in voices:
            name_lower = voice.name.lower()
            id_lower = voice.id.lower()
            if candidate in name_lower or candidate in id_lower:
                engine.setProperty("voice", voice.id)
                return
    if voices:
        engine.setProperty("voice", voices[0].id)


def init_speech_engine() -> pyttsx3.Engine:
    engine = pyttsx3.init()
    engine.setProperty("rate", 160)
    engine.setProperty("volume", 1.0)
    choose_jarvis_voice(engine)
    return engine

ENGINE = init_speech_engine()


def speak(text: str) -> None:
    try:
        ENGINE.say(text)
        ENGINE.runAndWait()
    except RuntimeError:
        fallback_engine = init_speech_engine()
        fallback_engine.say(text)
        fallback_engine.runAndWait()


def listen_and_recognize(recognizer: sr.Recognizer, mic: sr.Microphone) -> Optional[str]:
    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("Listening...")
        audio = recognizer.listen(source, timeout=10, phrase_time_limit=8)

    try:
        return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"Speech recognition service error: {e}")
        return None


def run_remote_command(text: str, commands: Iterable[object]) -> dict:
    normalized = " ".join(text.strip().lower().split())
    cmd = match_command(normalized, commands)
    if not cmd:
        return {"success": False, "error": "Command not recognized", "command": normalized}

    jarvis_state["remote_command_count"] += 1
    jarvis_state["last_heard"] = normalized
    reply = cmd.response or cmd.help_text or "Running command."
    jarvis_state["last_response"] = reply

    try:
        cmd.action(normalized)
        threading.Thread(target=speak, args=(reply,), daemon=True).start()
        return {"success": True, "command": normalized, "reply": reply}
    except Exception as exc:
        print(f"Remote command failed: {exc}")
        jarvis_state["last_response"] = "Sorry, I could not complete that command."
        threading.Thread(target=speak, args=(jarvis_state["last_response"],), daemon=True).start()
        return {"success": False, "error": str(exc), "command": normalized}


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def open_control_center(local_ip: str, port: int) -> None:
    url = f"http://{local_ip}:{port}"
    try:
        subprocess.Popen(["cmd", "/c", "start", "", "chrome", url], shell=False)
    except OSError:
        webbrowser.open(url)


def start_remote_server(commands: list[object]) -> ThreadedHTTPServer:
    server = ThreadedHTTPServer((HOST, PORT), JarvisRequestHandler)
    server.commands = commands
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def main() -> None:
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    commands = build_commands()

    server = start_remote_server(commands)
    local_ip = get_local_ip()
    url = f"http://{local_ip}:{PORT}"
    print(f"Remote control available at {url}")
    print("Opening Jarvis Control Center in your browser...")
    open_control_center(local_ip, PORT)

    speak("Personal Jarvis is ready")

    while True:
        jarvis_state["listening"] = True
        recognized = listen_and_recognize(recognizer, mic)
        jarvis_state["listening"] = False

        if not recognized:
            print("No clear command")
            continue

        normalized_print = " ".join(recognized.strip().split())
        jarvis_state["last_heard"] = normalized_print
        jarvis_state["last_response"] = "Heard your command. Processing..."
        print(f"Heard: {normalized_print}")

        if normalized_print.lower() in {"exit", "quit", "stop jarvis"}:
            speak("Goodbye")
            server.shutdown()
            return

        cmd = match_command(normalized_print, commands)
        if not cmd:
            jarvis_state["last_response"] = "I did not understand. Try again."
            speak(jarvis_state["last_response"])
            continue

        reply = cmd.response or cmd.help_text or "Running command."
        jarvis_state["last_response"] = reply
        speak(reply)

        try:
            cmd.action(normalized_print)
        except Exception as e:
            print(f"Command failed: {e}")
            jarvis_state["last_response"] = "Sorry, I could not complete that command."
            speak(jarvis_state["last_response"])

        time.sleep(0.5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)

