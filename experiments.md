# 2025 experiment log

Each cell lists IPO-investor AUC, IPO-pair accuracy and new-holding AUC, in that order. Model names are the arguments accepted by `evaluate.py --methods`. Scores come from cosine similarity of the actual 16-coordinate vectors for that method. Each fold refits from public data. All experiments used identical eligible outcomes within a fold.

| Method | May 30 → Sep 30 | Aug 29 → Dec 31 | Nov 28 → Dec 31 |
|---|---|---|---|
| random | .5483 / .5657 / .5044 | .4834 / .5548 / .5212 | .4644 / .5241 / .5155 |
| popularity | .5000 / .5000 / .5453 | .5000 / .5000 / .5338 | .5000 / .5000 / .5570 |
| breadth | .4296 / .5000 / .5000 | .3315 / .5000 / .5000 | .3592 / .5000 / .5000 |
| industry | .6105 / .6327 / .5857 | .5649 / .5304 / .5729 | .7197 / .7308 / .5936 |
| svd | .4287 / .5000 / .6144 | .3320 / .5000 / .6246 | .3603 / .5000 / .6371 |
| sector_hybrid | .5036 / .7039 / .6063 | .3873 / .6200 / .6189 | .5061 / .6075 / .6395 |
| text | .4354 / .6481 / .6063 | .3370 / .8787 / .6189 | .4638 / .5185 / .6395 |
| hybrid | .5029 / .7082 / .6063 | .3836 / .6182 / .6189 | .6005 / .5890 / .6395 |
| graph | .5021 / .6971 / .6133 | .3825 / .6272 / .6284 | .5937 / .5218 / .6455 |
| repurchase | .5090 / .7005 / .6134 | .3839 / .6610 / .6257 | .5640 / .5139 / .6440 |
| profile | .6641 / .6970 / .6133 | .6811 / .6272 / .6284 | .7176 / .5218 / .6455 |
| profile_history | .6641 / .6970 / .6133 | .6811 / .6272 / .6284 | .8390 / .5218 / .6455 |
| profile_blend | .6776 / .6938 / .6133 | .6924 / .6716 / .6284 | .8527 / .5810 / .6455 |
| **profile_peers** | **.6776 / .6938 / .6133** | **.6924 / .6716 / .6284** | **.8971 / .7169 / .6455** |
| profile_deal | .6653 / .6561 / .6153 | .6902 / .6143 / .6198 | .8377 / .5443 / .6474 |
| profile_flow | .6641 / .6970 / .6133 | .6811 / .6272 / .6241 | .8390 / .5218 / .6483 |
| profile_joint | .6771 / .6917 / .6130 | .6944 / .6642 / .6306 | .8862 / .7318 / .6501 |
| profile_shrink | .6769 / .6920 / .6183 | .6943 / .6762 / .6292 | .8804 / .7090 / .6395 |

## Decisions and errors

1. The four baselines used fixed-seed random vectors, stock popularity, manager breadth within the supplied universe, and industry similarity. The industry baseline weights shared office, two-digit SIC and full SIC and projects that score into 14 directions. Its only issuer features are industry classifications. Breadth ranked IPO buyers below nonbuyers on average in both primary windows.
2. Raw holdings SVD improved existing-stock recommendations but assigned the same vector to every unseen listing. Sector matching restored issuer differences. Text on its own gave the highest December matching result but lost much of that advantage on the other windows. A ridge stock-neighbour model improved Test 3 over the first mixed-content model on all three windows. Adding historical average ownership back to its graph scores gave mixed results.
3. For the graph model, replacing in-universe breadth with dated whole-portfolio features raised September IPO AUC from .5021 to .6641 and December from .3825 to .6811. As expected, an issuer-independent propensity barely affected matching. Earlier IPO ownership became usable by November. We tested using it both for overall IPO propensity and for distinguishing similar prior offerings. Separate normalization gave text and industry equal weight. The four late IPOs provided the only direct full-report test of this extra IPO-peer term. The primary windows cannot distinguish the blend and peer variants.
4. The chosen model still scored .37 on December IPO S150 and .46 on September IPO S117. For S150, scoring after September filings became public raised AUC to .86 in the late check. This comparison changes both the date and the available data. It cannot isolate which feature helped. In September the highest-popularity group had mean usable manager-group AUC .585, against .653 for the lowest. Warm-stock performance remains uneven across groups.
5. A cover-page share-count proxy multiplied by manager size cost one collaborative dimension and did not improve results consistently. Past new-buyer flow also gave mixed results. Finally we tried changing the SVD basis to include content profiles and shrinking warm graph scores toward content. Paired intervals included zero for all three metrics on both primary windows for both changes. We stopped tuning.

## Uncertainty and timing

The primary windows had 16 / 120 / 165 and 6 / 15 / 152 eligible IPOs / IPO pairs / managers. The late check had 4 / 6 / 128. It reuses December outcomes. Each interval below uses 3,000 bootstrap draws. Test 1 resamples issuers. Test 2 weights each pair by the product of its two issuers’ resampled counts and omits draws with no eligible distinct pair. Test 3 resamples manager scores. Paired comparisons reuse the same draws. These intervals condition on the fitted model, observed universe and period.

| Final model | Test 1, 95% | Test 2, 95% | Test 3, 95% |
|---|---|---|---|
| September | .627–.728 | .589–.782 | .577–.651 |
| December | .550–.812 | .461–.887 | .595–.664 |
| Late check | .829–.966 | .389–.952 | .609–.684 |

Against industry, paired September intervals for the differences were [−.009, .147], [−.003, .127] and [−.007, .063]. December intervals were [.059, .193], [−.081, .383] and [.018, .092]. The primary matching advantage is uncertain in both windows. The late industry-only matching score also exceeded the selected model's.

Two overlapping timing checks tested cross-quarter IPO pairs and incomplete September filings. The August 29 mixed window includes IPOs from August 30 through December 31 and compares pairs across their first quarter-ends. The October 31 window scores November and December IPOs with only the reports already public. Neither is an independent holdout.

| Method | Mixed, 14 IPOs and 90 usable pairs | October origin, 6 IPOs and 15 pairs |
|---|---|---|
| profile_peers | .7070 / .6540 / .6284 | .7312 / .6733 / .6411 |
| profile_joint | .7079 / .6573 / .6306 | .7172 / .6414 / .6399 |
| profile_shrink | .7081 / .6623 / .6292 | .7260 / .6812 / .6437 |

## Evaluation conventions

Test 3 uses the actual baseline holdings for scoring eligibility, including late filings. Training sees only reports public by the decision date. Two March reports are missing in the supplied filing index. As in the handout’s reported-position rule, an absent baseline position counts as unreported for scoring. Pair comparisons require both managers to have filed for both relevant outcome quarters. The scoring function accepts a corporate-action exclusion mask. Historical action labels were unavailable, so the historical mask is empty. The handout does not specify quartile-boundary ties. Main results use equal-count bins with stock ID breaking ties. Keeping equal popularity counts together gave Test 3 scores .6134, .6286 and .6429 on the three windows, respectively. Tests 1 and 2 were unchanged.

The supplied universe was chosen using December data. Only the supplied IDs and eligible historical features enter fitting. The first two windows lack historical IPO ownership, while the late and October checks have a shorter investment horizon. Repeated model selection, common investors and changing markets add uncertainty beyond the intervals. No 2026 holdings were requested or scored.

