"""Comptes du recensement pour le nuage de points de la vitrine (aucune nouvelle expérience).

Le nuage de docs/index.html dessine un point par projet du recensement (8 260 projets notés par
l'IEG avec un dossier d'évaluation daté avant l'approbation). Les données détaillées
(data/processed) ne sont pas versionnées : ce script refait exactement le recensement de
data/feasibility.py (même filtre anti-fuite `filter_ex_ante`, mêmes fichiers) et écrit seulement
des comptes agrégés, versionnés :

    experiments/site/census.json : nombre de projets par (exercice d'approbation, échantillon,
    issue réelle), échantillon = train / valid / test / vault / excluded (split.py).

Avant d'écrire, il vérifie que le total et le nombre d'échecs sont ceux de reports/faisabilite.md
(8 260 et 2 210) : c'est le même recensement, pas un nouveau.

Aucun nom ni identifiant de projet n'est écrit.
Lancer : `uv run python -m investagents.report.site_data`
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from investagents.data.feasibility import build_approvals
from investagents.data.leakage import filter_ex_ante
from investagents.ml.split import assign_split, vault_mask

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "experiments" / "site" / "census.json"
EXPECTED = {"n": 8260, "n_failure": 2210}  # reports/faisabilite.md


def census_counts(ieg: pd.DataFrame, projects: pd.DataFrame, docs: pd.DataFrame) -> pd.DataFrame:
    rated = ieg[ieg["satisfactory"].notna()].copy()
    kept = filter_ex_ante(docs, build_approvals(rated, projects))
    kept = kept[kept["txturl"].notna()]
    ex = rated[rated["project_id"].isin(set(kept["project_id"]))].copy()
    ex["split"] = assign_split(ex["approval_fy"]).astype(str)
    ex.loc[vault_mask(ex), "split"] = "vault"  # le coffre-fort prime, comme dans split.py
    ex["failure"] = (ex["satisfactory"] == 0).astype(int)
    return (ex.groupby(["approval_fy", "split", "failure"]).size().rename("n").reset_index()
            .astype({"approval_fy": int, "failure": int, "n": int}))  # fmt: skip


def main() -> None:
    counts = census_counts(
        pd.read_parquet(ROOT / "data/processed/ieg_ratings.parquet"),
        pd.read_parquet(ROOT / "data/processed/projects.parquet"),
        pd.read_parquet(ROOT / "data/processed/census_tier1_documents.parquet"),
    )
    n, n_fail = int(counts["n"].sum()), int(counts.loc[counts["failure"] == 1, "n"].sum())
    if (n, n_fail) != (EXPECTED["n"], EXPECTED["n_failure"]):
        raise ValueError(f"recensement non reproduit : {n} projets, {n_fail} échecs")
    out = {
        "source": "investagents.report.site_data (même recensement que data/feasibility.py)",
        "n": n,
        "n_failure": n_fail,
        "rows": counts.to_dict(orient="records"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"écrit : {OUT.relative_to(ROOT)} ({n} projets, {n_fail} échecs)")


if __name__ == "__main__":
    main()
