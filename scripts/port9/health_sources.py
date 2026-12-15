"""Review the pinned DZK6 policy loader and enumerate packaged policy sources."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile

import thermal
from thermal_names import method, ordered


def loader(text):
    hook = [line.strip() for line in method(text, "e").splitlines()
            if line.strip() and not line.strip().startswith((".", "#"))]
    if hook != ["const/4 p0, 0x0", "return-object p0"]:
        raise ValueError("alternate policy source needs review")
    ordered(method(text, "n"), "->k(Landroid/content/Context;)", "->g:Ljava/lang/String;",
            "->f(", "->e()", "if-nez", "->h:Ljava/lang/String;", "->f(", "->d(", "->m(", "->h(")
    ordered(method(text, "k"), '"ssrm_default"', "AssetManager;->list(", "List;->contains(",
            '"siop_default"', "->g:Ljava/lang/String;", '"siop_model"', "->h:Ljava/lang/String;")
    ordered(method(text, "f"), "->j(", "->b(Ljava/io/InputStream;")
    ordered(method(text, "j"), "Context;->getAssets()", "AssetManager;->open(", "Ln5/i0;->c:",
            "Ln5/a0;->a(", "AssetManager;->open(")
    ordered(method(text, "h"), "->i:Ljava/lang/String;", "->f(")


def overlay_target(manifest, temp):
    # Isolate binary XML from the APK's resource table, which old host aapt
    # cannot read for three DZI1 overlays. Never modify the input archive.
    with ZipFile(temp, "w") as out:
        out.writestr("AndroidManifest.xml", manifest)
    dump = subprocess.check_output(["aapt", "dump", "xmltree", temp, "AndroidManifest.xml"], text=True)
    targets = re.findall(r'android:targetPackage\([^)]*\)="([^"]+)"', dump)
    if len(targets) != 1:
        raise ValueError("ambiguous overlay target")
    return targets[0]


def inventory(root, temp):
    report = dict(apks=0, overlays=0, targeted=[], policy_archives=[])
    for apk in sorted(root.rglob("*.apk")):
        rel = apk.relative_to(root)
        if not apk.resolve().is_relative_to(root.resolve()):
            raise ValueError("external APK")
        with ZipFile(apk) as z:
            report["apks"] += 1
            if any("siop_" in s.lower() or "ssrm_default" in s.lower() for s in z.namelist()):
                report["policy_archives"].append(str(rel))
            if "overlay" in rel.parts:
                report["overlays"] += 1
                if overlay_target(z.read("AndroidManifest.xml"), temp) == "com.sec.android.sdhms":
                    report["targeted"].append(str(rel))
    return report


def audit(root, apk, digest):
    from health_callers import callbacks
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        raw = thermal.read(root/"m17-fixed", apk)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("health APK changed")
        source = base/"donor.apk"
        source.write_bytes(raw)
        cp = str(root/"dex-tools/usr/share/java/*")+":/usr/share/java/*"
        name = "com/sec/android/sdhms/settings/k"
        subprocess.run(["java", "-cp", cp, "org.jf.baksmali.Main", "d", "--classes",
                        "L"+name+";,Lu0/d;,Lu0/f;,Lp3/d;,Lp3/e;", "-o", tmp, source], check=True)
        loader((base/(name+".smali")).read_text())
        scans = {tree: inventory(root/tree, base/"manifest.apk") for tree in ("m14-tree", "m17-fixed")}
        for tree, scan in scans.items():
            if ((scan["apks"], scan["overlays"]) != {"m14-tree": (397, 45), "m17-fixed": (413, 57)}[tree]
                    or scan["targeted"] or scan["policy_archives"] != [apk]):
                raise ValueError("policy sources changed in "+tree)
        return dict(callbacks=callbacks(base, True), inventory=scans, alternate_document="returns null", runtime_verified=False)
