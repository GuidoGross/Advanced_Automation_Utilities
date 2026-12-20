from tui_utilities import header, print, decimal_format
from pathlib import Path
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
COMMIT_MESSAGE_PATH = PROJECT_ROOT / "commit_message.txt"

def main():
    start_time = time.perf_counter()
    header("Commit Message Cleanup")
    if not COMMIT_MESSAGE_PATH.is_file():
        print("No commit message file found.", color = "#00ff00", bold = True)
        return 0
    try: COMMIT_MESSAGE_PATH.unlink()
    except OSError as error:
        print([
            ("Could not remove:", {"bold": True}), (f" {COMMIT_MESSAGE_PATH}. {error}", {})
        ], color = "#ff0000")
        return 1
    duration = (time.perf_counter() - start_time) * 1_000
    print([
        ("Commit message cleanup completed in:", {"bold": True}),
        (f" {decimal_format(duration, decimals = 0)}ms", {})
    ], color = "#00ff00")
    return 0

if __name__ == "__main__": raise SystemExit(main())