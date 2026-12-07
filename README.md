# HW 4: Who Should Be in the Room

The course handout and submission instructions are supplied separately. Place the four original course CSVs in `data/` next to `make_vectors.py` and `external.parquet`.

## Reproduce the submission

Run the following with Python, NumPy, pandas and PyArrow installed. The verified environment used Python 3.14, NumPy 2.5.0, pandas 3.0.3 and PyArrow 26.0.1. The builder runs offline and writes the two CSVs beside the script.

```sh
python make_vectors.py
python check_tables.py stocks.csv managers.csv
python -m unittest -v test_metrics test_cutoffs
```

## Reproduce the experiments

```sh
python evaluate.py
python evaluate.py --methods profile_peers --detail --mixed
python evaluate.py --methods profile_joint profile_shrink --compare profile_peers
python evaluate.py --methods profile_peers --ties intact
```

The first command runs the four baselines. See [the experiment log](experiments.md) for all candidate names and scores.

The Parquet file contains one row per company filing and one row per historical manager cover page. Each row records a public date and source URL. The two collection scripts document how these inputs were obtained. They are optional, need requests and lxml, read an SEC User-Agent from `HW4_SEC_AGENT`, and cache the original downloads in the system temporary directory. For fresh collection, run `collect_filings.py` before `collect_covers.py`. The submitted Parquet is the frozen input for exact reproduction.
