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
                "Écartés",
            ],
            [
                [
                    _pct(m["fa_rate"]),
                    f"{m['found']} / {m['n_defects']}",
                    _pct(m["recall"]),
                    _spread(m["mean"], m["std"]),
                    m["n_folds"],
                    m["n_panels"],
                    m["n_excluded"],
                ]
                for m in result["main"]
            ],
        )
    else:
        out += ["Aucun défaut de corrosion à évaluer.", ""]
    out += [
        "Chaque chiffre est un point de la courbe : le seuil est déterminé scan par scan, sur les "
        "tuiles saines du scan évalué, pas fixé à l'avance. Les défauts sont comptés par "
        "acquisition. « Écartés » : défauts de corrosion dont le scan n'a pas assez de tuiles "
        "saines pour être mesuré.",
        "",
        "Une « fausse alarme » est une alarme sur une tuile sans défaut annoté. L'annotation ne "
        "couvre que les plus gros défauts visibles : une partie de ces alarmes tombe sur de vrais "
        "défauts non annotés, et le taux de fausses alarmes est donc un majorant.",
        "",
    ]

    out += ["## Au bon endroit ? Mesure par tuile et mesure localisée", ""]
    local = result.get("localized")
    if local:
        by_rate = {m["fa_rate"]: m for m in local["main"]}
        out += _table(
            [
                "Taux de fausses alarmes",
                "Par tuile",
                "Localisée",
                "Localisée : moyenne ± écart entre lots",
            ],
            [
                [
                    _pct(m["fa_rate"]),
                    f"{m['found']} / {m['n_defects']} ({_pct(m['recall'])})",
                    f"{by_rate[m['fa_rate']]['found']} / {m['n_defects']} "
                    f"({_pct(by_rate[m['fa_rate']]['recall'])})",
                    _spread(by_rate[m["fa_rate"]]["mean"], by_rate[m["fa_rate"]]["std"]),
                ]
                for m in result["main"]
            ],
        )
        out += [
            "Par tuile : le défaut est retrouvé si une tuile qui le touche est en alarme. "
            "Localisée : il faut qu'une réaction du détecteur tombe sur le défaut, à "
            f"{local['tolerance']:g} px près. Les deux mesures sont lues au même taux de fausses "
            f"alarmes. {local['n_points']} réactions prises en compte, {local['n_ignored']} "
            "ignorées. Les défauts annotés par un rectangle large sont plus faciles à toucher.",
            "",
        ]
    else:
        out += ["Mesure localisée non demandée (aucune liste de réactions fournie).", ""]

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
        ],
        rows,
    )

    out += ["## Par scan", ""]
    out += _table(
        [
            "Scan",
            "Lot",
            "Tuiles saines",
            "Défauts de corrosion",
            *[f"Retrouvés à {_pct(r)}" for r in fa_rates],
            "Séparation (corrosion)",
        ],
        [
            [
                sc["acquisition_id"],
                sc["fold"],
                sc["n_healthy"],
                sc["n_defects"].get("corrosion", 0),
                *(
                    sc["found"].get("corrosion", ["—"] * len(fa_rates))
                    if sc["measurable"]
                    else ["non mesurable"] * len(fa_rates)
                ),
                "—" if sc["auroc"].get("corrosion") is None else f"{sc['auroc']['corrosion']:.3f}",
            ]
            for sc in result["scans"]
            if sc["n_healthy"] or sum(sc["n_defects"].values())
        ],
    )

    out += ["## Défauts écartés de la mesure", ""]
    if result["excluded"]["scans"]:
        out += _table(
            ["Scan", "Tuiles saines", "Défauts écartés"],
            [
                [e["acquisition_id"], e["n_healthy"], e["n_defects"]]
                for e in result["excluded"]["scans"]
            ],
        )
        out += [
            "Par classe : "
            + ", ".join(f"{n} {g}" for g, n in result["excluded"]["n_defects"].items() if n)
            + ". Sans tuile saine du même scan, il n'existe pas de seuil légitime.",
            "",
        ]
    else:
        out += ["Aucun.", ""]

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
