"""Geographic indexing for the atlas. One region at most per PDF, with evidence."""

# Curated subject locations keyed by NARA record ID. Do not use the sender of a
# diplomatic cable as the location of its subject. Keep the source in the export.
SUBJECTS = {
    "499915942": ("Puerto Rico", "Title · Puerto Rico"),
    "499915950": ("United States", "Title · Pensacola"),
    "499915952": ("United States", "Title · Western United States"),
    "596347903": ("Canada", "PDF p. 1 · reports in Canada"),
    "596347907": ("Mexico", "Title · General Terán, Nuevo León"),
    "596347909": ("Angola", "Title · Angola"),
    "596347911": ("Antarctica", "Title · Antarctica"),
    "596347913": ("Tunisia", "Title · Tunisian Firefall"),
    "596347921": ("United States", "Title · Roswell, New Mexico"),
    "596347929": ("Iran", "Title · Iran"),
    "596347935": ("Cuba", "Title · Guantánamo Bay (GTMO)"),
    "596347939": ("United States", "Title · Roswell"),
    "596347947": ("Iran", "PDF p. 4 · Tehran, Iran"),
    "596347957": ("Iran", "Title · Iran"),
    "608863152": ("Argentina", "Title · Argentina"),
    "608863154": ("Argentina", "Title · Resistencia"),
    "608863156": ("Afghanistan", "Title · Afghanistan"),
    "608863158": ("Kuwait", "Title · Kuwait"),
    "608863160": ("Togo", "PDF p. 1 · reports to Lomé airport"),
    "651228902": ("Papua New Guinea", "Title · Papua New Guinea"),
    "651228911": ("Kazakhstan", "PDF p. 2 · over Kazakhstan"),
    "651326428": ("Georgia", "Title · Georgia, Moscow cable"),
    "651326430": ("Turkmenistan", "Title · Turkmenistan"),
    "651326432": ("Mexico", "Title · Mexico"),
    "653426328": ("United States", "Title · Anoka Police Department"),
    "653457957": ("United States", "Title · Anoka Police Department"),
    "653523962": ("United States", "Title · Anoka Police Department"),
    "653628628": ("United States", "Title · Rolling Meadows, Illinois"),
    "653628634": ("United States", "Title · Rolling Meadows, Illinois"),
    "653628630": ("United States", "PDF p. 1 · Rolling Meadows, Illinois"),
    "659965374": ("United States", "Title · Florida"),
    "659965402": ("Japan", "Title · Japan"),
    "659965412": ("United States", "Title · Alaska"),
}

ISLANDS = {
    "Bahamas": "Bahamas",
    "Puerto Rico": "Puerto Rico",
    "Grand Turk Island": "Turks and Caicos Islands",
    "Turks and Caicos Islands": "Turks and Caicos Islands",
}


def location(doc, report):
    if doc["agency"] != "FAA":
        return SUBJECTS.get(doc["naid"], ("", "No curated subject location"))
    area = report["reported_area"] or ""
    region = (
        "United States" if report["state"] else ISLANDS.get(area.split(", ")[-1], "")
    )
    # Keep the catalog string visible, but don't silently resolve a conflicting label.
    if area == "Cockburn Town, Bahamas":
        return "", "Conflicting area · " + area
    return region, "FAA area · " + (area or "Missing")


def indexed_documents(docs, reports):
    by_id = {r["naid"]: r for r in reports}
    result = []
    for doc in docs:
        region, evidence = location(doc, by_id.get(doc["naid"]))
        result.append(dict(doc, region=region, evidence=evidence))
    return result
