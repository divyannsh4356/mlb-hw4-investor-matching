# HW 4: Who Should Be in the Room

The course handout and submission instructions are supplied separately. Place the four original course CSVs in `data/` next to `make_vectors.py` and `external.parquet`.

## Reproduce the submission

From this folder, create a Python 3.14 virtual environment with `python -m venv .venv` and activate it (PowerShell: `.\.venv\Scripts\Activate.ps1`). The requirements file includes PyArrow for Parquet. Install the dependencies once. The builder and tests then run offline and write the two CSVs beside the script.

```sh
python -m pip install -r requirements.txt
python make_vectors.py
python check_tables.py stocks.csv managers.csv
python -m unittest discover -v
```

## Reproduce the experiments

```sh
python evaluate.py
python evaluate.py --methods profile_peers --detail --mixed
python evaluate.py --methods profile_joint profile_shrink --compare profile_peers
python evaluate.py --methods profile_peers --ties intact
python compare_models.py current cold8_foreign --features SCRATCH --log comparison.md
```

The first command runs the four baselines. `evaluate.py` reproduces the first round. `compare_models.py` runs the second-round candidates against the committed reference, including the pooled 22-IPO check. Add `--confirm` for the October decision date and the March-to-June new-holdings check. It appends scores and paired intervals to the chosen Markdown file. See [the experiment log](experiments.md) for the model choices and limitations.

The Parquet file contains one row per company filing, one row per historical manager cover page, and the managers' full 13F positions (`table` = `ipo_position` for securities that listed through a first 424B4 prospectus, `position` for other securities outside the 197 stocks). Each row records a public date and source URL. The collection scripts document how these inputs were obtained. They are optional, need requests and lxml, read an SEC User-Agent from `HW4_SEC_AGENT`, and cache the original downloads in the system temporary directory. For fresh collection, run `collect_filings.py` before `collect_covers.py`. For the full 13F positions, run `collect_portfolios.py SCRATCH`, then `collect_portfolios.py SCRATCH --ipos`, then `collect_portfolios.py SCRATCH --freeze`, which replaces the position rows in `external.parquet`. The submitted Parquet is the frozen input for exact reproduction.

The final model needs only what is in `external.parquet`: company industry code, SEC office, form type and filing text, plus the 13F position rows. The second-round research features (cleaned business passages, parsed cover features and encoder vectors) are not part of the submission; `compare_models.py --features SCRATCH` reads them from a scratch folder. To regenerate them, use a separate scratch directory and the original dated SEC cache. Run `filing_features.py CACHE SCRATCH/hw4_features.parquet` followed by `refine_filings.py SCRATCH/hw4_features.parquet CACHE`. Use `encode_filings.py prepare --cache MODEL_CACHE` to acquire the pinned weights, then `encode_filings.py encode --cache MODEL_CACHE --features SCRATCH/hw4_features.parquet` for local inference. These optional steps additionally use lxml, requests, PyTorch and Transformers.
