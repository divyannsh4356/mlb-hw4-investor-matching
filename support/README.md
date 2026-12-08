# HW 4: Who Should Be in the Room

The course handout and submission instructions are supplied separately. Place the four original course CSVs in `data/` next to `make_vectors.py` and `external.parquet`.

## Reproduce the submission

From the repository root, create a Python 3.14 virtual environment with `python -m venv .venv` and activate it (PowerShell: `.\.venv\Scripts\Activate.ps1`). The requirements file includes PyArrow for Parquet. Install the dependencies once. The builder and tests then run offline and write the two CSVs beside the script.

```sh
python -m pip install -r support/requirements.txt
python make_vectors.py
python support/check_tables.py stocks.csv managers.csv
python -m unittest discover -v
```

The builder uses the frozen E5-large-v2 features in `external.parquet`. Rebuilding the tables needs no network access, Transformers or PyTorch.

## Reproduce the experiments

```sh
python -m support.evaluate
python -m support.evaluate --methods final --detail --mixed
python -m support.evaluate --methods profile_peers --detail --mixed
python -m support.evaluate --methods profile_joint profile_shrink --compare profile_peers
python -m support.evaluate --methods profile_peers --ties intact
python -m support.compare_models current cold8_foreign --features SCRATCH --log comparison.md
python -m support.test2_experiments --log test2-comparison.md
```

The first command runs the four baselines. The `final` method scores the submitted builder. Named historical methods reproduce earlier model structures. `compare_models.py` compares second-round candidates against the original reference, and `test2_experiments.py` tests industry preferences for new IPOs. See [the original experiment log](experiments.md) and [the revision experiments](revision_results.md) for results and limitations.

The Parquet file holds company filings, historical manager cover pages and two sets of 13F positions. The `position` rows carry each CUSIP's earliest observable match to the supplied stocks. The builder excludes them from other holdings once that match is public. The `ipo_position` rows store the 13F filing link, exact 424B4 URL and accession, prospectus date, SIC, and the date the issuer name could first be matched. Source dates and the match date both gate each feature.

Collection is optional for the offline rebuild. The SEC scripts need requests and lxml and use `HW4_SEC_AGENT` with downloads cached outside the repository. For fresh collection, run `python -m support.collect_filings` before `python -m support.collect_covers`. For portfolios, run `python -m support.collect_portfolios SCRATCH`, then add `--ipos`, then use `--freeze`. Its searches are date-bounded. The freeze runs offline and replaces only the position rows in `external.parquet`. For an older scratch IPO index that lacks accessions, provide the original bounded SEC search cache with `--cache CACHE`. Use `--output PATH` to freeze a separate copy for review.

The company rows include the E5-large-v2 embedding (`e5_embedding`), its usability flag and the approved revision `b322e09026e4ea05f42beadf4d661fb4e101d311`, aligned by stock ID, filing URL and publication date. The embeddings were produced locally from dated company filings. The model fits its text projection only on visible companies with reported owners.

The other encoders and parsed prospectus features are research inputs. `python -m support.compare_models current cold8_foreign --features SCRATCH` can read them from a scratch folder. The optional `filing_features.py`, `refine_filings.py` and `encode_filings.py` scripts document extraction and local encoding.
