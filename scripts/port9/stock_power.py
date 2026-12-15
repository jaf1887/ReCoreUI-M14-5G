"""Read a single stock binary F sample. Never collect device identifiers."""
import json
import re
import subprocess


def shell(*args):
    return subprocess.check_output(["adb", "-d", "shell", *args], text=True,
                                   timeout=10, stderr=subprocess.DEVNULL).strip()


def sample(read=shell):
    for prop, required in (("ro.product.model", "SM-M146B"), ("ro.product.device", "m14x"),
                           ("ro.build.PDA", "M146BXXSFDZI1"), ("ro.bootloader", "M146BXXSFDZI1")):
        if read("getprop", prop) != required:
            raise ValueError("stock reference mismatch at "+prop)
    if read("getenforce") != "Enforcing":
        raise ValueError("expected enforcing stock baseline")
    values = {}
    for node in ("status", "temp", "current_now", "current_avg", "power_avg"):
        try:
            value = read("cat", "/sys/class/power_supply/battery/"+node)
        except subprocess.CalledProcessError:
            values[node] = "read_failed"
            continue
        if node == "status":
            values[node] = value if value in ("Full", "Charging", "Discharging",
                                              "Not charging", "Unknown") else "unexpected"
        else:
            values[node] = int(value) if re.fullmatch(r"-?[0-9]{1,18}", value) else "unexpected"
    return dict(shell_sample_raw=values, units_verified=False, health_app_access_verified=False)


if __name__ == "__main__":
    try:
        print(json.dumps(sample(), indent=2))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error) if isinstance(error, ValueError)
                         else "Stock sample blocked. Check a single authorised USB device and ADB.")
