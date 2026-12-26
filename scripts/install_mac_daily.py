"""Install the per-user 09:00 Mac collector after an interactive run."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys

from local_snapshot import LOCAL, ROOT


def main():
    if sys.platform != "darwin" or not shutil.which("gh"):
        raise SystemExit("需要 macOS 和已登录的 GitHub CLI (gh)")
    subprocess.run(["gh", "auth", "status", "--hostname", "github.com"], check=True)
    if not (LOCAL / "profile").is_dir() or not list(LOCAL.glob("????-??-??.json")):
        raise SystemExit("请先完成一次交互采集")
    label = "com.ttoriaa.dongchedi-daily"
    target = Path.home() / "Library/LaunchAgents" / (label + ".plist")
    target.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "Label": label,
        "ProgramArguments": [sys.executable, "-u", str(ROOT / "scripts/local_snapshot.py"),
                             "collect", "--scheduled", "--upload"],
        "EnvironmentVariables": {"PATH": str(Path(shutil.which("gh")).parent) + ":/usr/bin:/bin"},
        "StartCalendarInterval": {"Hour": 9, "Minute": 0},
        "StandardOutPath": str(LOCAL / "daily.log"),
        "StandardErrorPath": str(LOCAL / "errors.log"),
    }
    with target.open("xb") as handle:
        plistlib.dump(config, handle)
    try:
        subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(target)], check=True)
    except Exception:
        target.unlink()
        raise
    print("已启用每天本地时间 09:00 采集", target)


if __name__ == "__main__":
    main()
