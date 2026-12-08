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
python test2_experiments.py --log test2-comparison.md
```

The first command runs the four baselines. `evaluate.py` reproduces the first round. `compare_models.py` runs the second-round candidates against the original reference and appends scores and paired intervals. Its `--confirm` option uses the October decision date and the March-to-June new-holdings check. `test2_experiments.py` compares industry preferences learned from earlier IPOs against the final model. With `--confirm --methods baseline first_quarter`, it runs the two later decision dates. See [the experiment log](experiments.md) for the model choices and limitations.

The Parquet file holds company filings, historical manager cover pages and two sets of 13F positions. The `position` rows carry each CUSIP's earliest observable match to the supplied stocks. The builder excludes them from other holdings once that match is public. The `ipo_position` rows store the 13F filing link, exact 424B4 URL and accession, prospectus date, SIC, and the date the issuer name could first be matched. Source dates and the match date both gate each feature.

Collection is optional for the offline rebuild. The SEC scripts need requests and lxml and use `HW4_SEC_AGENT` with downloads cached outside the repository. For fresh collection, run `collect_filings.py` before `collect_covers.py`. For portfolios, run `collect_portfolios.py SCRATCH`, then `collect_portfolios.py SCRATCH --ipos`, then `collect_portfolios.py SCRATCH --freeze`. Its searches are date-bounded. The freeze runs offline and replaces only the position rows in `external.parquet`. For an older scratch IPO index that lacks accessions, provide the original bounded SEC search cache with `--cache CACHE`. Use `--output PATH` to freeze a separate copy for review.

The final model needs only what is in `external.parquet`: company industry code, SEC office, form type and filing text, plus the 13F position rows. The second-round research features (cleaned business passages, parsed cover features and encoder vectors) are not part of the submission; `compare_models.py --features SCRATCH` reads them from a scratch folder. To regenerate them, use a separate scratch directory and the original dated SEC cache. Run `filing_features.py CACHE SCRATCH/hw4_features.parquet` followed by `refine_filings.py SCRATCH/hw4_features.parquet CACHE`. Use `encode_filings.py prepare --cache MODEL_CACHE` to acquire the pinned weights, then `encode_filings.py encode --cache MODEL_CACHE --features SCRATCH/hw4_features.parquet` for local inference. These optional steps additionally use lxml, requests, PyTorch and Transformers.
