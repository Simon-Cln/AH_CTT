"""Rapport lisible d'un résultat d'évaluation.

Vocabulaire : une tuile « sans annotation » n'a aucun défaut annoté. L'annotation ne couvrant
que les plus gros défauts, une telle tuile signalée par le détecteur n'est ni une erreur avérée
ni un défaut avéré : le rapport parle de « tuiles sans annotation signalées ».
"""

import json

from .evaluation import ALL

RATE = "Tuiles sans annotation signalées"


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
    group = result["protocol"]["main_group"]
    classes = {c["group"]: c for c in result["classes"]}
    chosen = classes[group]
    what = "tous types confondus" if group == ALL else f"groupe {group}"
    out = [f"# Évaluation : {decl['method']}", ""]
    out += [
        f"Découpage `{split['split_id']}` ({split['n_folds']} lots, par panneau entier). "
        f"Code `{decl['code_version']}`, graine {decl['seed']}.",
        "",
    ]

    out += [f"## Mesure principale : défauts retrouvés, {what}", ""]
    out += _table(
        [
            RATE,
            "Défauts retrouvés",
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
    out += [
        "Lecture : en acceptant que le détecteur signale telle part des tuiles sans défaut "
        "annoté, il retrouve telle part des défauts connus. Le seuil est déterminé scan par "
        "scan, sur les tuiles sans annotation du scan évalué. Les défauts sont comptés par "
        "acquisition. « Écartés » : défauts dont le scan n'a pas assez de tuiles sans annotation "
        "pour être mesuré.",
        "",
        "Une tuile sans annotation signalée n'est pas forcément une erreur : l'annotation ne "
        "couvre que les plus gros défauts visibles, et personne n'a certifié le reste. Ce taux "
        "mesure la part de surface à regarder, pas un taux d'erreur.",
        "",
    ]

    out += ["## Au bon endroit ? Mesure par tuile et mesure localisée", ""]
    local = result.get("localized")
    if local:
        by_rate = {m["fa_rate"]: m for m in local["main"]}
        out += _table(
            [RATE, "Par tuile", "Localisée", "Localisée : moyenne ± écart entre lots"],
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
            "Par tuile : le défaut est retrouvé si une tuile qui le touche est signalée. "
            "Localisée : il faut qu'une réaction du détecteur tombe sur le défaut, à "
            f"{local['tolerance']:g} px près. Les deux mesures sont lues à la même part de tuiles "
            f"sans annotation signalées. {local['n_points']} réactions prises en compte, "
            f"{local['n_ignored']} ignorées.",
            "",
        ]
    else:
        out += ["Mesure localisée non demandée (aucune liste de réactions fournie).", ""]

    if result["warnings"]:
        out += ["## Avertissements", ""]
        out += [f"- {w}" for w in result["warnings"]] + [""]

    out += ["## Par lot", ""]
    rows = []
    for f in result["folds"]:
        points = {p["fa_rate"]: p for p in f["operating_points"]}
        for rate in fa_rates:
            p = points[rate]
            b = next(
                (x for x in chosen["by_fold"] if x["fold"] == f["fold"] and x["fa_rate"] == rate),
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
            "Part demandée",
            "Défauts retrouvés",
            "Part",
            "Tuiles sans annotation",
            "dont signalées (part atteinte)",
        ],
        rows,
    )

    out += ["## Par scan", ""]
    out += _table(
        [
            "Scan",
            "Lot",
            "Tuiles sans annotation",
            "Défauts",
            *[f"Retrouvés à {_pct(r)}" for r in fa_rates],
            "Séparation",
        ],
        [
            [
                sc["acquisition_id"],
                sc["fold"],
                sc["n_healthy"],
                sc["n_defects"].get(group, 0),
                *(
                    sc["found"].get(group, ["—"] * len(fa_rates))
                    if sc["measurable"]
                    else ["non mesurable"] * len(fa_rates)
                ),
                "—" if sc["auroc"].get(group) is None else f"{sc['auroc'][group]:.3f}",
            ]
            for sc in result["scans"]
            if sc["n_healthy"] or sc["n_defects"].get(ALL, 0)
        ],
    )

    out += ["## Défauts écartés de la mesure", ""]
    if result["excluded"]["scans"]:
        out += _table(
            ["Scan", "Tuiles sans annotation", "Défauts écartés"],
            [
                [e["acquisition_id"], e["n_healthy"], e["n_defects"]]
                for e in result["excluded"]["scans"]
            ],
        )
        detail = ", ".join(
            f"{n} {g}" for g, n in result["excluded"]["n_defects"].items() if n and g != ALL
        )
        out += [
            f"Par type : {detail}. Sans tuile sans annotation sur le même scan, il n'existe pas "
            "de seuil légitime.",
            "",
        ]
    else:
        out += ["Aucun.", ""]

    if chosen["by_panel"]:
        out += ["## Par panneau", ""]
        out += _table(
            ["Panneau", "Lot", "Part demandée", "Défauts retrouvés", "Part"],
            [
                [
                    b["panel_id"],
                    b["fold"],
                    _pct(b["fa_rate"]),
                    f"{b['found']} / {b['n_defects']}",
                    _pct(b["recall"]),
                ]
                for b in chosen["by_panel"]
            ],
        )

    out += ["## Détail par type de défaut", ""]
    rows = []
    for c in result["classes"]:
        if c["group"] == ALL:
            continue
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
    out += _table(["Type", "Part demandée", "Retrouvés", "Part", "Panneaux", "Remarque"], rows)

    out += ["## Courbe : défauts retrouvés selon la part de tuiles signalées", ""]
    out += _table(
        [RATE, "Défauts retrouvés", "Part (total)", "Moyenne ± écart entre lots"],
        [
            [
                _pct(r["fa_rate"]),
                f"{r['found']} / {chosen['n_defects']}",
                _pct(r["recall"]),
                _spread(r["mean"], r["std"]),
            ]
            for r in chosen["by_rate"]
        ],
    )

    out += ["## Séparation globale par lot (aire sous la courbe ROC, tuiles)", ""]
    groups = [c["group"] for c in result["classes"]]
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
