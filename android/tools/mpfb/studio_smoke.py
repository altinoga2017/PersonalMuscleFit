"""ADB smoke test against the actual APK UI and Filament viewer."""
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PKG = "com.personal.musclefit.stabilitypreview"
PID = None


def adb(*args):
    return subprocess.check_output(["adb", *args], text=True, timeout=35).strip()


def alive():
    current = adb("shell", "pidof", PKG)
    assert current == PID, f"App process changed: {PID} -> {current}"


def hierarchy():
    alive()
    target = "/sdcard/musclefit-smoke.xml"
    for _ in range(4):
        adb("shell", "rm", "-f", target)
        adb("shell", "uiautomator", "dump", target)
        alive()
        try:
            return ET.fromstring(adb("shell", "cat", target))
        except (subprocess.CalledProcessError, ET.ParseError):
            time.sleep(0.6)
    raise AssertionError("App stayed alive but Android did not expose its UI hierarchy")


def locate(root, value, attr):
    return next((node for node in root.iter("node") if node.get(attr) == value), None)


def wait(value, attr="text"):
    for _ in range(6):
        element = locate(hierarchy(), value, attr)
        if element is not None:
            return element
        time.sleep(0.5)
    raise AssertionError(f"Missing {attr}: {value}")


def bounds(node):
    return [int(part) for part in re.findall(r"\d+", node.attrib["bounds"])]


def tap(label):
    x1, y1, x2, y2 = bounds(wait(label))
    adb("shell", "input", "tap", str((x1+x2)//2), str((y1+y2)//2))


def ready(asset):
    wait(f"3D model loaded: models/{asset}.glb", "content-desc")
    print(f"Loaded {asset}, PID {PID}", flush=True)


try:
    adb("logcat", "-c")
    adb("shell", "wm", "size", "1200x2200")
    adb("shell", "wm", "density", "320")
    adb("shell", "am", "start", "-W", "-n", f"{PKG}/com.personal.musclefit.MainActivity")
    PID = adb("shell", "pidof", PKG)
    assert PID, "Preview did not start"
    ready("mpfb-pilot")
    for label, asset in (("Speed: 1×", "mpfb-curl-slow"),
                         ("Biceps focus", "mpfb-curl-muscles-slow"),
                         ("Speed: 0.5×", "mpfb-curl-muscles"),
                         ("Biceps focus", "mpfb-pilot"),
                         ("Alternating", "mpfb-alternating"), ("Lateral", "mpfb-lateral"),
                         ("Front", "mpfb-front"), ("Press", "mpfb-press"), ("Squat", "mpfb-squat"),
                         ("Curl", "mpfb-pilot")):
        tap(label)
        ready(asset)
    tap("Stop")
    wait("Play")
    ready("mpfb-pilot")
    tap("Reset view")
    ready("mpfb-pilot")
    tap("Play")
    wait("Stop")
    tap("Exercises")
    ready("push-up-anatomy")
    tap("Studio")
    ready("push-up-studio")
    tap("3D Studio")
    ready("mpfb-pilot")
    for label, asset in (("Press", "mpfb-press"), ("Curl", "mpfb-pilot")) * 3:
        tap(label)
        ready(asset)
    with open("/tmp/musclefit-studio.png", "wb") as output:
        subprocess.run(["adb", "exec-out", "screencap", "-p"], stdout=output, check=True, timeout=15)
    alive()
    crash = adb("logcat", "-b", "crash", "-d")
    assert PKG not in crash, crash
finally:
    with open("/tmp/musclefit-studio.log", "w") as output:
        subprocess.run(["adb", "logcat", "-d", "-t", "2000"], stdout=output, timeout=25)
