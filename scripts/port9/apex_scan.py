"""Extract selected stock APEX payloads into an analysis-only directory."""
import argparse
import hashlib
import io
import json
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

import avb_audit

NAMES = ("com.android.runtime", "com.android.vndk.v33", "com.android.art")


def member(z, name, limit=256 << 20):
    if z.namelist().count(name) != 1 or z.getinfo(name).file_size > limit:
        raise ValueError("missing, duplicate or oversized " + name)
    return z.read(name)


def payload(path):
    with zipfile.ZipFile(path) as archive:
        if "original_apex" in archive.namelist():
            with zipfile.ZipFile(io.BytesIO(member(archive, "original_apex"))) as original:
                return member(original, "apex_payload.img"), member(original, "apex_pubkey", 8192)
        return member(archive, "apex_payload.img"), member(archive, "apex_pubkey", 8192)


def verify(tool, path, pubkey):
    image = tool.ImageHandler(str(path), read_only=True)
    footer, header, descriptors, _ = tool.Avb()._parse_image(image)
    descriptors = [d for d in descriptors if not isinstance(d, tool.AvbPropertyDescriptor)]
    if not footer or header.flags or not pubkey or len(descriptors) != 1:
        raise ValueError("unexpected APEX header")
    image.seek(footer.vbmeta_offset)
    start = header.SIZE + header.authentication_data_block_size
    blob = image.read(start + header.auxiliary_data_block_size)
    offset = start + header.public_key_offset
    if (blob[offset:offset+header.public_key_size] != pubkey or
            not tool.verify_vbmeta_signature(header, blob)):
        raise ValueError("APEX public key or signature mismatch")
    descriptor = descriptors[0]
    if (not isinstance(descriptor, tool.AvbHashtreeDescriptor) or descriptor.partition_name
            or not descriptor.root_digest or not descriptor.verify("", "", {}, image, False)):
        raise ValueError("APEX tree verification failed")


def unpack(image, dest):
    dest.mkdir()
    cmd = ["debugfs", "-R", "rdump / tree", "payload.img"]
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        (work/"payload.img").write_bytes(image)
        (work/"payload.img").chmod(0o444)
        tree = work/"tree"
        tree.mkdir()
        if os.geteuid() == 0:
            import pwd
            user = pwd.getpwnam("nobody")
            os.chown(tree, user.pw_uid, user.pw_gid)
            work.chmod(0o711)
            cmd = ["setpriv", "--reuid=nobody", "--regid="+str(user.pw_gid),
                   "--clear-groups", "--no-new-privs"] + cmd
        result = subprocess.run(cmd, cwd=work, check=True, capture_output=True, text=True,
                                env={**os.environ, "LC_ALL": "C"})
        for line in result.stderr.splitlines():
            if not line.startswith("debugfs ") and "Operation not permitted while changing ownership" not in line:
                raise ValueError("debugfs: " + line)
        jar = {"com.android.permission": "permission", "com.android.wifi": "wifi",
               "com.android.bt": "bluetooth", "com.android.os.statsd": "statsd"}.get(dest.name)
        required = tree/"javalib"/("framework-"+jar+".jar") if jar else tree/"lib64"
        if (required.is_symlink() or not required.resolve().is_relative_to(tree.resolve())
                or not (required.is_file() if jar else required.is_dir())
                or not (tree/"apex_manifest.pb").is_file()):
            raise ValueError("incomplete APEX extraction")
        tree.replace(dest)


def prepare(root, output, tool, tethering=False, health=False):
    if output.exists():
        raise FileExistsError(output)
    report = {}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"apex"
        stage.mkdir()
        wanted = NAMES + (("com.android.tethering",) if tethering else ())
        if health:
            wanted += ("com.android.wifi", "com.android.os.statsd", "com.android.bt",
                       "com.android.permission")
        for name in wanted:
            names = [name]
            if name == "com.android.bt":
                names.append("com.android.btservices")
            if name in ("com.android.art", "com.android.tethering",
                        "com.android.os.statsd", "com.android.permission"):
                names.append(name.replace("com.android.", "com.google.android."))
            matches = [p for base in ("system/system", "system/system/system_ext", "system_ext")
                       for n in names for suffix in (".apex", "_compressed.apex", ".capex")
                       if (p := root/base/"apex"/(n+suffix)).is_file()
                       and p.resolve().is_relative_to(root.resolve())]
            if len(matches) != 1:
                raise ValueError("review missing or ambiguous " + name)
            image, pubkey = payload(matches[0])
            path = stage/(name+".img")
            path.write_bytes(image)
            verify(tool, path, pubkey)
            unpack(image, stage/name)
            report[name] = dict(path=str(matches[0].relative_to(root)),
                                sha256=hashlib.sha256(image).hexdigest())
        (stage/"payloads.json").write_text(json.dumps(report, indent=2))
        stage.rename(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("tree", "output", "avbtool"):
        p.add_argument(arg, type=Path)
    p.add_argument("--tethering", action="store_true")
    p.add_argument("--health", action="store_true")
    a = p.parse_args()
    prepare(a.tree, a.output, avb_audit.load(a.avbtool), a.tethering, a.health)
