"""Read-only SSRM native registration and HyPer interface audit."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from native import architecture

CLASSES = {"LoadDetectMonitor": "libdevicehealth.ssrm.samsung.so",
           "CustomFrequencyManagerService": "libcfms.ssrm.samsung.so"}
HAL = "vendor.samsung.hardware.hyper"
API = "Lcom/android/internal/app/IBatteryStats"
PROXY = API + "$Stub$Proxy"
SERVICE = "Lcom/android/server/am/BatteryStatsService"
WORKER = SERVICE+"$$ExternalSyntheticLambda14"
HISTORY = "Lcom/android/internal/os/BatteryStatsHistory"
FIELDS = {
    "m14-tree": "ap_temp:B pa_temp:B skin_temp:B sub_batt_temp:B current:S",
    "m17-fixed": "tempAp:S tempPa:S tempSkin:S tempSubBattery:S iNow:S iSysAvg:S",
}


def battery(trace, tree):
    fields = FIELDS[tree].split()
    signature = "setTemperatureNCurrent(" + "I"*len(fields) + ")V"
    bodies = {}
    for line in trace.splitlines():
        if line.startswith("  "):
            body.append(line.strip())
            continue
        owner, method = line.split()[1].split(";->")
        expected = "run()V" if tree == "m17-fixed" and owner == WORKER else signature
        if method != expected or owner in bodies:
            raise ValueError("unexpected battery method")
        bodies[owner] = body = []
    if tree == "m17-fixed":
        check_worker(bodies.get(SERVICE, []), bodies.pop(WORKER, []))
    if set(bodies) != {API, API+"$Default", PROXY, SERVICE, HISTORY}:
        raise ValueError("missing or unexpected battery role")
    writes = [s for s in bodies[PROXY] if "Parcel;->write" in s]
    if writes != ["INVOKE_VIRTUAL Landroid/os/Parcel;->writeInterfaceToken(Ljava/lang/String;)V"] + [
            "INVOKE_VIRTUAL Landroid/os/Parcel;->writeInt(I)V"]*len(fields):
        raise ValueError("battery parcel layout")
    if "INVOKE_VIRTUAL "+API+"$Stub;->setTemperatureNCurrent_enforcePermission()V" not in bodies[SERVICE]:
        raise ValueError("missing battery permission call")
    actual = [s.split("->")[1] for s in bodies[HISTORY]
              if s.startswith("IPUT_") and " Landroid/os/BatteryStats$HistoryItem;->" in s]
    if actual != fields:
        raise ValueError("battery history layout")
    return dict(signature=signature, history=fields)


def check_worker(service, worker):
    slots = [1, 2, 3, 5, 6]
    captures = [s for s in service if s.startswith(("CAPTURE_SLOT ", "IPUT "))]
    expected = [item for i in slots for item in
                (f"CAPTURE_SLOT {i}", f"IPUT {WORKER};->f${i}:I")]
    reads = [s for s in worker if s.startswith("IGET ")]
    call = ("INVOKE_VIRTUAL_RANGE Lcom/android/server/power/stats/BatteryStatsImpl;"
            "->setTemperatureNCurrentLocked(IIIIIJJ)V")
    if captures != expected or reads != [f"IGET {WORKER};->f${i}:I" for i in slots] or call not in worker:
        raise ValueError("DZK6 battery worker changed")


def sub_battery(output, tree):
    owner = "Lcom/android/server/power/stats/BatteryStatsImpl;->"
    field = "mSub_batt_temp:I" if tree == "m14-tree" else "mTempSubBattery:I"
    expected = [owner+"<init> IPUT "+field, owner+"setTemperatureNCurrentLocked IGET "+field]
    if sorted(output.splitlines()) != sorted(expected):
        raise ValueError("unexpected direct sub-battery field references")
    return dict(field=field, direct_writers_in_services=["<init>"], readers=["setTemperatureNCurrentLocked"])


def trace_both(root):
    with tempfile.TemporaryDirectory() as tmp:
        cp = tmp + ":/usr/share/java/dexlib2.jar:/usr/share/java/guava.jar"
        subprocess.run(["javac", "-cp", cp, "-d", tmp, Path(__file__).with_name("BatteryTrace.java")],
                       check=True)
        for tree in FIELDS:
            framework = root/tree/"system/system/framework"
            trace = subprocess.check_output(["java", "-Ddzk6="+str(tree == "m17-fixed").lower(),
                                             "-cp", cp, "BatteryTrace",
                                             framework/"framework.jar", framework/"services.jar"], text=True)
            accesses = subprocess.check_output(["java", "-DsubBattery=true", "-cp", cp,
                                                "BatteryTrace", framework/"services.jar"], text=True)
            yield dict(**inspect(root, tree), battery=battery(trace, tree),
                       sub_battery=sub_battery(accesses, tree))


def sections(path):
    output = subprocess.check_output(["readelf", "-SW", path], text=True)
    found = {}
    for name, va, off, size in re.findall(
            r"\]\s+(\.\S+)\s+PROGBITS\s+(\w+)\s+(\w+)\s+(\w+)", output):
        if name in (".text", ".rodata", ".data.rel.ro", ".data"):
            if name in found:
                raise ValueError("ambiguous section")
            found[name] = tuple(int(n, 16) for n in (va, off, size))
    return found


def registrations(data, layout, width):
    if width not in (4, 8):
        raise ValueError("unsupported pointer size")
    for _, off, size in layout.values():
        if off < 0 or size < 0 or off + size > len(data):
            raise ValueError("invalid section")
    base, offset, size = layout[".rodata"]
    start, _, length = layout[".text"]

    def string(addr):
        if not base <= addr < base + size:
            return b""
        pos = offset + addr - base
        end = data.find(b"\0", pos, min(offset + size, pos + 512))
        return data[pos:end] if end >= 0 else b""

    result = set()
    for section in (".data", ".data.rel.ro"):
        if section not in layout:
            continue
        _, off, count = layout[section]
        for pos in range(off, off + count - 3*width + 1, width):
            n, s, fn = struct.unpack_from("<III" if width == 4 else "<QQQ", data, pos)
            name = string(n)
            if not re.fullmatch(rb"native\w+", name):
                continue
            sig = string(s)
            if not re.fullmatch(rb"\([^)]*\).+", sig):
                continue
            if width == 4:
                fn &= ~1
            if not start <= fn < start + length:
                raise ValueError("registration outside text")
            descriptor = (name + sig).decode("ascii")
            if descriptor in result:
                raise ValueError("duplicate JNI binding")
            result.add(descriptor)
    if not result:
        raise ValueError("no registrations")
    return result


def declarations(system, cp):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["java", "-cp", cp, "org.jf.baksmali.Main", "d",
                        system/"framework/ssrm.jar", "-o", tmp], check=True)
        base = Path(tmp)/"com/android/server/ssrm"
        return {name: set(re.findall(r"^\.method .*?\bnative (native\S+)$",
                                    (base/(name+".smali")).read_text(), re.M))
                for name in CLASSES}


def interface_hash(path):
    hashes = set(re.findall(rb"(?<![0-9a-f])[0-9a-f]{40}\x00", path.read_bytes()))
    if len(hashes) != 1:
        raise ValueError("ambiguous HyPer hash " + path.name)
    return hashes.pop()[:-1].decode()


def inspect(root, tree):
    system = root/tree/"system/system"
    vendor = root/tree/"vendor"
    declared = declarations(system, str(root/"dex-tools/usr/share/java/*")+":/usr/share/java/*")
    results = {}
    for abi, width in (("lib", 4), ("lib64", 8)):
        chain = [CLASSES["CustomFrequencyManagerService"], "libhyperintf.so", HAL+"-V2-cpp.so"]
        for name in chain:
            path = system/abi/name
            with path.open("rb") as stream:
                if architecture(stream.read(20)) != abi:
                    raise ValueError("wrong HyPer architecture")
        for name, dependency in zip(chain, chain[1:]):
            dynamic = subprocess.check_output(["readelf", "-d", system/abi/name], text=True)
            if dependency not in re.findall(r"\(NEEDED\).*?\[([^]]+)\]", dynamic):
                raise ValueError("missing dependency "+dependency)
        for cls, name in CLASSES.items():
            path = system/abi/name
            data = path.read_bytes()
            if architecture(data[:20]) != abi or ("com/android/server/ssrm/"+cls).encode()+b"\0" not in data:
                raise ValueError("wrong architecture or JNI owner")
            actual = registrations(data, sections(path), width)
            if actual != declared[cls]:
                raise ValueError(f"{tree} {abi} {cls} mismatch {actual ^ declared[cls]}")
            results[abi+"/"+name] = hashlib.sha256(data).hexdigest()
    hal = ET.parse(vendor/"etc/vintf/manifest/hyper-default-sec.xml").findall("hal")
    if len(hal) != 1 or (hal[0].get("format"), hal[0].findtext("name"),
                         hal[0].findtext("version"), hal[0].findtext("fqname")) != (
                             "aidl", HAL, "2", "ISehHyPer/default"):
        raise ValueError("unexpected HyPer declaration")
    hashes = {interface_hash(system/abi/(HAL+"-V2-cpp.so")) for abi in ("lib", "lib64")}
    hashes.add(interface_hash(vendor/"lib64"/(HAL+"-V2-ndk.so")))
    if len(hashes) != 1:
        raise ValueError("different HyPer hash literals")
    return dict(hyper_hash=hashes.pop(), registrations={k: sorted(v) for k, v in declared.items()},
                libraries=results)


if __name__ == "__main__":
    reports = list(trace_both(Path(sys.argv[1]).resolve(strict=True)))
    if reports[0]["hyper_hash"] != reports[1]["hyper_hash"]:
        raise SystemExit("HyPer version hash difference")
    delta = {cls: sorted(set(reports[0]["registrations"][cls]) ^
                         set(reports[1]["registrations"][cls])) for cls in CLASSES}
    print(json.dumps(dict(stock=reports[0], donor=reports[1], registration_differences=delta,
                          runtime_verified=False), indent=2))
