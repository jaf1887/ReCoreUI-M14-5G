"""Read-only binary F / DZK6 device health compatibility gate."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import thermal
import thermal_limits
import thermal_names
import health_callers
import health_sources
import siop_controls

HERE = Path(__file__).resolve().parent
APK = "system/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk"
SELECTOR = "SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME"
INPUTS = {
    "m14-tree": ("siop_m14x_s5e8535", "f964713577cfdea11788c886fb084ae0cac9b311709bf6af305cf6915be4bd80"),
    "m17-fixed": ("siop_a17x_s5e8535", "6fd69d5722eedf0e6ddf0bb2ecfbd21afe229ca8e1e59ce85e12d08fec4d587b"),
}
NAMES = ("siop_default", "siop_model", "ssrm_default")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def decode_asset(data, selector):
    # Reproduce the DZK6 loader in memory. Never modify or publish the resources.
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.padding import PKCS7
    if len(data) < 32 or len(data) % 16:
        raise ValueError("truncated policy")
    dec = Cipher(algorithms.AES(hashlib.sha256(selector.encode()).digest()),
                 modes.CBC(data[:16])).decryptor()
    unpad = PKCS7(128).unpadder()
    return unpad.update(dec.update(data[16:]) + dec.finalize()) + unpad.finalize()


def canonical(element):
    return (element.tag, sorted(element.attrib.items()), (element.text or "").strip(),
            [canonical(child) for child in element])


def fingerprint(element):
    return sha(json.dumps(canonical(element), separators=(",", ":")).encode())


def summarize(raw):
    if (b"\0" in raw or b"<!ENTITY" in raw.upper()
            or re.search(rb"<!DOCTYPE\s+[^>\[]+\s+(PUBLIC|SYSTEM)\b", raw, re.I)):
        raise ValueError("external DTD or entity")
    doc = ET.fromstring(raw)
    if doc.tag != "siop_document" or len(doc.findall("components")) != 1:
        raise ValueError("unexpected policy layout")
    components = []
    for item in doc.find("components"):
        if item.tag != "component" or not item.get("name") or not item.get("tempType"):
            raise ValueError("unrecognized thermal component")
        components.append(dict(name=item.get("name"), region=item.get("region"),
                               sensor=item.get("tempType"), fingerprint=fingerprint(item),
                               limiters=[c.get("name") for c in item]))
    if not components:
        raise ValueError("empty components")
    return dict(sha256=sha(raw), skin=next((x.get("type") for x in doc.findall("modelsettings/Skin")), None),
                light_sensor=next((x.get("type") for x in doc.findall("modelsettings/sensors/LTB_SENSOR")), None),
                components=components, scenario_count=len(doc.findall("scenarios/*")),
                sections=[(x.tag, fingerprint(x)) for x in doc])


def policies(root, tree, documents=None):
    selector, digest = INPUTS[tree]
    feature = ET.fromstring(thermal.read(root/tree, "system/system/etc/floating_feature.xml"))
    if [x.text for x in feature.iter(SELECTOR)] != [selector]:
        raise ValueError("unexpected selector")
    apk = thermal.read(root/tree, APK)
    if sha(apk) != digest:
        raise ValueError("unreviewed health APK")
    result = {}
    with ZipFile(io.BytesIO(apk)) as z:
        for name in NAMES:
            path = "assets/" + name if tree == "m17-fixed" else (
                "res/raw/" + (selector if name == "siop_model" else name) + ".xml")
            if z.namelist().count(path) != 1 or z.getinfo(path).file_size > 1048576:
                raise ValueError("unexpected asset " + path)
            raw = z.read(path)
            if tree == "m17-fixed":
                raw = decode_asset(raw, selector)
            result[name] = summarize(raw)
            if documents is not None:
                documents[name] = ET.fromstring(raw)
    return result


def selector_trial(root):
    apk = thermal.read(root/"m17-fixed", APK)
    if sha(apk) != INPUTS["m17-fixed"][1]:
        raise ValueError("unreviewed health APK")
    result = {}
    with ZipFile(io.BytesIO(apk)) as archive:
        for name in NAMES:
            raw = archive.read("assets/"+name)
            # Positive control must parse before interpreting the cross-device result.
            summarize(decode_asset(raw, INPUTS["m17-fixed"][0]))
            try:
                ET.fromstring(decode_asset(raw, INPUTS["m14-tree"][0]))
            except (ValueError, ET.ParseError):
                result[name] = False
            else:
                raise ValueError("unexpected readable policy under M14 selector")
    return result


def classpath(root, tree):
    system = root/tree/"system/system"
    cp = thermal.read(system, "etc/classpaths/bootclasspath.pb")
    names = sorted(set(re.findall(rb"/system/framework/([\w.-]+\.jar)", cp)))
    if b"framework.jar" not in names:
        raise ValueError("missing framework")
    jars = [system/"framework"/n.decode("ascii") for n in names]
    apex = root/("verified-health-f" if tree == "m14-tree" else "verified-health")
    jars += [apex/"com.android.art/javalib"/(n+".jar")
             for n in ("core-oj", "core-libart", "apache-xml", "okhttp", "bouncycastle")]
    for module, suffixes in {"wifi": ["wifi"], "bt": ["bluetooth"],
                             "os.statsd": ["statsd"], "permission": ["permission", "permission-s"],
                             "tethering": ["connectivity", "connectivity-b", "connectivity-t",
                                           "tethering"]}.items():
        jars += [apex/("com.android."+module)/"javalib"/("framework-"+s+".jar") for s in suffixes]
    if any(not f.is_file() or not f.resolve().is_relative_to(root) for f in jars):
        raise ValueError("incomplete or external framework classpath")
    return jars


def dex(root):
    libs = "/usr/share/java/dexlib2.jar:/usr/share/java/guava.jar"
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["javac", "-cp", libs, "-d", tmp, HERE/"DexContract.java"], check=True)
        for label, tree, framework in (("stock14", "m14-tree", "m14-tree"),
                                        ("m14-tree", "m14-tree", "m17-fixed"),
                                        ("m17-fixed", "m17-fixed", "m17-fixed")):
            jars = classpath(root, framework)
            proc = subprocess.run(["java", "-cp", tmp+":"+libs, "DexContract", "--parent-first",
                                   root/tree/APK, *jars], text=True, stdout=subprocess.PIPE)
            result[label] = parse_dex(proc.returncode, proc.stdout)
    return result


def parse_dex(code, text):
    lines = text.splitlines()
    if len(lines) < 2 or not re.fullmatch(r"shadowed=\d+", lines[0]) or not re.fullmatch(
            r"app_classes=\d+ types=\d+ members=\d+ unresolved=\d+", lines[1]):
        raise ValueError("DEX audit did not complete")
    numbers = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", " ".join(lines[:2]))}
    if (not numbers["members"] or numbers["unresolved"] != len(lines)-2
            or code != int(bool(numbers["unresolved"]))):
        raise ValueError("inconsistent DEX audit")
    return dict(**numbers, missing=lines[2:])


def compare(stock, donor):
    differences = []
    for name in NAMES:
        a, b = stock[name], donor[name]
        if a["sha256"] != b["sha256"]:
            differences.append(name)
    return differences


def matching_components(target_model, donor):
    return {name: [c["name"] for c in target_model["components"] if c in doc["components"]]
            for name, doc in donor.items()}


def run(root):
    baseline = json.loads((HERE/"m14-f-thermal.json").read_text())
    if thermal.audit(root/"m14-tree") != baseline:
        raise ValueError("target thermal baseline changed")
    documents = {n: {} for n in INPUTS}
    data = {n: policies(root, n, documents[n]) for n in INPUTS}
    controls = siop_controls.review(documents)
    controls_changed = siop_controls.requires_review(controls)
    sources = health_sources.audit(root, APK, INPUTS["m17-fixed"][1])
    maps = {"m14-tree": baseline["mercury"], "m17-fixed": thermal.mercury(root/"m17-fixed", donor=True)}
    # Per-document counts only. Runtime merge and scenario activation remain unknown.
    sources["model_limits_under_dzk6_parser"] = {
        tree: thermal_limits.classify(documents[tree]["siop_model"], data[tree]["siop_model"]["skin"])
        for tree in INPUTS}
    routing = thermal_names.compare(root, APK, INPUTS, maps)
    checks = dex(root)
    differences = compare(data["m14-tree"], data["m17-fixed"])
    failures = {n: checks[n]["missing"] for n in checks if checks[n]["missing"]}
    callers = health_callers.audit(root, APK, INPUTS["m14-tree"][1], checks["m14-tree"]["missing"])
    return dict(m17_assets_parse_with_m14_selector=selector_trial(root), policies=data, dex=checks, changed_documents=differences, mercury=maps, lrp2=routing,
                stock_callers=callers, component_review=controls, policy_sources=sources,
                new_missing=sorted(set(checks["m14-tree"]["missing"]) - set(checks["stock14"]["missing"])),
                matching_target_components=matching_components(
                    data["m14-tree"]["siop_model"], data["m17-fixed"]),
                retained_target_blocked=bool(checks["m14-tree"]["missing"]),
                donor_blocked=bool(controls_changed or differences or checks["m17-fixed"]["missing"]),
                review_required=bool(controls_changed or differences or failures), physical_validation=False)


if __name__ == "__main__":
    report = run(Path(sys.argv[1]).resolve())
    print(json.dumps(report, indent=2))
    if report["review_required"]:
        sys.exit(2)
