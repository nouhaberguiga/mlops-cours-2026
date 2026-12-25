"""Étape 5.2 — explications locales des décisions de crédit."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
import yaml
from scipy.special import logit

from governance.explain import REPORTS, explain, output_space
from governance.fairness_analysis import load_champion
from src.dataset_config import load_config
from src.train import TEST_CSV, TRAIN_CSV

N_REASONS = 3


def pick_cases(proba: np.ndarray, threshold: float) -> dict[str, int]:
    """Sélectionne trois demandes représentatives."""
    refused = np.flatnonzero(proba >= threshold)
    accepted = np.flatnonzero(proba < threshold)

    cases = {}

    if len(refused):
        cases["refus_net"] = int(refused[np.argmax(proba[refused])])

    if len(accepted):
        cases["acceptation_nette"] = int(
            accepted[np.argmin(proba[accepted])]
        )

    cases["cas_limite"] = int(np.argmin(np.abs(proba - threshold)))
    return cases


def reasons(cfg, contrib: shap.Explanation):
    """Identifie les variables poussant vers le refus ou l'accord."""
    order = np.argsort(contrib.values)
    sensitive = {s.column for s in cfg.sensitive}

    def phrase(i):
        name = contrib.feature_names[i]
        value = contrib.data[i]

        if isinstance(value, float) and value.is_integer():
            value = int(value)

        flag = " [attribut sensible]" if name in sensitive else ""
        return f"{name} = {value} ({contrib.values[i]:+.2f}){flag}"

    against = [
        phrase(i)
        for i in order[::-1][:N_REASONS]
        if contrib.values[i] > 0
    ]

    favour = [
        phrase(i)
        for i in order[:N_REASONS]
        if contrib.values[i] < 0
    ]

    return against, favour


def counterfactual_flips(cfg, model, X_train, row, threshold):
    """Teste si modifier un seul attribut sensible inverse la décision."""
    refused = model.predict_proba(row)[0, 1] >= threshold
    flips = []

    for attr in cfg.sensitive:
        train_groups = attr.groups(X_train)
        own = attr.groups(row).iloc[0]

        for group in sorted(set(train_groups) - {own}):
            values = X_train.loc[
                train_groups == group, attr.column
            ]

            if attr.bins:
                alternative = values.median()
            else:
                alternative = values.iloc[0]

            alt = row.assign(**{attr.column: alternative})

            if (model.predict_proba(alt)[0, 1] >= threshold) != refused:
                flips.append(f"{attr.column} -> {group}")

    return flips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--id",
        type=int,
        help="Identifiant d'une demande du jeu de test",
    )
    args = parser.parse_args()

    plt.switch_backend("agg")

    cfg = load_config()

    id_col = yaml.safe_load(
        Path("params.yaml").read_text(encoding="utf-8")
    )["prepare"]["id_column"]

    model, threshold, version = load_champion()

    X_train, _ = cfg.read_xy(TRAIN_CSV)
    X_test, _ = cfg.read_xy(TEST_CSV)

    ids = pd.read_csv(TEST_CSV, usecols=[id_col])[id_col].to_numpy()
    proba = model.predict_proba(X_test)[:, 1]

    if args.id is not None:
        if args.id not in ids:
            raise SystemExit(f"Demande {args.id} absente de {TEST_CSV}")

        cases = {
            f"demande_{args.id}": int(
                np.flatnonzero(ids == args.id)[0]
            )
        }
    else:
        cases = pick_cases(proba, threshold)

    rows = X_test.iloc[list(cases.values())]

    _, by_feature, _ = explain(cfg, model, rows, X_train)
    space = output_space(model, rows, by_feature)

    cut = (
        threshold
        if space == "probabilité"
        else float(logit(threshold))
    )

    REPORTS.mkdir(exist_ok=True)

    lines = [
        f"# Explications individuelles — {cfg.name}, modèle v{version}",
        "",
        f"Seuil de refus : P({cfg.positive_class}) >= {threshold:.3f}.",
        "",
    ]

    for k, (case, pos) in enumerate(cases.items()):
        contrib = by_feature[k]

        decision = (
            "REFUS" if proba[pos] >= threshold else "ACCORD"
        )

        against, favour = reasons(cfg, contrib)

        flips = counterfactual_flips(
            cfg, model, X_train, X_test.iloc[[pos]], threshold
        )

        flip_text = ", ".join(flips) or "aucun"
        p = proba[pos]

        title = (
            f"{case} — demande {ids[pos]} : "
            f"P({cfg.positive_class}) = {p:.3f} → {decision}"
        )

        print(f"\n{title}")

        for label, items in (
            ("vers le refus", against),
            ("vers l'accord", favour),
        ):
            print(
                f"  {label:<14}: "
                + ("\n" + " " * 18).join(items or ["—"])
            )

        print(
            f"  bascule si l'on change seulement : {flip_text}"
        )

        lines += [f"## {title}", "", "Principaux motifs défavorables :", ""]
        lines += [f"- {r}" for r in against] or ["- aucun"]

        lines += ["", "Principaux éléments favorables :", ""]
        lines += [f"- {r}" for r in favour] or ["- aucun"]

        lines += [
            "",
            "Test contrefactuel (un seul attribut sensible modifié) : "
            f"{flip_text}.",
            "",
            f"![waterfall](shap_waterfall_{case}.png)",
            "",
        ]

        plt.figure()
        shap.plots.waterfall(contrib, max_display=10, show=False)
        plt.axvline(
            cut,
            color="black",
            linestyle="--",
            linewidth=1,
        )
        plt.title(f"{case} : {decision} (seuil en pointillés, {space})")
        plt.savefig(
            REPORTS / f"shap_waterfall_{case}.png",
            dpi=150,
            bbox_inches="tight",
        )
        plt.close()

    (
        REPORTS / "explanations_local.md"
    ).write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"\n-> {len(cases)} waterfall(s) + "
        f"{REPORTS}/explanations_local.md"
    )


if __name__ == "__main__":
    main()
