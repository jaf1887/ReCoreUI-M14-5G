"""Inspect DZK6 thermal decision paths without applying policy or running device code."""
from collections import Counter

from thermal_names import ENUM, method, ordered


def classify(document, skin):
    counts = Counter()
    for entry in document.iter("limiter"):
        name = entry.get("name")
        if name not in ("CPUFreqMax", "GPUFreqMax"):
            continue
        # DZK6 SiopExpression.d0 tests presence in this order, not attribute truthiness.
        if "value" in entry.attrib:
            kind = "value"
        elif "multistage" in entry.attrib:
            sensor = entry.get("tempType", "SKIN")
            kind = "multistage/"+sensor.replace("SKIN", skin)
        else:
            kind = "other"
        counts[name+"/"+kind] += 1
    return dict(sorted(counts.items()))


def early_guard(body):
    code = [s.strip() for s in body.splitlines() if s.strip() and not s.strip().startswith((".", "#"))]
    if code[:5] != ["iget v0, p0, Lk5/a1;->e:I", "const/16 v1, -0x378",
                    "if-eq v0, v1, :cond_68", "const/16 v1, -0x3e7",
                    "if-eq v0, v1, :cond_68"] or code[-2:] != [":cond_68", "return-void"]:
        raise ValueError("early thermal sentinel branch changed")
    ordered(body, '"HighModeDefault"', '"HighModeEarlyThermalControl"', '"EarlyThermalControl"')


def audit(folder):
    def get(name, fn):
        return method((folder/(name+".smali")).read_text(), fn)
    expr = "com/sec/android/sdhms/settings/SiopExpression"
    ordered(get(expr, "m0"), '"//siop_document/modelsettings/Skin/@type"',
            "->getNodeValue()", "SiopExpression;->p:", "Temperature;->q:", "Enum;->name()")
    ordered(get(expr, "d0"), '"value"', "->hasAttribute(", "->g0(", '"multistage"',
            "->hasAttribute(", "->e0(", "->f0(")
    ordered(get(expr, "B0"), "->hasAttribute(", "if-eqz v0, :cond_b", "->getAttribute(",
            "return-object p0", ":cond_b", "return-object p2")
    ordered(get(expr, "e0"), "new-instance v2, Lj5/d4;", '"tempType"', '"SKIN"',
            "->B0(", "->k0(", "Lj5/d4;->i0(Ljava/lang/String;)")
    ordered(get(expr, "k0"), '"SKIN"', "SiopExpression;->p:", "String;->replaceAll(")
    ordered(get("j5/d4", "i0"), "Temperature;->valueOf(", "Lj5/d4;->l:")
    ordered(get(ENUM, "p"), "->pst:I", "->shift:I", "add-int/2addr v0, p0", "return v0")
    ordered(get("j5/d4", "n"), "Lj5/z;->i:Z", "Lj5/d4;->l:", "Temperature;->p()I",
            "move-result p1", "int-to-double v5, p1", "add-double/2addr v5, v2", "Ln5/r0;->b(D)D")
    ordered(get("a1/t", "p"), "Enum;->name()", "La1/t;->q(")
    ordered((folder/"k5/z0.smali").read_text(), "Temperature;->q:", "La1/t;->p(",
            "La1/p;->a()I", "iput p1, v0, Lk5/a1;->e:I", "Lk5/a1;->a()V")
    early_guard(get("k5/a1", "a"))
    return dict(controller=controller(get("n5/r0", "b")), early_control_returns_for=[-888, -999], multistage_input="pst + shift",
                invalid_sample_safety_verified=False, runtime_verified=False)


def controller(body):
    """Check the first use of the incoming double in DZK6 r0.b(D)D."""
    import re
    instructions = [line.split("#", 1)[0].strip() for line in body.splitlines()]
    code = [line for line in instructions if line and not line.startswith((".", ":"))]
    if ".registers 17" not in instructions:
        raise ValueError("unexpected controller register layout")
    first = next((i for i, line in enumerate(code) if re.search(r"\b(p[12]|v1[56])\b", line)), None)
    if first is None or first < 1 or code[first-1:first+1] != [
            "iget-wide v4, p0, Ln5/r0;->a:D", "sub-double/2addr v4, p1"]:
        raise ValueError("unreviewed sample access")
    ordered(body, "cmp-long v4, v2, v6", "if-gtz v4, :cond_2c", "return-wide v0",
            "sub-double/2addr v4, p1", "Double;->valueOf(D)", "LinkedList;->addFirst(",
            "LinkedList;->size()", "const/4 v4, 0x3", "if-le v3, v4, :cond_57",
            "LinkedList;->removeLast()", "Ln5/r0;->i()D", "Ln5/r0;->e(J)D", "Ln5/r0;->c(J)D")
    return dict(first_sample_use="target minus input", history_limit=3,
                sentinel_check_before_subtraction=False, caller_filtering_verified=False)
