"""Static INS component comparison for the two reviewed Samsung policy layouts."""


def selected(doc, regions, section):
    choices = {}
    seen = set()
    for item in doc.find(section):
        if item.tag != section[:-1]:
            raise ValueError("unsupported policy group")
        name = item.attrib["name"]
        region = item.get("region", "").upper()
        if (name, region) in seen:
            raise ValueError("duplicate regional component")
        seen.add((name, region))
        if region in regions or (not region and name not in choices):
            choices[name] = item
    return choices


def controls(documents, fallback=False, regions=("INS", "IN", "INDIA"), section="components"):
    # SiopExpression J0 (DZI1) / N (DZK6) merge by resolved component sensor.
    # Limit this model to the flat, named limiters in the pinned builds.
    components = {}
    metadata = {}
    skin = "SKIN"
    sources = ("ssrm_default",) if fallback else ("siop_default", "siop_model")
    for source in sources:
        doc = documents[source]
        node = doc.find("modelsettings/Skin")
        if node is not None:
            skin = node.attrib["type"]
        for name, component in selected(doc, regions, section).items():
            sensor = component.attrib["tempType"].replace("SKIN", skin)
            if name not in components or components[name][0].replace("SKIN", skin) != sensor:
                components[name] = (sensor, {})
            entries = components[name][1]
            if section == "scenarios":
                metadata[name] = {"scenario."+k: component.get(k, default)
                                  for k, default in (("priority", "-1"), ("version", "0"))}
            seen = set()
            for child in component:
                key = child.get("name")
                if (not key or key in seen or child.tag != "limiter" or len(child)
                        or child.get("delete") or child.get("region") or not child.get("temp")):
                    raise ValueError("unsupported or ambiguous limiter")
                seen.add(key)
                attrs = dict(child.attrib)
                entries[key] = (source, attrs)
    result = {}
    for name, (sensor, entries) in components.items():
        for key, (source, attrs) in entries.items():
            attrs.update(metadata.get(name, {}))
            result[name+"/"+key] = dict(source=source, component_sensor=sensor.replace("SKIN", skin),
                                        explicit_sensor=attrs.get("tempType", "").replace("SKIN", skin),
                                        attrs=attrs)
    if not result:
        raise ValueError("empty SIOP controls")
    return result


def delta(target, candidate):
    changed, equal = {}, []
    for key in sorted(target.keys() & candidate.keys()):
        a, b = target[key], candidate[key]
        fields = sorted(k for k in a["attrs"].keys() | b["attrs"].keys()
                        if a["attrs"].get(k) != b["attrs"].get(k))
        sensors = {k: [a[k], b[k]] for k in ("component_sensor", "explicit_sensor") if a[k] != b[k]}
        if sensors or fields:
            changed[key] = dict(sensors=sensors, attributes=fields, sources=[a["source"], b["source"]])
        else:
            equal.append(key)
    return dict(missing=sorted(target.keys()-candidate.keys()), added=sorted(candidate.keys()-target.keys()),
                changed=changed, identical=equal)


def overheat(documents):
    result = {}
    for source in ("siop_default", "siop_model"):
        seen = set()
        for rule in documents[source].findall("overheatcontrol/complex/*"):
            if rule.tag in seen or not rule.get("formula") or not rule.get("temp"):
                raise ValueError("ambiguous overheat formula")
            seen.add(rule.tag)
            result[rule.tag] = dict(source=source, component_sensor=rule.attrib["formula"],
                                    explicit_sensor="", attrs=dict(rule.attrib))
    if not result:
        raise ValueError("missing overheat rules")
    return result


def review(docs):
    stock, donor = docs["m14-tree"], docs["m17-fixed"]
    target = controls(stock)
    return dict(region_assumption="INS", runtime_verified=False,
                scope="Static declarations. Scenario activation and HAL behavior excluded. Overheat formulas use literal names.",
                ordinary=delta(target, controls(donor)),
                scenarios=delta(controls(stock, section="scenarios"), controls(donor, section="scenarios")),
                overheat=delta(overheat(stock), overheat(donor)),
                donor_fallback_vs_target=delta(target, controls(donor, True)),
                fallback_pair=delta(controls(stock, True), controls(donor, True)))


def requires_review(report):
    return any(report[group][field] for group in ("ordinary", "scenarios", "overheat", "fallback_pair")
               for field in ("missing", "changed", "added"))
