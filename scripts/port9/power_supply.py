"""Compare DZI1 and DZK6 health HAL files without changing the vendor trees."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from module_graph import ramdisk

PINS = {
    "bin/hw/vendor.samsung.hardware.health-service": "7d47770a792d42e91e576cde627565b410b40c7fd65b8ba8c3711be499e9b3d6",
    "etc/init/vendor.samsung.hardware.health-service.rc": "496218eb480fe77e0118a2af392acbb057d70878631066be4cb6a8d9db9a2f66",
    "etc/vintf/manifest/vendor.samsung.hardware.health-service.xml": "034b6dd38782057353b42648e1f7041150bd582344d80ea5408e5bdf85ac564f",
    "lib64/vendor.samsung.hardware.health-V1-ndk.so": "d328bff81e834aa0a0593b7831f3e79ac7be8e40137561387b6b3cd68fa84397",
    "lib64/vendor.samsung.hardware.thermal@1.0.so": "d602a9d7ed3abc01b93e7ed408cc5a1ad601078e23e628c3e9db94a1b9c1c095"
}
BATTERY = "f1c164361189561db5d80adf11410b93658b5fb17d1c918f8c6df5d2dd6115bd"


def attribute_strings(service, driver):
    prefix = b"/sys/class/power_supply/battery/"
    names = {s[len(prefix):] for s in service.split(bytes(1)) if s.startswith(prefix)}
    if not names:
        raise ValueError("no battery attribute references")
    strings = set(driver.split(bytes(1)))
    return {name.decode("ascii"): name in strings for name in sorted(names)}


def audit(root):
    for source in ("m14-tree", "m17-fixed"):
        for path, digest in PINS.items():
            data = (root/source/"vendor"/path).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"unexpected {source} vendor file {path}")
    driver = subprocess.check_output(["cpio", "-i", "--quiet", "--to-stdout",
                                      "lib/modules/sec-battery.ko"], input=ramdisk(root))
    if hashlib.sha256(driver).hexdigest() != BATTERY:
        raise ValueError("unexpected battery module")
    service = (root/"m14-tree/vendor/bin/hw/vendor.samsung.hardware.health-service").read_bytes()
    return dict(shared_vendor_files=PINS, battery_module=BATTERY,
                literal_matches=attribute_strings(service, driver), runtime_verified=False)


def registration(trace):
    sections = [s for s in trace.split("\n\n") if s.startswith(
        "Lcom/android/server/BatteryService;->registerContentObserver(")]
    if len(sections) != 1:
        raise ValueError("missing unique BatteryService registration")
    lines = sections[0].splitlines()[1:]
    def one(text):
        found = [i for i, line in enumerate(lines) if text in line]
        if len(found) != 1:
            raise ValueError("unexpected registration trace " + text)
        return found[0]
    node = one("/sys/class/power_supply/battery/wc_param_info")
    empty = next(
        i for i in range(node, len(lines)) if "Ljava/lang/String;->isEmpty()Z" in lines[i])
    write = one("->sehWriteEnableToParam(")
    end = int(lines[-1].split()[0])
    if not (node < empty < write and "->readNode(" in lines[node+1]
            and lines[empty-1].endswith(f" IF_EQ target={end}")
            and lines[empty+1].endswith(" MOVE_RESULT")
            and lines[empty+2].endswith(f" IF_NEZ target={end}")
            and lines[-1].endswith(" RETURN_VOID")):
        raise ValueError("wireless parameter guard changed")
    return dict(empty_branch_pc=int(lines[empty+2].split()[0]),
                write_pc=int(lines[write].split()[0]), return_pc=end)


def framework(root):
    import tempfile
    pins = {"m14-tree": "1d8dee11d4bbc7c846aa5986e11cad2835fcc7e6663ecc15116d390cdca7ec26",
            "m17-fixed": "a78b0f98ba30ddd804ab04b463215caf94631309560a278b5607ef29c9b42c6a"}
    reports = {}
    with tempfile.TemporaryDirectory() as tmp:
        cp = f"{tmp}:{root}/dex-tools/usr/share/java/*:/usr/share/java/*"
        subprocess.run(["javac", "-cp", cp, "-d", tmp, Path(__file__).with_name("BatteryTrace.java")],
                       check=True)
        for source, digest in pins.items():
            jar = root/source/"system/system/framework/services.jar"
            if hashlib.sha256(jar.read_bytes()).hexdigest() != digest:
                raise ValueError("unexpected services.jar")
            trace = subprocess.check_output(["java", "-Dwireless=true", "-cp", cp,
                                             "BatteryTrace", jar], text=True)
            reports[source] = registration(trace)
            reader = next(section for section in trace.split("\n\n") if section.startswith(
                "Lcom/android/server/battery/BattUtils;->readNode(Ljava/lang/String;Z)"))
            # Reviewed control flow for these two SHA-pinned services archives only.
            start, count, handler, jump, empty, ret = {
                "m14-tree": (14, 10, 62, 77, 2, 86),
                "m17-fixed": (17, 12, 67, 82, 3, 94),
            }[source]
            for marker in (f"v1 {empty} CONST_STRING ", f"v1 {ret} RETURN_OBJECT",
                           f"catch {start}+{count} Ljava/io/IOException; at {handler}",
                           f"{handler+1} GOTO target={jump}"):
                if marker not in reader.splitlines():
                    raise ValueError("unrecognized BattUtils exception path")
            reports[source]["io_exception_handler_pc"] = handler
    return reports


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    print(json.dumps(dict(audit(root), registration=framework(root)), indent=2))
