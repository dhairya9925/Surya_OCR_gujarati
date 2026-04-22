import json
import click

from benchmark.utils.scoring import category_deltas


def verify_layout(data):
    scores = data["metrics"]
    for layout_type, metrics in scores.items():
        if layout_type == "List":  # Skip lists since none appear early on
            continue

        if metrics["precision"] <= 0.6 or metrics["recall"] <= 0.6:
            raise ValueError("Scores do not meet the required threshold")


def verify_det(data):
    scores = data["metrics"]["surya"]
    if scores["precision"] <= 0.9 or scores["recall"] <= 0.9:
        raise ValueError("Scores do not meet the required threshold")


def verify_rec(data):
    scores = data["surya"]
    if scores["avg_score"] <= 0.9:
        raise ValueError("Scores do not meet the required threshold")


def verify_run_summary(
    data,
    *,
    baseline_data=None,
    category_keys=None,
    critical_categories=None,
    allowed_category_regression=0,
    category_lower_is_better=True,
    min_avg_winner_score=None,
    max_pages_below_threshold=None,
):
    if category_keys is None:
        category_keys = ["pattern_fix_categories", "script_repair_categories"]
    if critical_categories is None:
        critical_categories = []

    if min_avg_winner_score is not None:
        avg_score = float(data.get("avg_winner_score", 0.0))
        if avg_score < min_avg_winner_score:
            raise ValueError(
                f"avg_winner_score {avg_score:.4f} is below required minimum "
                f"{min_avg_winner_score:.4f}"
            )

    if max_pages_below_threshold is not None:
        pages_below = int(data.get("pages_below_threshold", 0))
        if pages_below > max_pages_below_threshold:
            raise ValueError(
                f"pages_below_threshold {pages_below} exceeds max "
                f"{max_pages_below_threshold}"
            )

    if baseline_data is None:
        return

    regressions = []
    for key in category_keys:
        cur = data.get(key, {})
        base = baseline_data.get(key, {})
        deltas = category_deltas(cur, base, lower_is_better=category_lower_is_better)
        for category, info in deltas.items():
            if critical_categories and category not in critical_categories:
                continue
            if bool(info["regressed"]) and abs(int(info["delta"])) > allowed_category_regression:
                regressions.append((key, category, int(info["baseline"]), int(info["current"]), int(info["delta"])))

    if regressions:
        lines = [
            f"{key}:{category} baseline={baseline} current={current} delta={delta}"
            for key, category, baseline, current, delta in regressions
        ]
        raise ValueError("Critical category regressions detected: " + "; ".join(lines))


def verify_order(data):
    score = data["mean_accuracy"]
    if score < 0.75:
        raise ValueError("Scores do not meet the required threshold")


def verify_table_rec(data):
    row_score = data["surya"]["mean_row_iou"]
    col_score = data["surya"]["mean_col_iou"]

    if row_score < 0.75 or col_score < 0.75:
        raise ValueError("Scores do not meet the required threshold")


def verify_texify(data):
    edit_dist = data["scores"]
    if edit_dist > 0.2:
        raise ValueError("Scores do not meet the required threshold")


@click.command(help="Verify benchmark scores")
@click.argument("file_path", type=str)
@click.option(
    "--bench_type", type=str, help="Type of benchmark to verify", default="detection"
)
@click.option(
    "--baseline_path",
    type=str,
    default=None,
    help="Optional baseline JSON path for non-regression checks.",
)
@click.option(
    "--category_key",
    type=str,
    multiple=True,
    default=("pattern_fix_categories", "script_repair_categories"),
    help="Category-map key(s) to compare in run_summary mode.",
)
@click.option(
    "--critical_category",
    type=str,
    multiple=True,
    default=(),
    help="Critical category name(s) to enforce non-regression on.",
)
@click.option(
    "--allowed_category_regression",
    type=int,
    default=0,
    help="Allowed absolute per-category regression before failing.",
)
@click.option(
    "--category_lower_is_better/--category_higher_is_better",
    default=True,
    help="Interpret category values as lower-is-better or higher-is-better.",
)
@click.option(
    "--min_avg_winner_score",
    type=float,
    default=None,
    help="Optional minimum avg_winner_score for run_summary mode.",
)
@click.option(
    "--max_pages_below_threshold",
    type=int,
    default=None,
    help="Optional max pages_below_threshold for run_summary mode.",
)
def main(
    file_path,
    bench_type,
    baseline_path,
    category_key,
    critical_category,
    allowed_category_regression,
    category_lower_is_better,
    min_avg_winner_score,
    max_pages_below_threshold,
):
    with open(file_path, "r") as file:
        data = json.load(file)

    baseline_data = None
    if baseline_path:
        with open(baseline_path, "r") as file:
            baseline_data = json.load(file)

    if bench_type == "detection":
        verify_det(data)
    elif bench_type == "recognition":
        verify_rec(data)
    elif bench_type == "layout":
        verify_layout(data)
    elif bench_type == "ordering":
        verify_order(data)
    elif bench_type == "table_recognition":
        verify_table_rec(data)
    elif bench_type == "texify":
        verify_texify(data)
    elif bench_type == "run_summary":
        verify_run_summary(
            data,
            baseline_data=baseline_data,
            category_keys=list(category_key),
            critical_categories=list(critical_category),
            allowed_category_regression=allowed_category_regression,
            category_lower_is_better=category_lower_is_better,
            min_avg_winner_score=min_avg_winner_score,
            max_pages_below_threshold=max_pages_below_threshold,
        )
    else:
        raise ValueError("Invalid benchmark type")


if __name__ == "__main__":
    main()
