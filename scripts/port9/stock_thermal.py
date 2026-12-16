"""Read only DZI1 Android thermal HAL type 3 samples. No device identifiers or logs."""
import json
import math
import re
from stock_power import shell


def parse(dump):
    lines = [s.strip() for s in dump.splitlines()]
    marker = "Current temperatures from HAL:"
    if lines.count(marker) != 1 or lines.count("HAL Ready: true") != 1:
        raise ValueError("no unique live thermal HAL section")
    rows = []
    for line in lines[lines.index(marker)+1:]:
        if not line:
            continue
        if not line.startswith("Temperature{"):
            break
        match = re.fullmatch(r"Temperature\{mValue=([^,]+), mType=(-?\d+), mName=([^,]+), mStatus=([0-6])\}", line)
        if not match:
            raise ValueError("unexpected temperature format")
        value, kind, name, status = match.groups()
        if kind != "3":
            continue
        number = float(value)
        if not math.isfinite(number) or number in (-999, -888, -99.9, -88.8, 32768):
            raise ValueError("invalid skin sample")
        rows.append(dict(literal_skin=name == "SKIN", celsius=number, status=int(status)))
    if not rows:
        raise ValueError("no current type 3 samples")
    return dict(android_hal_type_3=rows, samsung_callback_verified=False, throttling_verified=False)


def sample(read=shell):
    for prop, expected in (("ro.product.model", "SM-M146B"), ("ro.product.device", "m14x"),
                           ("ro.build.PDA", "M146BXXSFDZI1"), ("ro.bootloader", "M146BXXSFDZI1")):
        if read("getprop", prop) != expected:
            raise ValueError("stock baseline mismatch at "+prop)
    if read("getenforce") != "Enforcing":
        raise ValueError("stock enforcement required")
    return parse(read("dumpsys", "thermalservice"))


if __name__ == "__main__":
    print(json.dumps(sample(), indent=2))
