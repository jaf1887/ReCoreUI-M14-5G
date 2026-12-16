"""Read stock DEX only. No device, EFS or sysfs access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PINS = {
    "target": "46810360e05627d013a09428129f33239fd9be31b190338815b2f3f322e9f01a",
    "primary": "197af03cff1eb2e14bf360f474a556d7b1f10e49dcea1387336b4bc905d3a393",
    "version": "2369f63cafd56a98ae154c07af12dc50d75e4d2d46ea27689894e59af16d0470",
}


def properties(text):
    result = {}
    for key in ("ro.product.vendor.device", "ro.product.first_api_level"):
        values = [line.split("=", 1)[1].strip() for line in text.splitlines()
                  if line.strip().startswith(key+"=")]
        if len(values) != 1 or not values[0]:
            raise ValueError("missing or ambiguous "+key)
        result[key] = values[0]
    return result["ro.product.vendor.device"], int(result["ro.product.first_api_level"])


def temperature_possible(device, launch):
    # DZK6 BattFeatures.<clinit> 57-115 and 229-240. BFSU still required.
    return launch >= 37 or device.startswith(("m1q", "m2q", "m3q", "m1s", "m2s", "m3s"))


def check_counter(trace, prefix, pc, join):
    path = "/efs/FactoryApp/"+prefix+"batt_full_status_usage"
    rows = trace.splitlines()
    start = rows.index(f"{pc} CONST_STRING v8 {path}")
    if rows[start+7:start+11] != [
            f"{pc+15} IF_NEZ v2 target={pc+23}",
            f"{pc+17} IGET_OBJECT v2 v0 Lcom/android/server/battery/batteryInfo/BaseData;->efsPaths:Ljava/util/ArrayList;",
            f"{pc+19} INVOKE_VIRTUAL v2 v8 Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z",
            f"{pc+22} GOTO target={join}"]:
        raise ValueError("unexpected type zero path "+path)
    return path


def audit(root):
    a, b = root/"m14-tree", root/"m17-fixed"
    traces = {}
    with tempfile.TemporaryDirectory() as tmp:
        cp = "/usr/share/java/*"
        subprocess.run(["javac", "-cp", cp, "-d", tmp, Path(__file__).with_name("BatteryTrace.java")],
                       check=True)
        for role, tree, jar in (("target", a, "services"), ("primary", b, "services"),
                                ("version", b, "framework")):
            data = subprocess.check_output(["java", "-DbatteryCounters=true", "-cp", tmp+":"+cp,
                                            "BatteryTrace", tree/"system/system/framework"/(jar+".jar")])
            if hashlib.sha256(data).hexdigest() != PINS[role]:
                raise ValueError("review changed counter trace "+role)
            traces[role] = data.decode()
    paths = [check_counter(traces["primary"], *args) for args in
             [("", 2057, 2120), ("high_", 2169, 2232), ("low_", 2277, 2340)]]
    if paths[0] not in traces["target"]:
        raise ValueError("stock base counter changed")
    result = {}
    for tree in (a, b):
        device, launch = properties((tree/"vendor/build.prop").read_text())
        result[tree.name] = dict(device=device, launch_api=launch,
                                 temperature_possible=temperature_possible(device, launch))
    parts = (b/"system", b/"product", a/"vendor", a/"odm")
    if not all(part.is_dir() for part in parts):
        raise ValueError("missing Core partition")
    merged = "\n".join(path.read_text() for part in parts for path in sorted(part.rglob("build.prop"))
                       if path.is_file() and not path.is_symlink())
    if properties(merged) != ("m14x", 33):
        raise ValueError("unexpected Core battery selector inputs")
    return dict(stock_vendor_inputs=result, trace_sha256=PINS, type_zero_paths_if_enabled=paths,
                runtime_properties_verified=False, support_functions_verified=False)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
