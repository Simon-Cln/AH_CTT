"""Rapport de synthèse en Markdown."""

from collections import Counter

from .splits import CORROSION_LABELS

STATUSES = ["defective", "healthy", "unverified", "out_of_part"]


def _table(header: list[str], rows: list[list]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return lines + [""]


def defect_counts(annotations: dict) -> Counter:
    """Nombre de défauts par classe sur l'ensemble des jeux principaux."""
    return Counter(d["label"] for a in annotations["acquisitions"].values() for d in a["defects"])


def build_report(
    catalog: dict, annotations: dict, tiles: list[dict], split: dict, tile_params: dict
) -> str:
    acqs = [a for a in catalog["acquisitions"] if a["kind"] == "scan"]
    calib = [a for a in catalog["acquisitions"] if a["kind"] != "scan"]
    ann = annotations["acquisitions"]
    labels = sorted(defect_counts(annotations))
    folds = split["folds"]
    n_folds = split["n_folds"]

    out = ["# Rapport du socle de données", ""]

    out += ["## Vue d'ensemble", ""]
    out += _table(
        ["Élément", "Nombre"],
        [
            ["Panneaux", len(catalog["panels"])],
            ["Acquisitions (scans)", len(acqs)],
            ["Acquisitions annotées", sum(bool(ann[a["acquisition_id"]]["defects"]) for a in acqs)],
            ["Images de calibration", len(calib)],
            ["Images rattachées", sum(len(a["images"]) for a in catalog["acquisitions"])],
            ["Fichiers d'annotation", len(catalog["annotation_files"])],
            ["Défauts (jeux principaux)", sum(defect_counts(annotations).values())],
            ["Tuiles", len(tiles)],
        ],
    )

    out += ["## Défauts par classe", ""]
    total = defect_counts(annotations)
    by_type = Counter((d["label"], d["shape_type"]) for a in ann.values() for d in a["defects"])
    out += _table(
        ["Classe", "Total", "Rectangles", "Polygones", "Lignes brisées"],
        [
            [
                lab,
                total[lab],
                by_type[(lab, "rectangle")],
                by_type[(lab, "polygon")],
                by_type[(lab, "linestrip")],
            ]
            for lab in labels
        ],
    )

    out += ["## Défauts par panneau", ""]
    per_panel: dict[str, Counter] = {p["panel_id"]: Counter() for p in catalog["panels"]}
    for a in acqs:
        per_panel[a["panel_id"]].update(d["label"] for d in ann[a["acquisition_id"]]["defects"])
    out += _table(
        ["Panneau", "Lot", "Acquisitions", *labels, "Total"],
        [
            [
                pid,
                folds.get(pid, "—"),
                sum(a["panel_id"] == pid for a in acqs),
                *[c[lab] for lab in labels],
                sum(c.values()),
            ]
            for pid, c in sorted(per_panel.items())
        ],
    )

    out += ["## Par lot", "", f"Découpage `{split['split_id']}`, {n_folds} lots.", ""]
    status_fold = Counter((folds.get(t["panel_id"]), t["status"]) for t in tiles)
    corrosion_fold = Counter()
    defects_fold = Counter()
    for a in acqs:
        k = folds.get(a["panel_id"])
        for d in ann[a["acquisition_id"]]["defects"]:
            defects_fold[k] += 1
            corrosion_fold[k] += d["label"] in CORROSION_LABELS
    out += _table(
        ["Lot", "Panneaux", "Défauts", "dont corrosion", *[f"Tuiles {s}" for s in STATUSES]],
        [
            [
                k,
                ", ".join(sorted(p for p, f in folds.items() if f == k)),
                defects_fold[k],
                corrosion_fold[k],
                *[status_fold[(k, s)] for s in STATUSES],
            ]
            for k in range(n_folds)
        ],
    )
    out += [f"- Avertissement : {w}" for w in split["warnings"]]
    if split["warnings"]:
        out.append("")

    out += ["## Tuiles par statut", ""]
    status = Counter(t["status"] for t in tiles)
    out += _table(["Statut", "Tuiles"], [[s, status[s]] for s in STATUSES])
    out += [
        "`unverified` : acquisition non annotée ou à l'annotation incomplète possible ; "
        "ces tuiles ne sont pas tenues pour saines.",
        "",
    ]

    out += ["## Acquisitions", ""]
    rows = []
    for a in acqs:
        info = ann[a["acquisition_id"]]
        rows.append(
            [
                a["acquisition_id"],
                f"`{a['reference']}`",
                f"{a['width']} x {a['height']}",
                len(a["images"]),
                len(info["defects"]),
                ", ".join(a["flags"] + info["flags"]) or "—",
            ]
        )
    out += _table(
        ["Acquisition", "Référence", "Dimensions", "Images", "Défauts", "Signalements"], rows
    )

    out += ["## Fichiers écartés", ""]
    discarded = catalog["discarded"] + annotations["discarded"]
    if discarded:
        out += _table(
            ["Fichier", "Raison"],
            [[f"`{d['path']}`", d["reason"]] for d in sorted(discarded, key=lambda d: d["path"])],
        )
    else:
        out += ["Aucun.", ""]

    out += ["## Paramètres", ""]
    params = {**catalog["params"], **tile_params, "n_folds": n_folds}
    out += _table(["Paramètre", "Valeur"], [[k, v] for k, v in sorted(params.items())])
    return "\n".join(out)
