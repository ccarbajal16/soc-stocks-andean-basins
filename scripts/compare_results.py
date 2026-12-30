#!/usr/bin/env python3
"""Compare generated metrics with published Table 5; never alter model outputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def computed_rows(ml_root: Path, spatial_root: Path, profile: str, spatial_tables_root: Path):
    rows = []
    for basin in ["torobamba", "coata"]:
        for model in ["rf", "gb"]:
            path = ml_root / profile / basin / model / "metrics.json"
            name = model.upper()
            if not path.is_file():
                rows.extend({"basin": basin, "model": name, "metric": metric} for metric in ["RMSE", "MAE", "R2"])
                continue
            result = json.loads(path.read_text())
            for metric, value in result["test_metrics"].items():
                if metric != "n":
                    rows.append({"basin": basin, "model": name, "metric": metric, "computed": value, "comparison_basis": "random_holdout"})
        for method in ["gwr", "gwrc"]:
            path = spatial_root / basin / f"{method}_summary.json"
            if not path.is_file():
                path = spatial_tables_root / basin / f"{method}_summary.json"
            for adjusted, suffix in [(False, ""), (True, "K")]:
                name = method.upper() + suffix
                if not path.is_file():
                    rows.extend({"basin": basin, "model": name, "metric": metric} for metric in ["RMSE", "MAE", "R2"])
                    continue
                result = json.loads(path.read_text())
                numbers = result["adjusted_metrics" if adjusted else "original_metrics"]
                for metric in ["RMSE", "MAE", "R2"]:
                    rows.append({"basin": basin, "model": name, "metric": metric, "computed": numbers[metric], "comparison_basis": "training_site_diagnostic"})
    return pd.DataFrame(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("reference/article_table5_metrics.csv"))
    parser.add_argument("--ml-root", type=Path, default=Path("outputs/ml"))
    parser.add_argument("--spatial-root", type=Path, default=Path("outputs/spatial"))
    parser.add_argument("--spatial-tables-root", type=Path, default=Path("outputs/spatial-tables"))
    parser.add_argument("--profile", default="full")
    parser.add_argument("--output", type=Path, default=Path("outputs/comparison.csv"))
    args = parser.parse_args()
    published = pd.read_csv(args.reference)
    computed = computed_rows(args.ml_root, args.spatial_root, args.profile, args.spatial_tables_root)
    table = published.merge(computed, on=["basin", "model", "metric"], how="left", validate="one_to_one")
    table["difference"] = table["computed"] - table["published"]
    table["status"] = table["computed"].map(lambda value: "not_run" if pd.isna(value) else "computed")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.output, index=False)
    print(table.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
