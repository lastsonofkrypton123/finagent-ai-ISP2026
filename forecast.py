"""Forecast a numeric time series from a CSV column with TimesFM (CPU, torch).

The model weights are downloaded from the Hugging Face Hub on first real run.
"""
import argparse
import csv
import sys

EPILOG = """\
examples:
  1. Forecast the next 14 values of the 'amount' column in a CSV:
       .venv/bin/python forecast.py data.csv --column amount --horizon 14

  2. Forecast the last column using only the most recent 256 rows, and
     save the point forecast to a CSV:
       .venv/bin/python forecast.py data.csv --context 256 --horizon 30 --output out.csv
"""


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("csv_file", help="input CSV with a header row")
    p.add_argument("--column", help="column to forecast (default: last column)")
    p.add_argument("--horizon", type=int, default=12, help="steps ahead (default 12)")
    p.add_argument("--context", type=int, default=512,
                   help="max recent rows used as history (default 512)")
    p.add_argument("--output", help="write the point forecast to this CSV")
    return p.parse_args(argv)


def read_series(path, column):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("error: CSV has no data rows")
    column = column or list(rows[0].keys())[-1]
    if column not in rows[0]:
        sys.exit(f"error: column {column!r} not found; have {list(rows[0].keys())}")
    try:
        return column, [float(r[column]) for r in rows]
    except ValueError as e:
        sys.exit(f"error: non-numeric value in {column!r}: {e}")


def main(argv=None):
    args = parse_args(argv)
    column, values = read_series(args.csv_file, args.column)

    import numpy as np
    import timesfm  # imported late so --help stays fast

    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    model.compile(timesfm.ForecastConfig(
        max_context=args.context, max_horizon=args.horizon,
        normalize_inputs=True, infer_is_positive=min(values) >= 0,
    ))
    point, _quantiles = model.forecast(horizon=args.horizon, inputs=[np.array(values)])
    point = point[0]

    print(f"Forecast for {column!r} ({len(values)} history rows):")
    for i, v in enumerate(point, 1):
        print(f"  t+{i}: {v:.4f}")
    if args.output:
        with open(args.output, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["step", column])
            w.writerows((i, float(v)) for i, v in enumerate(point, 1))
        print(f"saved to {args.output}")


if __name__ == "__main__":
    main()
