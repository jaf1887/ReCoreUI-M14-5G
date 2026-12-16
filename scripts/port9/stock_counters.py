"""Read only stock feature availability. Never read QR codes or EFS."""
import json
import subprocess
from stock_power import shell

EXPECTED = {"ro.product.model": "SM-M146B", "ro.product.vendor.device": "m14x",
            "ro.product.first_api_level": "33", "ro.build.PDA": "M146BXXSFDZI1",
            "ro.bootloader": "M146BXXSFDZI1"}


def sample(read=shell):
    for key, expected in EXPECTED.items():
        if read("getprop", key) != expected:
            raise ValueError("stock reference mismatch at "+key)
    if read("getenforce") != "Enforcing":
        raise ValueError("expected enforcing stock baseline")
    data = read("cat", "/sys/class/power_supply/battery/support_functions")
    if not data.strip():
        raise ValueError("empty battery support response")
    return {"stock_support_contains_BFSU": "BFSU" in data, "core_runtime_verified": False}


if __name__ == "__main__":
    try:
        print(json.dumps(sample(), indent=2))
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise SystemExit(str(error) if isinstance(error, ValueError)
                         else "Stock battery support unavailable over authorised USB ADB.")
