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

## Second-round comparisons against commit 91af781

Each cell gives the measured score and a paired 95% interval for the change from the committed model. The same 3,000 bootstrap draws resample issuers or managers in each comparison. These are pointwise intervals. With many candidates, some will exclude zero by chance. The June 30 pooled check uses one fit for 22 IPOs across two quarter-ends and 230 usable pairs. Its listings also appear in the primary windows. October 31 was reserved for checking a nominated candidate in this round. Its issuers overlap December. An additional March-to-June new-holdings check uses a separate outcome quarter. Every model feature and fitted transformation respects the simulated decision date. Comparisons across windows are retrospective research choices.

Selection rule for this round: advance at most one combined challenger. Favor a pooled IPO improvement with a paired interval above zero, or a repeatable primary Test 3 gain, while checking for harm on the other tests. Inspect the four-IPO late result for past-IPO weighting. Retain the committed weights when the evidence is ambiguous. Reserve the October origin and the June Test 3 outcome until the challenger is fixed. A reversal on the confirmation outcome for the claimed gain counts against replacement.

### What changed in each comparison

- A changed the manager coordinate only. The original past-IPO multiplier is 0.75; half is 0.375. We also tested profile alone, removal of the whole coordinate, and a half-weight past-IPO term alone. The primary and pooled fits have zero earlier IPOs with owners.
- B changed the collaborative rank to 8 or 10, the popularity multiplier to zero or 0.075, and tried one shared padding direction. In that last test the dot product gains a term equal to the product of the two padding lengths. Its size depends on both vectors. Two orthogonal padding directions make that term zero. The rank tradeoff motivated one extra candidate using eight directions only for stocks without observed owners; the other stocks retain twelve.
- C selected paragraphs under business headings, discarded legal and registration material, and used descriptive sentences when the first pass returned an empty section or contents page. The limit was 460 words per company. The first clean scoring attempt stopped before generating scores because a date mask attempted to place a blank in a numeric research column. We restricted that mask to the text and industry fields it serves and reran the comparison. One historical IPO lacked a usable cleaned passage. All 44 target IPOs had one.
- D compared each frozen encoder as the text input, then blended its peer weights equally with cleaned word-count weights while keeping the industry channel. For this symmetric company-to-company comparison, E5 uses its query prefix on both sides. BGE and GTE take unprefixed text. We divided the cleaned passages into nonoverlapping chunks of at most 256 tokens including special tokens. BGE uses the first token, E5 and GTE use attention-masked mean pooling. Each chunk is normalized, then averaged by content-token count and normalized again. The empty passage contributes zero semantic similarity. All inference was local, using the exact handout revisions. The initial extraction missed passages or included contents material for 15 issuers. The corrected passages were used in scored runs.
- E replaced peer averaging with multi-output kernel ridge regression. Its kernel combines cleaned text and SIC similarity. Each fit chose its penalty from 0.1, 1 and 10 by leave-one-training-issuer-out squared error on that date's reconstructed investor profiles. These three inner strengths use only known issuers. They do not represent three extra trials against IPO outcomes.
- F compared banks identified on the dated prospectus cover. When explicit joint-lead tiers were readable the parser retained multiple names. On unlabelled covers it used the first corroborated bank. It abstained on ambiguous fragments, including role labels and truncated names. Coverage was 35/53 historical offerings and 34/44 target offerings. We inspected the cover passages for S102, S103, S105–S110, S113–S115, S118, S120–S122, S125, S127 and S128. The first extracted name agreed on these 18 covers. The parser missed some additional joint leads, including Jefferies on S122 and S125. This check concerns extracted names; it cannot establish recall for missing covers or actual allocation relationships.
- The bank feature adds a manager's average centered exposure to past IPOs sharing a bank, shrunk by four pseudo-observations. It requires three previously owned IPO peers. No primary or pooled target qualified; three late-window candidate IPOs did. G used the same coverage rule for exchange, the F-1/ADS flag and indicative deal size. State matches could use established issuers. The offer-size parser requires a share count in a preliminary offering heading, an explicit IPO description nearby and a price range. A wider first pass confused a stock split on S101 and primary shares on S110 with the total offer, so we excluded uncertified counts. The stricter parser yielded estimates for 37/53 and 31/44 offerings. Exchange was available for 44/53 and 42/44.
- H varied the ridge multiplier from 0.5 to 0.25 or 1, tested presence/history/value weights of 0.75/0.25/0 and 0.35/0.45/0.20, and added a smoothed rate of new buyers across consecutive reports available at decision time. We kept the same corporate-action and popularity-group conventions. The optional joint training comparison was omitted to limit repeated selection on the same issuers.


| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | current | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
<!-- Test 3 groups, least to most popular: 0.6533 0.6046 0.6342 0.5853 -->
| September | shape_only | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | half_past | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | no_propensity | 0.6954 [-0.0388, +0.0699] | 0.6938 [-0.0005, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | past_only | 0.6954 [-0.0388, +0.0699] | 0.6938 [-0.0005, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | rank8 | 0.6875 [+0.0035, +0.0177] | 0.7162 [-0.0073, +0.0516] | 0.6057 [-0.0235, +0.0086] |
| September | rank10 | 0.6843 [+0.0009, +0.0138] | 0.6988 [-0.0274, +0.0314] | 0.6062 [-0.0200, +0.0056] |
| September | pop0 | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6076 [-0.0124, +0.0007] |
| September | pop_half | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6118 [-0.0060, +0.0027] |
| September | one_pad | 0.5981 [-0.1262, -0.0285] | 0.6937 [-0.0009, +0.0000] | 0.5467 [-0.1023, -0.0338] |
| December | current | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
<!-- Test 3 groups, least to most popular: 0.6146 0.6055 0.6524 0.6396 -->
| December | shape_only | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | half_past | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | no_propensity | 0.6919 [-0.0734, +0.0837] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | past_only | 0.6919 [-0.0734, +0.0837] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | rank8 | 0.6955 [-0.0083, +0.0145] | 0.8100 [+0.0333, +0.2645] | 0.6129 [-0.0340, +0.0028] |
| December | rank10 | 0.6926 [-0.0069, +0.0080] | 0.7780 [+0.0273, +0.1974] | 0.6235 [-0.0190, +0.0087] |
| December | pop0 | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6192 [-0.0141, -0.0045] |
| December | pop_half | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6222 [-0.0098, -0.0031] |
| December | one_pad | 0.6752 [-0.0958, +0.0488] | 0.6716 [+0.0000, +0.0000] | 0.5757 [-0.0823, -0.0249] |
| Pooled | current | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | shape_only | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | half_past | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | no_propensity | 0.6829 [-0.0373, +0.0640] | 0.7006 [-0.0004, +0.0000] | — |
| Pooled | past_only | 0.6829 [-0.0373, +0.0640] | 0.7006 [-0.0004, +0.0000] | — |
| Pooled | rank8 | 0.6752 [+0.0020, +0.0135] | 0.7233 [-0.0003, +0.0454] | — |
| Pooled | rank10 | 0.6736 [+0.0012, +0.0114] | 0.7146 [-0.0114, +0.0388] | — |
| Pooled | pop0 | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | pop_half | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | one_pad | 0.5934 [-0.1134, -0.0335] | 0.7006 [-0.0003, +0.0002] | — |
| Late | current | 0.8971 [+0.0000, +0.0000] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
<!-- Test 3 groups, least to most popular: 0.6018 0.6044 0.6832 0.648 -->
| Late | shape_only | 0.8682 [-0.0590, +0.0012] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | half_past | 0.8920 [-0.0115, +0.0012] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | no_propensity | 0.9056 [-0.0429, +0.0733] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | past_only | 0.9226 [-0.0028, +0.0706] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | rank8 | 0.8885 [-0.0236, +0.0013] | 0.6915 [-0.5000, +0.2778] | 0.6376 [-0.0249, +0.0087] |
| Late | rank10 | 0.8955 [-0.0060, +0.0027] | 0.6991 [-0.3750, +0.1250] | 0.6473 [-0.0100, +0.0137] |
| Late | pop0 | 0.8971 [+0.0000, +0.0000] | 0.7169 [+0.0000, +0.0000] | 0.6437 [-0.0132, +0.0106] |
| Late | pop_half | 0.8971 [+0.0000, +0.0000] | 0.7169 [+0.0000, +0.0000] | 0.6446 [-0.0069, +0.0060] |
| Late | one_pad | 0.3657 [-0.6811, -0.3743] | 0.7169 [+0.0000, +0.0000] | 0.5481 [-0.1333, -0.0637] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | cold8 | 0.6875 [+0.0035, +0.0177] | 0.7162 [-0.0073, +0.0516] | 0.6133 [+0.0000, +0.0000] |
| December | cold8 | 0.6955 [-0.0083, +0.0145] | 0.8100 [+0.0333, +0.2645] | 0.6284 [+0.0000, +0.0000] |
| Pooled | cold8 | 0.6752 [+0.0020, +0.0135] | 0.7233 [-0.0003, +0.0454] | — |
| Late | cold8 | 0.8885 [-0.0236, +0.0013] | 0.6915 [-0.5000, +0.2778] | 0.6455 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | clean | 0.6707 [-0.0183, +0.0046] | 0.6755 [-0.0656, +0.0246] | 0.6133 [+0.0000, +0.0000] |
| December | clean | 0.6825 [-0.0206, +0.0022] | 0.7475 [-0.0068, +0.2083] | 0.6284 [+0.0000, +0.0000] |
| Pooled | clean | 0.6599 [-0.0172, +0.0014] | 0.6937 [-0.0460, +0.0309] | — |
| Late | clean | 0.8865 [-0.0195, -0.0017] | 0.7431 [-0.0556, +0.1250] | 0.6455 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | bge | 0.6531 [-0.0331, -0.0166] | 0.6977 [-0.0252, +0.0306] | 0.6133 [+0.0000, +0.0000] |
| September | bge_blend | 0.6631 [-0.0235, -0.0059] | 0.6888 [-0.0410, +0.0278] | 0.6133 [+0.0000, +0.0000] |
| December | bge | 0.6711 [-0.0283, -0.0131] | 0.6858 [-0.0463, +0.0909] | 0.6284 [+0.0000, +0.0000] |
| December | bge_blend | 0.6768 [-0.0236, -0.0072] | 0.7040 [-0.0303, +0.1348] | 0.6284 [+0.0000, +0.0000] |
| Pooled | bge | 0.6456 [-0.0291, -0.0158] | 0.6984 [-0.0298, +0.0243] | — |
| Pooled | bge_blend | 0.6538 [-0.0213, -0.0071] | 0.6963 [-0.0350, +0.0258] | — |
| Late | bge | 0.8857 [-0.0213, -0.0017] | 0.7156 [-0.0556, +0.0476] | 0.6455 [+0.0000, +0.0000] |
| Late | bge_blend | 0.8858 [-0.0210, -0.0017] | 0.7262 [-0.0556, +0.1111] | 0.6455 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | e5 | 0.6503 [-0.0363, -0.0189] | 0.6924 [-0.0304, +0.0270] | 0.6133 [+0.0000, +0.0000] |
| September | e5_blend | 0.6625 [-0.0240, -0.0066] | 0.6880 [-0.0435, +0.0279] | 0.6133 [+0.0000, +0.0000] |
| December | e5 | 0.6696 [-0.0287, -0.0149] | 0.6552 [-0.1218, +0.0715] | 0.6284 [+0.0000, +0.0000] |
| December | e5_blend | 0.6760 [-0.0234, -0.0087] | 0.6957 [-0.0521, +0.1348] | 0.6284 [+0.0000, +0.0000] |
| Pooled | e5 | 0.6432 [-0.0316, -0.0180] | 0.6957 [-0.0302, +0.0190] | — |
| Pooled | e5_blend | 0.6530 [-0.0219, -0.0078] | 0.6948 [-0.0376, +0.0242] | — |
| Late | e5 | 0.8836 [-0.0262, -0.0034] | 0.7156 [-0.0556, +0.0476] | 0.6455 [+0.0000, +0.0000] |
| Late | e5_blend | 0.8848 [-0.0222, -0.0025] | 0.7262 [-0.0556, +0.1111] | 0.6455 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | learned | 0.6437 [-0.0501, -0.0132] | 0.6799 [-0.0631, +0.0270] | 0.6133 [+0.0000, +0.0000] |
| September | lead | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | foreign | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | exchange | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | state | 0.6560 [-0.0536, +0.0049] | 0.6316 [-0.1369, +0.0107] | 0.6133 [+0.0000, +0.0000] |
| September | offer | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | ridge_low | 0.6776 [-0.0003, +0.0005] | 0.6944 [-0.0030, +0.0040] | 0.6109 [-0.0061, +0.0012] |
| September | ridge_high | 0.6769 [-0.0017, +0.0001] | 0.6928 [-0.0053, +0.0025] | 0.6173 [-0.0012, +0.0099] |
| September | presence | 0.6686 [-0.0156, -0.0024] | 0.6850 [-0.0382, +0.0204] | 0.6077 [-0.0240, +0.0138] |
| September | history | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | buy_flow | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| December | learned | 0.6507 [-0.0615, -0.0237] | 0.6272 [-0.1668, +0.0682] | 0.6284 [+0.0000, +0.0000] |
| December | lead | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | foreign | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | exchange | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | state | 0.6918 [-0.0264, +0.0364] | 0.7220 [-0.0556, +0.2045] | 0.6284 [+0.0000, +0.0000] |
| December | offer | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | ridge_low | 0.6923 [-0.0004, +0.0001] | 0.6843 [+0.0000, +0.0513] | 0.6274 [-0.0052, +0.0030] |
| December | ridge_high | 0.6922 [-0.0010, +0.0004] | 0.6700 [-0.0079, +0.0000] | 0.6280 [-0.0046, +0.0040] |
| December | presence | 0.6829 [-0.0229, -0.0003] | 0.7526 [+0.0182, +0.1762] | 0.6344 [-0.0156, +0.0273] |
| December | history | 0.6942 [-0.0006, +0.0041] | 0.6748 [+0.0000, +0.0130] | 0.6278 [-0.0054, +0.0040] |
| December | buy_flow | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6241 [-0.0285, +0.0194] |
| Pooled | learned | 0.6363 [-0.0443, -0.0154] | 0.6728 [-0.0670, +0.0075] | — |
| Pooled | lead | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | foreign | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | exchange | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | state | 0.6541 [-0.0375, +0.0073] | 0.6614 [-0.1036, +0.0270] | — |
| Pooled | offer | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | ridge_low | 0.6678 [-0.0005, +0.0010] | 0.7020 [-0.0011, +0.0039] | — |
| Pooled | ridge_high | 0.6671 [-0.0014, -0.0000] | 0.6992 [-0.0053, +0.0014] | — |
| Pooled | presence | 0.6575 [-0.0159, -0.0047] | 0.6810 [-0.0486, +0.0064] | — |
| Pooled | history | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | buy_flow | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Late | learned | 0.8159 [-0.1713, -0.0239] | 0.5542 [-0.5000, +0.1667] | 0.6455 [+0.0000, +0.0000] |
| Late | lead | 0.9048 [+0.0015, +0.0147] | 0.7378 [-0.1667, +0.1250] | 0.6455 [+0.0000, +0.0000] |
| Late | foreign | 0.9083 [+0.0037, +0.0212] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | exchange | 0.9055 [+0.0037, +0.0133] | 0.7077 [-0.0556, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | state | 0.9044 [-0.0034, +0.0254] | 0.7209 [+0.0000, +0.0238] | 0.6455 [+0.0000, +0.0000] |
| Late | offer | 0.9052 [+0.0032, +0.0144] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | ridge_low | 0.8965 [-0.0025, +0.0008] | 0.7169 [+0.0000, +0.0000] | 0.6435 [-0.0072, +0.0047] |
| Late | ridge_high | 0.8970 [-0.0011, +0.0008] | 0.7169 [+0.0000, +0.0000] | 0.6483 [-0.0018, +0.0073] |
| Late | presence | 0.8870 [-0.0213, -0.0037] | 0.6931 [-0.1667, +0.0238] | 0.6542 [-0.0093, +0.0268] |
| Late | history | 0.8955 [-0.0059, +0.0019] | 0.7275 [-0.0476, +0.1111] | 0.6449 [-0.0099, +0.0090] |
| Late | buy_flow | 0.8971 [+0.0000, +0.0000] | 0.7169 [+0.0000, +0.0000] | 0.6483 [-0.0245, +0.0305] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | cold8 | 0.7088 [-0.0358, -0.0077] | 0.7550 [-0.0848, +0.2308] | 0.6399 [-0.0033, +0.0006] |
| October | rank8 | 0.7088 [-0.0358, -0.0077] | 0.7550 [-0.0848, +0.2308] | 0.6285 [-0.0325, +0.0070] |
| June | cold8 | — | — | 0.6012 [+0.0000, +0.0000] |
| June | rank8 | — | — | 0.6143 [-0.0133, +0.0386] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | lead | 0.7312 [+0.0000, +0.0000] | 0.6733 [+0.0000, +0.0000] | 0.6411 [+0.0000, +0.0000] |
| October | foreign | 0.7578 [+0.0155, +0.0461] | 0.6733 [+0.0000, +0.0000] | 0.6422 [+0.0001, +0.0025] |
| October | exchange | 0.7348 [+0.0000, +0.0080] | 0.5948 [-0.2183, +0.0139] | 0.6414 [-0.0001, +0.0008] |
| October | offer | 0.7312 [+0.0000, +0.0000] | 0.6733 [+0.0000, +0.0000] | 0.6411 [+0.0000, +0.0000] |
| June | lead | — | — | 0.6012 [+0.0000, +0.0000] |
| June | foreign | — | — | 0.6012 [+0.0000, +0.0000] |
| June | exchange | — | — | 0.6012 [+0.0000, +0.0000] |
| June | offer | — | — | 0.6012 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | cold8_foreign | 0.6875 [+0.0035, +0.0177] | 0.7162 [-0.0073, +0.0516] | 0.6133 [+0.0000, +0.0000] |
| December | cold8_foreign | 0.6955 [-0.0083, +0.0145] | 0.8100 [+0.0333, +0.2645] | 0.6284 [+0.0000, +0.0000] |
| Pooled | cold8_foreign | 0.6752 [+0.0020, +0.0135] | 0.7233 [-0.0003, +0.0454] | — |
| Late | cold8_foreign | 0.8985 [-0.0158, +0.0152] | 0.6915 [-0.5000, +0.2778] | 0.6455 [+0.0000, +0.0000] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | cold8_foreign | 0.7347 [-0.0117, +0.0183] | 0.7550 [-0.0848, +0.2308] | 0.6420 [-0.0021, +0.0045] |
| June | cold8_foreign | — | — | 0.6012 [+0.0000, +0.0000] |

## Second-round decision

Selected: `cold8_foreign`, which keeps twelve collaborative directions for stocks with owners, keeps only the leading eight for stocks without owners, and adds the foreign/domestic form adjustment from earlier owned IPOs. Change from the committed model, point estimates (IPO AUC / pair accuracy): September +.010 / +.022, December +.003 / +.138, pooled +.008 / +.023, late +.001 / −.025, October +.004 / +.082. New-holdings scores are unchanged by construction except where 2025 listings without owners enter the candidate set.

The October origin partly reversed `cold8` alone (IPO AUC −.022, interval excluding zero) while confirming its matching gain. The foreign term was the only extra feature that improved IPO AUC in both windows where earlier IPO owners exist (late +.011, October +.027), with matching unchanged. It was then combined with `cold8` and confirmed on October. Because October was used to choose the foreign term, the combined October result is not an untouched holdout.

Rejected: kernel ridge (`learned`) lowered IPO AUC in every window; BGE and E5 lowered pooled IPO AUC; lead banks, exchange and offer size were inert in the primary windows; state lowered pooled scores; ridge and signal-weight changes gave no consistent gain.

`make_vectors.py` reproduces `variants.build(..., "cold8_foreign")` exactly at every fold date and at the final cutoff. Tables at the end of this round (superseded by the fourth and fifth rounds): average correlation of manager rankings across the 44 target IPOs 0.956; issuer-specific share of score variance 0.049.

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | gte | 0.6498 [-0.0368, -0.0192] | 0.6917 [-0.0307, +0.0259] | 0.6133 [+0.0000, +0.0000] |
| September | gte_blend | 0.6623 [-0.0244, -0.0067] | 0.6876 [-0.0436, +0.0277] | 0.6133 [+0.0000, +0.0000] |
| September | learned | 0.6437 [-0.0501, -0.0132] | 0.6799 [-0.0631, +0.0270] | 0.6133 [+0.0000, +0.0000] |
| September | lead | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | foreign | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | exchange | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | state | 0.6560 [-0.0536, +0.0049] | 0.6316 [-0.1369, +0.0107] | 0.6133 [+0.0000, +0.0000] |
| September | offer | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | ridge_low | 0.6776 [-0.0003, +0.0005] | 0.6944 [-0.0030, +0.0040] | 0.6109 [-0.0061, +0.0012] |
| September | ridge_high | 0.6769 [-0.0017, +0.0001] | 0.6928 [-0.0053, +0.0025] | 0.6173 [-0.0012, +0.0099] |
| September | presence | 0.6686 [-0.0156, -0.0024] | 0.6850 [-0.0382, +0.0204] | 0.6077 [-0.0240, +0.0138] |
| September | history | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| September | buy_flow | 0.6776 [+0.0000, +0.0000] | 0.6938 [+0.0000, +0.0000] | 0.6133 [+0.0000, +0.0000] |
| December | gte | 0.6696 [-0.0291, -0.0149] | 0.6663 [-0.0729, +0.0715] | 0.6284 [+0.0000, +0.0000] |
| December | gte_blend | 0.6760 [-0.0241, -0.0080] | 0.7040 [-0.0303, +0.1348] | 0.6284 [+0.0000, +0.0000] |
| December | learned | 0.6507 [-0.0615, -0.0237] | 0.6272 [-0.1668, +0.0682] | 0.6284 [+0.0000, +0.0000] |
| December | lead | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | foreign | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | exchange | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | state | 0.6918 [-0.0264, +0.0364] | 0.7220 [-0.0556, +0.2045] | 0.6284 [+0.0000, +0.0000] |
| December | offer | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6284 [+0.0000, +0.0000] |
| December | ridge_low | 0.6923 [-0.0004, +0.0001] | 0.6843 [+0.0000, +0.0513] | 0.6274 [-0.0052, +0.0030] |
| December | ridge_high | 0.6922 [-0.0010, +0.0004] | 0.6700 [-0.0079, +0.0000] | 0.6280 [-0.0046, +0.0040] |
| December | presence | 0.6829 [-0.0229, -0.0003] | 0.7526 [+0.0182, +0.1762] | 0.6344 [-0.0156, +0.0273] |
| December | history | 0.6942 [-0.0006, +0.0041] | 0.6748 [+0.0000, +0.0130] | 0.6278 [-0.0054, +0.0040] |
| December | buy_flow | 0.6924 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6241 [-0.0285, +0.0194] |
| Pooled | gte | 0.6428 [-0.0321, -0.0182] | 0.6943 [-0.0333, +0.0194] | — |
| Pooled | gte_blend | 0.6527 [-0.0223, -0.0080] | 0.6947 [-0.0374, +0.0241] | — |
| Pooled | learned | 0.6363 [-0.0443, -0.0154] | 0.6728 [-0.0670, +0.0075] | — |
| Pooled | lead | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | foreign | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | exchange | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | state | 0.6541 [-0.0375, +0.0073] | 0.6614 [-0.1036, +0.0270] | — |
| Pooled | offer | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | ridge_low | 0.6678 [-0.0005, +0.0010] | 0.7020 [-0.0011, +0.0039] | — |
| Pooled | ridge_high | 0.6671 [-0.0014, -0.0000] | 0.6992 [-0.0053, +0.0014] | — |
| Pooled | presence | 0.6575 [-0.0159, -0.0047] | 0.6810 [-0.0486, +0.0064] | — |
| Pooled | history | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Pooled | buy_flow | 0.6677 [+0.0000, +0.0000] | 0.7007 [+0.0000, +0.0000] | — |
| Late | gte | 0.8838 [-0.0262, -0.0032] | 0.7156 [-0.0556, +0.0476] | 0.6455 [+0.0000, +0.0000] |
| Late | gte_blend | 0.8848 [-0.0221, -0.0025] | 0.7262 [-0.0556, +0.1111] | 0.6455 [+0.0000, +0.0000] |
| Late | learned | 0.8159 [-0.1713, -0.0239] | 0.5542 [-0.5000, +0.1667] | 0.6455 [+0.0000, +0.0000] |
| Late | lead | 0.9048 [+0.0015, +0.0147] | 0.7378 [-0.1667, +0.1250] | 0.6455 [+0.0000, +0.0000] |
| Late | foreign | 0.9083 [+0.0037, +0.0212] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | exchange | 0.9055 [+0.0037, +0.0133] | 0.7077 [-0.0556, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | state | 0.9044 [-0.0034, +0.0254] | 0.7209 [+0.0000, +0.0238] | 0.6455 [+0.0000, +0.0000] |
| Late | offer | 0.9052 [+0.0032, +0.0144] | 0.7169 [+0.0000, +0.0000] | 0.6455 [+0.0000, +0.0000] |
| Late | ridge_low | 0.8965 [-0.0025, +0.0008] | 0.7169 [+0.0000, +0.0000] | 0.6435 [-0.0072, +0.0047] |
| Late | ridge_high | 0.8970 [-0.0011, +0.0008] | 0.7169 [+0.0000, +0.0000] | 0.6483 [-0.0018, +0.0073] |
| Late | presence | 0.8870 [-0.0213, -0.0037] | 0.6931 [-0.1667, +0.0238] | 0.6542 [-0.0093, +0.0268] |
| Late | history | 0.8955 [-0.0059, +0.0019] | 0.7275 [-0.0476, +0.1111] | 0.6449 [-0.0099, +0.0090] |
| Late | buy_flow | 0.8971 [+0.0000, +0.0000] | 0.7169 [+0.0000, +0.0000] | 0.6483 [-0.0245, +0.0305] |

| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | gte | 0.6498 [-0.0368, -0.0192] | 0.6917 [-0.0307, +0.0259] | 0.6133 [+0.0000, +0.0000] |
| September | gte_blend | 0.6623 [-0.0244, -0.0067] | 0.6876 [-0.0436, +0.0277] | 0.6133 [+0.0000, +0.0000] |
| December | gte | 0.6696 [-0.0291, -0.0149] | 0.6663 [-0.0729, +0.0715] | 0.6284 [+0.0000, +0.0000] |
| December | gte_blend | 0.6760 [-0.0241, -0.0080] | 0.7040 [-0.0303, +0.1348] | 0.6284 [+0.0000, +0.0000] |
| Pooled | gte | 0.6428 [-0.0321, -0.0182] | 0.6943 [-0.0333, +0.0194] | — |
| Pooled | gte_blend | 0.6527 [-0.0223, -0.0080] | 0.6947 [-0.0374, +0.0241] | — |
| Late | gte | 0.8838 [-0.0262, -0.0032] | 0.7156 [-0.0556, +0.0476] | 0.6455 [+0.0000, +0.0000] |
| Late | gte_blend | 0.8848 [-0.0221, -0.0025] | 0.7262 [-0.0556, +0.1111] | 0.6455 [+0.0000, +0.0000] |

## Third round: supplied data only

The managers' full 13F portfolios were downloaded for research but are not used, pending confirmation that holdings outside the supplied file are allowed.

- IPO-buyer rule. Only the late window has earlier IPO ownership chronologically, so a leave-one-IPO-out check used the June 30 fit: each of the 22 IPOs was scored with past IPO buying measured from Sep and Dec ownership of the other 2025 IPOs. Current mix (profile + 0.75 past) 0.859; past alone 0.903 (19 of 22 IPOs better, paired 95% interval +0.028 to +0.063); profile weights 0.1 and 0.25 fell between. Variants: distinct-IPO count 0.902, a binary indicator 0.862. The late window agreed: 0.919 vs 0.899. Adopted as `cf_prop`: the profile is used only when no earlier IPO ownership is available, so every primary, pooled and October result is unchanged. The leave-one-out check uses later IPOs to predict earlier ones; it measures stability of IPO appetite, not strict chronology.
- Re-entry. In December, candidates the manager had reported earlier but not in the base report became new holdings at 26.5%, against 4.8% for other candidates. Fitting the twelve directions to training + w·std·previous gave new-holdings AUC gains at w=2 of +0.010 (Dec), +0.011 (late), +0.012 (October, interval excluding zero), but IPO matching fell by 0.036 in December and 0.043 in October. Keeping the basis fixed and re-projecting only stocks with owners kept the IPO tests unchanged but gained only +0.002 to +0.004. Not adopted.
- Peer weighting. A 3×3 grid of text weight (0.3, 0.5, 0.7) and text power (2, 3, 5) over September, December, pooled and October: the current 0.5 and 3 had mean IPO AUC 0.698 and pair accuracy 0.751; every alternative was within 0.006 or lower. Unchanged.

## Fourth round: full 13F reports (external data, confirmed allowed)

Data: each manager's complete 13F reports for 2024-12-31 to 2025-12-31 from EDGAR (199 managers; M195's CIK lists no filings), filtered to filing dates on or before 2026-03-02. Recent IPOs: 424B4 filers in 2023-2025 with no earlier 10-K, 10-Q, 20-F or 40-F, excluding SIC 6770; names matched to 13F issuer names by their first two distinctive words. Check: 31 of 33 supplied 2025 listings whose CUSIP was identifiable were recovered, with no false matches. `collect_portfolios.py --freeze` writes 2,335 IPO positions and 124,278 positions outside the 197 stocks into `external.parquet`.

Manager features alone, mean IPO AUC (September 16 IPOs / December 6 / October 6), using only reports filed by each decision date: earlier portfolio profile .624/.642/.639; distinct recent-IPO securities across reports .883/.895/.894; recent IPOs in latest report .878/.877/.877; recent-IPO value share .831/.828/.826; position count .587/.527/.529; turnover .713/.710/.428.

In the model (`hist` weights 0.5-6, then `aug` weights 0.25-2 on top of `hist0.75`), scores IPO AUC / pairs / new holdings:

| Window | cf_prop | hist0.75 | aug0.5 (adopted) | aug2 |
|---|---|---|---|---|
| September | .688/.716/.613 | .902/.716/.613 | .901/.715/.619 | .896/.654/.633 |
| December | .696/.810/.628 | .907/.810/.628 | .907/.796/.634 | .902/.746/.641 |
| Pooled | .675/.723/— | .903/.723/— | .903/.727/— | .896/.668/— |
| Late | .919/.692/.646 | .929/.692/.646 | .929/.673/.649 | .931/.656/.669 |
| October | .735/.755/.642 | .902/.755/.644 | .911/.787/.651 | .913/.673/.662 |

Adopted: IPO-buyer coordinate = 0.75 × standardized log distinct recent-IPO securities (24-month window); shared directions fitted to [fitted scores, 0.5-scaled other holdings]. The frozen builder differs from the research variant by at most 8e-4 because the freeze drops every CUSIP that matched a supplied holding; its scores are September .901/.715/.619, December .907/.796/.634, pooled .903/.726, late .929/.673/.649, October .912/.798/.651.

## Fifth round: fixes from an external review

- Missing full reports. M195's CIK has no EDGAR filing list, and M116, M146 and M169 had no full report filed by some early decision dates. They were counted as holding zero recent IPOs (standardized about −1.2) and given a spurious row in the other-holdings matrix. Now the IPO-appetite score is standardized among managers with a full report, managers without one get 0 (the average), and their other-holdings row is zero. Scores (IPO AUC / pairs / new holdings), before → after: September .9014/.7149/.6192 → .9008/.7150/.6193; December .9072/.7955/.6338 → .9065/.7955/.6338; pooled .9027/.7260 → .9019/.7271; late .9289/.6729/.6492 → .9289/.6729/.6489; October .9117/.7978/.6508 → .9116/.7866/.6510. Within noise; kept because a missing filing list carries no information about IPO appetite.
- Foreign/domestic term. The final tables have two owned foreign 2025 IPOs, below the three-peer minimum, so the term adds a domestic-IPO tilt to the 39 domestic 2026 listings and nothing to the 5 foreign ones. The backtests that selected it were in the same position; design.md now says so. Unchanged.
- Industry vs text in the earlier-IPO peer term (`industry + text` lets industry, up to 7, outweigh cubed text cosine). Scaling industry by 1/7, normalizing each kernel by column, or text only (late / October, the only windows where the term is active): IPO AUC .9283/.9131, .9321/.9112, .9275/.9125 against .9289/.9116; pairs .6796/.7812, .7021/.7806, .6667/.7715 against .6729/.7866. Not adopted. On the final tables the issuer-specific part (directions 1-12) of the six SIC 2834 listings correlates at 0.909, against 0.863 across all 44.
- Centered encoder embeddings. Raw BGE cosine between different filings has median 0.605, so cubed cosine weights peers almost uniformly. Subtracting the mean embedding of known issuers helped: on the second-round base, pooled IPO AUC / pairs were BGE .6454/.6984 raw against .6670/.6824 centered, and centered E5 .6796/.6946 against word counts .6677/.7007. Inside the final model, centered E5 against word counts: September .9010/.6960 vs .9008/.7150; December .9014/.8349 vs .9065/.7955; pooled .9009/.7258 vs .9019/.7271; late .9245/.7275 vs .9289/.6729; October .9089/.8465 vs .9116/.7866. Gains appear only on the overlapping Q4 issuers and not on the larger September or pooled sets, so word counts stay.
- Padding radius lowered from 100 to 10. Every investor's and every stock's ranking is identical; cosines are 100 times larger.
- Code. The retired portfolio profile moved to `historical_models.py`; the research variants read the frozen positions from `external.parquet` and reproduce `make_vectors.py` exactly. New tests: the form field in the leakage and query-independence tests, distinct vectors for all 2026 listings, and neutral scores for managers without a full report.

Final tables: September .9008/.7150/.6193; December .9065/.7955/.6338; pooled .9019/.7271; late .9289/.6729/.6489; October .9116/.7866/.6510. Across the 44 target IPOs, average correlation of manager scores 0.937; issuer-specific share of variance 0.073.

## Sixth round: chronological provenance and Test 2

The offline freeze now stores the date evidence for each CUSIP exclusion and each
IPO identity match. The SEC collector uses server-side date limits. Exact 424B4
accessions were backfilled from already cached, date-bounded index results.
No new SEC requests were sent during this round. Full 13F inputs cover quarter-ends
from December 2024 to December 2025 and the latest retained report became public
February 27, 2026.

An alias from a later 13F can first be used when that alias has been published.
The audit found two bad name-only links during development. A stale McGraw-Hill
alias on an older security looked like the newer McGraw Hill IPO. An unrelated
Hong Kong exchange matched a pharmaceutical issuer via the first two words.
Both were removed by checking for earlier ownership and requiring compatible
normalized names. A fixed-seed spot-check of 18 distinct retained issuers found no
obvious mismatch between their 13F names and dated prospectus-index names. The
freeze contains 2,428 recent-IPO position rows and 143 distinct IPO issuers.
No target 2026 CIK appears among those issuers.

Against 8a1ceb4, the corrected data moved September, December and pooled IPO AUC
by -0.0008, +0.0028 and -0.0009. Their paired 95% change intervals were
[-0.0022, +0.0005], [+0.0012, +0.0046] and [-0.0020, +0.0002].
Pair accuracy was unchanged to four decimals in both primary quarters and
improved by 0.0002 in the pooled check. New-holdings moves were below 0.0002.

Test 2 candidates estimate each manager's excess ownership of past IPOs over
that manager's general IPO breadth. Peers get two extra units of weight for an
exact SIC match on top of the two-digit match, with six units of shrinkage.
The effect is projected onto the same leading eight directions and changes only
stocks without owners. `sector_half` and `sector_full` add weights 0.5 and 1.
`first_quarter` adds weight 0.5 and uses only holdings from an earlier IPO's
actual first quarter-end. `sector_only` replaces the existing peer estimate.
Cells give scores followed by paired 95% intervals for the change from the
audited baseline. The intervals are pointwise and the later windows reuse some
December IPOs.


| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | baseline | 0.8999 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | sector_half | 0.9004 [-0.0015, +0.0026] | 0.6962 [-0.0467, +0.0060] | 0.6193 [+0.0000, +0.0000] |
| September | sector_full | 0.8987 [-0.0058, +0.0030] | 0.6707 [-0.0976, +0.0067] | 0.6193 [+0.0000, +0.0000] |
| September | first_quarter | 0.8999 [-0.0016, +0.0015] | 0.7189 [-0.0104, +0.0245] | 0.6193 [+0.0000, +0.0000] |
| September | sector_only | 0.8868 [-0.0249, -0.0035] | 0.5528 [-0.2369, -0.0825] | 0.6193 [+0.0000, +0.0000] |
| December | baseline | 0.9093 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | sector_half | 0.9088 [-0.0094, +0.0071] | 0.7659 [-0.1222, +0.0672] | 0.6338 [+0.0000, +0.0000] |
| December | sector_full | 0.9059 [-0.0198, +0.0101] | 0.7308 [-0.1905, +0.0566] | 0.6338 [+0.0000, +0.0000] |
| December | first_quarter | 0.9087 [-0.0109, +0.0081] | 0.8362 [-0.0385, +0.1212] | 0.6338 [+0.0000, +0.0000] |
| December | sector_only | 0.9019 [-0.0194, +0.0039] | 0.6471 [-0.4222, +0.2037] | 0.6338 [+0.0000, +0.0000] |
| Pooled | baseline | 0.9010 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |
| Pooled | sector_half | 0.9011 [-0.0015, +0.0018] | 0.7079 [-0.0402, -0.0020] | — |
| Pooled | sector_full | 0.8991 [-0.0057, +0.0018] | 0.6866 [-0.0788, -0.0067] | — |
| Pooled | first_quarter | 0.9006 [-0.0021, +0.0011] | 0.7224 [-0.0200, +0.0084] | — |
| Pooled | sector_only | 0.8893 [-0.0202, -0.0047] | 0.5518 [-0.2535, -0.1037] | — |

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | baseline | 0.9136 [+0.0000, +0.0000] | 0.7866 [+0.0000, +0.0000] | 0.6509 [+0.0000, +0.0000] |
| October | first_quarter | 0.9143 [-0.0042, +0.0047] | 0.7650 [-0.1746, +0.0825] | 0.6511 [+0.0000, +0.0007] |
| Late | baseline | 0.9297 [+0.0000, +0.0000] | 0.6729 [+0.0000, +0.0000] | 0.6489 [+0.0000, +0.0000] |
| Late | first_quarter | 0.9264 [-0.0117, +0.0023] | 0.6987 [-0.0952, +0.2500] | 0.6489 [+0.0000, +0.0000] |

No candidate improved pooled matching. First-quarter ownership gave the
strongest December point estimate (+0.041), with a paired interval
[-0.039, +0.121]. It declined on the pooled and October windows. The audited
submission keeps the original peer method. Recent-IPO appetite alone scored
0.883 for pooled investor ranking and 0.500 for matching.

The pooled baseline scores 0.581 on the 17 pairs sharing a two-digit SIC and
0.739 on the 213 pairs with different prefixes. The first-quarter variant moves
those scores to 0.615 and 0.731. Same-industry pairs are a clearer weakness, but
the small subgroup offers little evidence for adopting the variant.

### Preliminary runs before the name checks were complete

These runs used prototype matches and were replaced by the audited comparisons.
They were used to diagnose the input processing, with no model adopted from them.

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | baseline | 0.9009 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | sector_half | 0.9011 [-0.0017, +0.0020] | 0.6941 [-0.0491, +0.0041] | 0.6193 [+0.0000, +0.0000] |
| September | sector_full | 0.8995 [-0.0059, +0.0028] | 0.6682 [-0.0974, +0.0024] | 0.6193 [+0.0000, +0.0000] |
| September | first_quarter | 0.9007 [-0.0018, +0.0014] | 0.7186 [-0.0073, +0.0211] | 0.6193 [+0.0000, +0.0000] |
| September | sector_only | 0.8862 [-0.0254, -0.0059] | 0.5442 [-0.2468, -0.0912] | 0.6193 [+0.0000, +0.0000] |
| December | baseline | 0.9087 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | sector_half | 0.9103 [-0.0041, +0.0072] | 0.7891 [-0.1222, +0.1030] | 0.6338 [+0.0000, +0.0000] |
| December | sector_full | 0.9083 [-0.0113, +0.0106] | 0.7668 [-0.1889, +0.0949] | 0.6338 [+0.0000, +0.0000] |
| December | first_quarter | 0.9096 [-0.0060, +0.0079] | 0.8603 [+0.0000, +0.1342] | 0.6338 [+0.0000, +0.0000] |
| December | sector_only | 0.9046 [-0.0160, +0.0059] | 0.6856 [-0.4167, +0.2182] | 0.6338 [+0.0000, +0.0000] |
| Pooled | baseline | 0.9021 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |
| Pooled | sector_half | 0.9020 [-0.0015, +0.0014] | 0.7094 [-0.0396, +0.0003] | — |
| Pooled | sector_full | 0.9006 [-0.0050, +0.0017] | 0.6874 [-0.0790, -0.0059] | — |
| Pooled | first_quarter | 0.9018 [-0.0016, +0.0010] | 0.7258 [-0.0141, +0.0108] | — |
| Pooled | sector_only | 0.8892 [-0.0209, -0.0060] | 0.5503 [-0.2548, -0.1021] | — |

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | baseline | 0.9009 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | sector_half | 0.9011 [-0.0017, +0.0020] | 0.6941 [-0.0491, +0.0041] | 0.6193 [+0.0000, +0.0000] |
| September | sector_full | 0.8995 [-0.0059, +0.0028] | 0.6682 [-0.0974, +0.0024] | 0.6193 [+0.0000, +0.0000] |
| September | first_quarter | 0.9007 [-0.0018, +0.0014] | 0.7186 [-0.0073, +0.0211] | 0.6193 [+0.0000, +0.0000] |
| September | sector_only | 0.8862 [-0.0254, -0.0059] | 0.5442 [-0.2468, -0.0912] | 0.6193 [+0.0000, +0.0000] |
| December | baseline | 0.9087 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | sector_half | 0.9103 [-0.0041, +0.0072] | 0.7891 [-0.1222, +0.1030] | 0.6338 [+0.0000, +0.0000] |
| December | sector_full | 0.9083 [-0.0113, +0.0106] | 0.7668 [-0.1889, +0.0949] | 0.6338 [+0.0000, +0.0000] |
| December | first_quarter | 0.9096 [-0.0060, +0.0079] | 0.8603 [+0.0000, +0.1342] | 0.6338 [+0.0000, +0.0000] |
| December | sector_only | 0.9046 [-0.0160, +0.0059] | 0.6856 [-0.4167, +0.2182] | 0.6338 [+0.0000, +0.0000] |
| Pooled | baseline | 0.9021 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |
| Pooled | sector_half | 0.9020 [-0.0015, +0.0014] | 0.7094 [-0.0396, +0.0003] | — |
| Pooled | sector_full | 0.9006 [-0.0050, +0.0017] | 0.6874 [-0.0790, -0.0059] | — |
| Pooled | first_quarter | 0.9018 [-0.0016, +0.0010] | 0.7258 [-0.0141, +0.0108] | — |
| Pooled | sector_only | 0.8892 [-0.0209, -0.0060] | 0.5503 [-0.2548, -0.1021] | — |

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | baseline | 0.9128 [+0.0000, +0.0000] | 0.7866 [+0.0000, +0.0000] | 0.6509 [+0.0000, +0.0000] |
| October | first_quarter | 0.9143 [-0.0014, +0.0039] | 0.8033 [-0.0437, +0.0848] | 0.6511 [+0.0000, +0.0007] |
| Late | baseline | 0.9295 [+0.0000, +0.0000] | 0.6729 [+0.0000, +0.0000] | 0.6489 [+0.0000, +0.0000] |
| Late | first_quarter | 0.9263 [-0.0115, +0.0023] | 0.6987 [-0.0952, +0.2500] | 0.6489 [+0.0000, +0.0000] |
