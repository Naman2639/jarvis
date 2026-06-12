from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import Callable, Iterable, List


@dataclass(frozen=True)
class Command:
    triggers: List[str]  # normalized phrases
    action: Callable[[str], None]
    response: str = ""
    help_text: str = ""


def _normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def open_url(url: str) -> None:
    try:
        subprocess.Popen(["cmd", "/c", "start", "", url], shell=False)
    except Exception:
        # best-effort fallback to the webbrowser if cmd start fails
        import webbrowser

        webbrowser.open(url)


def resolve_desktop_shortcut(name: str) -> str | None:
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    needle = name.strip().lower()
    if not os.path.isdir(desktop):
        return None

    for filename in os.listdir(desktop):
        lower = filename.lower()
        if not lower.endswith(".lnk") and not lower.endswith(".url"):
            continue

        base = os.path.splitext(filename)[0].lower()
        if needle == base or needle in base or base in needle:
            return os.path.join(desktop, filename)

    return None


def open_program(executable_or_lnk: str) -> None:
    # Works for .lnk and executables/paths
    # Use cmd start so Windows shell handles shortcuts.
    try:
        shortcut_path = None
        if not os.path.isabs(executable_or_lnk) and not os.path.exists(executable_or_lnk):
            shortcut_path = resolve_desktop_shortcut(executable_or_lnk)
            if shortcut_path:
                executable_or_lnk = shortcut_path

        # If the string is a path to an existing file, try os.startfile first
        if os.path.exists(executable_or_lnk):
            os.startfile(executable_or_lnk)
            return
        # If the user named a Store/UWP app (WhatsApp, Spotify, etc.), resolve via Get-StartApps
        appid = _find_store_app_appid(executable_or_lnk)
        if appid:
            # Launch UWP app via explorer shell:appsFolder\AppID
            subprocess.Popen(["explorer.exe", f"shell:appsFolder\\{appid}"], shell=False)
            return

        # Prefer calling cmd start with separate args so quoting is handled
        subprocess.Popen(["cmd", "/c", "start", "", executable_or_lnk], shell=False)
    except Exception as exc:
        # Raise a clear error for the caller to log/handle
        raise RuntimeError(f"Failed to open program '{executable_or_lnk}': {exc}")


def _find_store_app_appid(name: str) -> str | None:
    """Try to find a matching Store app AppID (AppUserModelID) using PowerShell Get-StartApps.

    Returns the AppID string suitable for use with shell:appsFolder\AppID, or None if not found.
    """
    try:
        import json

        # Call PowerShell to get Start menu app list as JSON
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Depth 1",
        ]
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=5)
        apps = json.loads(out.decode("utf-8"))

        # Normalize to list
        if isinstance(apps, dict):
            apps = [apps]

        needle = name.strip().lower()
        for entry in apps:
            app_name = entry.get("Name", "").lower()
            app_id = entry.get("AppID")
            if not app_id:
                continue
            if needle == app_name or needle in app_name:
                return app_id
        return None
    except Exception:
        return None


def run_shell(command: str) -> None:
    subprocess.Popen(["cmd", "/c", command], shell=False)


def build_commands() -> List[Command]:
    # Update these to match your apps/paths if needed.
    return [
        Command(
            triggers=["open chrome", "start chrome", "open google chrome", "open browser"],
            action=lambda _: open_program("Chrome"),
            response="Okay, opening Chrome now.",
            help_text="Open Google Chrome",
        ),
        Command(
            triggers=["open brave", "start brave", "open brave browser"],
            action=lambda _: open_program("Brave"),
            response="Okay, opening Brave now.",
            help_text="Open Brave Browser",
        ),
        Command(
            triggers=["open spotify"],
            action=lambda _: open_program("Spotify"),
            response="Okay, opening Spotify for you.",
            help_text="Open Spotify",
        ),
        Command(
            triggers=["open whatsapp"],
            action=lambda _: open_program("WhatsApp"),
            response="Sure, opening WhatsApp.",
            help_text="Open WhatsApp",
        ),
        Command(
            triggers=["close whatsapp", "exit whatsapp", "quit whatsapp"],
            action=lambda _: run_shell("taskkill /im \"WhatsApp.exe\" /f"),
            response="Closing WhatsApp.",
            help_text="Close WhatsApp",
        ),
        Command(
            triggers=["open notepad"],
            action=lambda _: open_program("notepad"),
            response="Alright, opening Notepad.",
            help_text="Open Notepad",
        ),
        Command(
            triggers=["close notepad", "exit notepad", "quit notepad"],
            action=lambda _: run_shell("taskkill /im \"notepad.exe\" /f"),
            response="Closing Notepad.",
            help_text="Close Notepad",
        ),
        Command(
            triggers=["open excel", "start excel"],
            action=lambda _: open_program("Excel"),
            response="Opening Excel now.",
            help_text="Open Microsoft Excel",
        ),
        Command(
            triggers=["close excel", "exit excel", "quit excel"],
            action=lambda _: run_shell("taskkill /im \"EXCEL.EXE\" /f"),
            response="Closing Excel.",
            help_text="Close Microsoft Excel",
        ),
        Command(
            triggers=["open word"],
            action=lambda _: open_program("Word"),
            response="Opening Word now.",
            help_text="Open Microsoft Word",
        ),
        Command(
            triggers=["open google drive", "open drive"],
            action=lambda _: open_program("Google Drive"),
            response="Opening Google Drive.",
            help_text="Open Google Drive",
        ),
        Command(
            triggers=["close google drive", "exit google drive", "quit google drive"],
            action=lambda _: run_shell("taskkill /im \"googledrivesync.exe\" /f"),
            response="Closing Google Drive.",
            help_text="Close Google Drive",
        ),
        Command(
            triggers=["open american truck simulator", "start american truck simulator", "open ats"],
            action=lambda _: open_program("American Truck Simulator"),
            response="Okay, opening American Truck Simulator.",
            help_text="Open American Truck Simulator",
        ),
        Command(
            triggers=["close american truck simulator", "exit american truck simulator", "quit american truck simulator"],
            action=lambda _: run_shell("taskkill /im \"`unknown`\" /f"),
            response="Closing American Truck Simulator.",
            help_text="Close American Truck Simulator",
        ),
        Command(
            triggers=["open github", "open github desktop"],
            action=lambda _: open_program("GitHub"),
            response="Opening GitHub.",
            help_text="Open GitHub Desktop",
        ),
        Command(
            triggers=["close github", "exit github", "quit github"],
            action=lambda _: run_shell("taskkill /im \"GitHub.exe\" /f"),
            response="Closing GitHub.",
            help_text="Close GitHub Desktop",
        ),
        Command(
            triggers=["open chrome remote desktop", "open remote desktop"],
            action=lambda _: open_program("Chrome Remote Desktop"),
            response="Opening Chrome Remote Desktop.",
            help_text="Open Chrome Remote Desktop",
        ),
        Command(
            triggers=["close chrome remote desktop", "exit chrome remote desktop", "quit chrome remote desktop"],
            action=lambda _: run_shell("taskkill /im \"chrome_remote_desktop.exe\" /f"),
            response="Closing Chrome Remote Desktop.",
            help_text="Close Chrome Remote Desktop",
        ),
        Command(
            triggers=["open instagram"],
            action=lambda _: open_program("Instagram"),
            response="Opening Instagram.",
            help_text="Open Instagram",
        ),
        Command(
            triggers=["close instagram", "exit instagram", "quit instagram"],
            action=lambda _: run_shell("taskkill /im \"Instagram.exe\" /f"),
            response="Closing Instagram.",
            help_text="Close Instagram",
        ),
        Command(
            triggers=["open linkedin"],
            action=lambda _: open_program("LinkedIn"),
            response="Opening LinkedIn.",
            help_text="Open LinkedIn",
        ),
        Command(
            triggers=["close linkedin", "exit linkedin", "quit linkedin"],
            action=lambda _: run_shell("taskkill /im \"LinkedIn.exe\" /f"),
            response="Closing LinkedIn.",
            help_text="Close LinkedIn",
        ),
        Command(
            triggers=["open microsoft edge", "open edge"],
            action=lambda _: open_program("Microsoft Edge"),
            response="Opening Microsoft Edge.",
            help_text="Open Microsoft Edge",
        ),
        Command(
            triggers=["close edge", "close microsoft edge", "exit edge"],
            action=lambda _: run_shell("taskkill /im \"msedge.exe\" /f"),
            response="Closing Microsoft Edge.",
            help_text="Close Microsoft Edge",
        ),
        Command(
            triggers=["open qflipper"],
            action=lambda _: open_program("qFlipper"),
            response="Opening qFlipper.",
            help_text="Open qFlipper",
        ),
        Command(
            triggers=["close qflipper", "exit qflipper", "quit qflipper"],
            action=lambda _: run_shell("taskkill /im \"qflipper.exe\" /f"),
            response="Closing qFlipper.",
            help_text="Close qFlipper",
        ),
        Command(
            triggers=["open this pc", "open my computer"],
            action=lambda _: open_program("explorer.exe"),
            response="Opening This PC.",
            help_text="Open This PC",
        ),
        Command(
            triggers=["open zoom", "open zoom workplace"],
            action=lambda _: open_program("Zoom Workplace"),
            response="Opening Zoom Workplace.",
            help_text="Open Zoom Workplace",
        ),
        Command(
            triggers=["close zoom", "close zoom workplace", "exit zoom", "quit zoom"],
            action=lambda _: run_shell("taskkill /im \"Zoom.exe\" /f"),
            response="Closing Zoom Workplace.",
            help_text="Close Zoom Workplace",
        ),
    ]


def match_command(recognized_text: str, commands: Iterable[Command]) -> Command | None:
    text = _normalize(recognized_text)
    for cmd in commands:
        for trig in cmd.triggers:
            if text == trig or trig in text:
                return cmd
    # Fallback: support generic open/close commands even if not explicitly defined.
    if text.startswith("open "):
        target = text[len("open "):].strip()
        return Command(
            triggers=[f"open {target}"],
            action=lambda _: open_program(target),
            response=f"Opening {target}.",
            help_text="Open an application or shortcut",
        )

    if text.startswith("close "):
        target = text[len("close "):].strip()
        proc_name = target if target.lower().endswith(".exe") else f"{target}.exe"
        return Command(
            triggers=[f"close {target}"],
            action=lambda _: run_shell(f"taskkill /im \"{proc_name}\" /f"),
            response=f"Closing {target}.",
            help_text="Close a running application",
        )

    return None

