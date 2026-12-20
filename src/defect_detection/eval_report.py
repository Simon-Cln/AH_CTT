"""Rapport lisible d'un résultat d'évaluation."""

import json

from .evaluation import ALL


def _pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f} %"


def _table(header: list[str], rows: list[list]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return lines + [""]


def _spread(mean, std) -> str:
    if mean is None:
        return "—"
    return _pct(mean) if std is None else f"{_pct(mean)} ± {100 * std:.1f}"


def build_eval_report(result: dict) -> str:
    decl = result["declaration"]
    split = result["split"]
    fa_rates = result["protocol"]["fa_rates"]
    classes = {c["group"]: c for c in result["classes"]}
    out = [f"# Évaluation : {decl['method']}", ""]
    out += [
        f"Découpage `{split['split_id']}` ({split['n_folds']} lots, par panneau entier). "
        f"Code `{decl['code_version']}`, graine {decl['seed']}.",
        "",
    ]

    out += ["## Mesure principale : défauts de corrosion retrouvés", ""]
    if result["main"]:
        out += _table(
            [
                "Taux de fausses alarmes",
                "Retrouvés",
                "Part (total)",
                "Moyenne ± écart entre lots",
                "Lots",
                "Panneaux",
            ],
            [
                [
                    _pct(m["fa_rate"]),
                    f"{m['found']} / {m['n_defects']}",
                    _pct(m["recall"]),
                    _spread(m["mean"], m["std"]),
                    m["n_folds"],
                    m["n_panels"],
                ]
                for m in result["main"]
            ],
        )
    else:
        out += ["Aucun défaut de corrosion à évaluer.", ""]
    out += [
        "Chaque chiffre est un point de la courbe du lot : le seuil est déterminé sur les tuiles "
        "saines du lot évalué, pas fixé à l'avance. Les défauts sont comptés par acquisition.",
        "",
    ]

    if result["warnings"]:
        out += ["## Avertissements", ""]
        out += [f"- {w}" for w in result["warnings"]] + [""]

    out += ["## Par lot", ""]
    corrosion = classes.get("corrosion")
    rows = []
    for f in result["folds"]:
        points = {p["fa_rate"]: p for p in f["operating_points"]}
        for rate in fa_rates:
            p = points[rate]
            b = next(
                (
                    x
                    for x in (corrosion["by_fold"] if corrosion else [])
                    if x["fold"] == f["fold"] and x["fa_rate"] == rate
                ),
                None,
            )
            rows.append(
                [
                    f["fold"],
                    ", ".join(f["panels"]),
                    _pct(rate),
                    f"{b['found']} / {b['n_defects']}" if b else "—",
                    _pct(b["recall"]) if b else "—",
                    f["n_healthy"],
                    f"{p['false_alarms']} ({_pct(p['fa_achieved'])})",
                    f"{p['unverified_alarms']} / {f['n_unverified_scored']}",
                ]
            )
    out += _table(
        [
            "Lot",
            "Panneaux",
            "Taux demandé",
            "Corrosion retrouvée",
            "Part",
            "Tuiles saines",
            "Fausses alarmes (taux atteint)",
            "Alarmes sur tuiles non vérifiées",
        ],
        rows,
    )

    if corrosion and corrosion["by_panel"]:
        out += ["## Corrosion par panneau", ""]
        out += _table(
            ["Panneau", "Lot", "Taux demandé", "Retrouvés", "Part"],
            [
                [
                    b["panel_id"],
                    b["fold"],
                    _pct(b["fa_rate"]),
                    f"{b['found']} / {b['n_defects']}",
                    _pct(b["recall"]),
                ]
                for b in corrosion["by_panel"]
            ],
        )

    out += ["## Toutes les classes", ""]
    rows = []
    for c in result["classes"]:
        for r in c["by_rate"]:
            if r["fa_rate"] in fa_rates:
                rows.append(
                    [
                        c["group"],
                        _pct(r["fa_rate"]),
                        f"{r['found']} / {c['n_defects']}",
                        _pct(r["recall"]),
                        c["n_panels"],
                        "effectif faible, non concluant" if c["low_count"] else "",
                    ]
                )
    out += _table(["Classe", "Taux demandé", "Retrouvés", "Part", "Panneaux", "Remarque"], rows)

    out += ["## Courbe : corrosion retrouvée selon le taux de fausses alarmes", ""]
    if corrosion:
        out += _table(
            ["Taux de fausses alarmes", "Retrouvés", "Part (total)", "Moyenne ± écart entre lots"],
            [
                [
                    _pct(r["fa_rate"]),
                    f"{r['found']} / {corrosion['n_defects']}",
                    _pct(r["recall"]),
                    _spread(r["mean"], r["std"]),
                ]
                for r in corrosion["by_rate"]
            ],
        )

    out += ["## Séparation globale par lot (aire sous la courbe ROC, tuiles)", ""]
    groups = [c["group"] for c in result["classes"]] + [ALL]
    out += _table(
        ["Lot", *groups],
        [
            [f["fold"], *["—" if f["auroc"][g] is None else f"{f['auroc'][g]:.3f}" for g in groups]]
            for f in result["folds"]
        ],
    )
    out += ["0,5 = aucun pouvoir de discrimination ; 1 = séparation parfaite.", ""]

    out += ["## Déclaration du détecteur", "", "```json"]
    out += [json.dumps(decl, indent=2, sort_keys=True, ensure_ascii=False), "```", ""]
    out += ["## Conventions du protocole", ""]
    out += [f"- {c}" for c in result["protocol"]["conventions"]]
    return "\n".join(out) + "\n"
