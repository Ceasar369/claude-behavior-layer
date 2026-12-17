"""sessions_window.py — the one window each Chrome profile keeps for sessions, behind mine, and what opens or shows a tab in it."""

# One window for a profile, never one for a session: they would pile up. It stands once its sessions leave,
# holding the extension's own page, because a profile with no window cannot open one without taking the front.
# Chrome's scripting names no window's profile, so that page's address carries it.
# It runs on macOS's own Python 3.9: tools/browser-start.py imports it.

import os
import subprocess
import time
from urllib.parse import quote

# Microsoft's Playwright Extension.
EXTENSION = "mmlmfjhmonkocbjadbfplnigmagldckm"
APP = os.environ.get("SESSIONS_WINDOW_APP") or "com.google.Chrome"
BINARY = os.environ.get("SESSIONS_WINDOW_BINARY") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FOLDER = os.environ.get("SESSIONS_WINDOW_FOLDER") or os.path.expanduser("~/Library/Application Support/Google/Chrome")

# Only AppleScript opens a tab in silence: the same step from JavaScript raises the window and takes the front.
# A new tab is selected as it opens, so the one I may be watching is selected again.
OPEN = """
on run {appId, home, address}
	using terms from application "Google Chrome"
		tell application id appId
			set shown to URL of tabs of windows
			repeat with i from 1 to count shown
				if item i of shown contains home then
					set w to window id (id of window i)
					set was to active tab index of w
					tell w to make new tab at end of tabs with properties {URL:address}
					set active tab index of w to was
					return "done"
				end if
			end repeat
		end tell
	end using terms from
end run
"""

# JavaScript reaches my own Chrome by its pid. AppleScript reaches an app by name alone, which a hidden copy shares.
SCRIPT = """
function run([pid, home, verb, address]) {
  const app = Application(Number(pid));
  for (const w of app.windows()) {
    const shown = w.tabs.url();
    if (!shown.includes(home)) continue;
    if (verb === 'show' || verb === 'turn') {
      const at = shown.map(u => u.startsWith(address)).lastIndexOf(true);
      if (at < 0) return 'no tab';
      w.activeTabIndex = at + 1;
    }
    if (verb === 'show') {
      w.minimized = false;
      w.index = 1;
      app.activate();
    }
    return 'done';
  }
  return 'no window';
}
"""

# Chrome activates itself with a profile's first window, and with each new tab, whatever it is asked. This hands
# the front back each time, until SECONDS end. Only an Apple Event's activate works: macOS ignores activateWithOptions.
GIVE_BACK = """
ObjC.import('AppKit');
function run(argv) {
  const space = $.NSWorkspace.sharedWorkspace;
  const front = () => {
    $.NSThread.sleepForTimeInterval(0.01);
    $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(0.001));
    return space.frontmostApplication;
  };
  const mine = front();
  $.NSFileHandle.fileHandleWithStandardOutput.writeData($('noted\\n').dataUsingEncoding($.NSUTF8StringEncoding));
  if (ObjC.unwrap(mine.bundleIdentifier) === argv[0]) return;
  for (const end = Date.now() + argv[1] * 1000; Date.now() < end;) {
    if (ObjC.unwrap(front().bundleIdentifier) !== argv[0]) continue;
    Application(ObjC.unwrap(mine.bundleIdentifier)).activate();
  }
}
"""


def home(profile: str) -> str:
    """The address of the page profile PROFILE's window for sessions keeps open."""
    return f"chrome-extension://{EXTENSION}/manage.html#{quote(profile)}"


def running() -> int:
    """My own Chrome's pid, or 0. Its lock names it: a hidden copy a session starts wears the same app's name."""
    try:
        pid = int(os.readlink(os.path.join(FOLDER, "SingletonLock")).rsplit("-", 1)[1])
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError, IndexError):
        return 0


def ask(profile: str, verb: str, address: str = "") -> str:
    """What PROFILE's window answers: "done", "no tab", "no window", or "unknown". VERB is find, show or turn."""
    pid = running()
    if not pid:
        return "no window"
    done = subprocess.run(["osascript", "-l", "JavaScript", "-", str(pid), home(profile), verb, address], input=SCRIPT,
                          capture_output=True, text=True, check=False)
    return done.stdout.strip() or "unknown"


def open_tab(profile: str, address: str) -> bool:
    """ADDRESS opened in PROFILE's window, behind mine; False when it has none."""
    if ask(profile, "find") != "done":
        return False
    for _ in range(10):  # a hidden copy of Chrome answering in its place lives a few seconds
        done = subprocess.run(["osascript", "-", APP, home(profile), address], input=OPEN,
                              capture_output=True, text=True, check=False)
        if done.stdout.strip() == "done":
            return True
        time.sleep(0.5)
    return False


def give_back(seconds: int) -> None:
    """The app in front now, put back there the moment Chrome takes its place, within SECONDS."""
    p = subprocess.Popen(["osascript", "-l", "JavaScript", "-e", GIVE_BACK, APP, str(seconds)], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    p.stdout.readline()
