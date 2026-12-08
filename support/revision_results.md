# Revised HW4 backtest results

The selected revision blends a ridge prediction learned from dated E5 text embeddings with the existing cold-start score. The blend is 35% fitted text/sector score and 65% peer score. These are retrospective development comparisons. Confirmation windows overlap the same small set of 2025 IPOs. All deltas are paired 95% bootstrap intervals and no hidden 2026 holdings were used.

## Full comparison against the published model

### Initial chronological comparison

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| September | baseline | 0.8999 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | content_tail | 0.8976 [-0.0049, -0.0001] | 0.7020 [-0.0353, +0.0110] | 0.6193 [+0.0000, +0.0000] |
| September | content_residual | 0.9012 [-0.0022, +0.0049] | 0.7287 [-0.0232, +0.0555] | 0.6193 [+0.0000, +0.0000] |
| September | temporal_warm_25 | 0.8999 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6188 [-0.0098, +0.0083] |
| September | temporal_warm_50 | 0.8999 [+0.0000, +0.0000] | 0.7150 [+0.0000, +0.0000] | 0.6148 [-0.0225, +0.0128] |
| December | baseline | 0.9093 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | content_tail | 0.9095 [-0.0028, +0.0032] | 0.7561 [-0.1234, +0.0304] | 0.6338 [+0.0000, +0.0000] |
| December | content_residual | 0.9083 [-0.0111, +0.0080] | 0.7988 [-0.0771, +0.0685] | 0.6338 [+0.0000, +0.0000] |
| December | temporal_warm_25 | 0.9093 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6281 [-0.0133, +0.0013] |
| December | temporal_warm_50 | 0.9093 [+0.0000, +0.0000] | 0.7955 [+0.0000, +0.0000] | 0.6258 [-0.0249, +0.0080] |
| Pooled | baseline | 0.9010 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |
| Pooled | content_tail | 0.8997 [-0.0034, +0.0008] | 0.7142 [-0.0320, +0.0068] | — |
| Pooled | content_residual | 0.9020 [-0.0028, +0.0046] | 0.7383 [-0.0202, +0.0438] | — |
| Pooled | temporal_warm_25 | 0.9010 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |
| Pooled | temporal_warm_50 | 0.9010 [+0.0000, +0.0000] | 0.7273 [+0.0000, +0.0000] | — |

### Additional decision dates

| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |
|---|---|---:|---:|---:|
| October | baseline | 0.9136 [+0.0000, +0.0000] | 0.7866 [+0.0000, +0.0000] | 0.6509 [+0.0000, +0.0000] |
| October | content_residual | 0.9148 [-0.0065, +0.0086] | 0.8456 [-0.0758, +0.1821] | 0.6503 [-0.0016, +0.0003] |
| October | temporal_warm_25 | 0.9136 [+0.0000, +0.0000] | 0.7866 [+0.0000, +0.0000] | 0.6479 [-0.0111, +0.0056] |
| Nov 15 | baseline | 0.9294 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | content_residual | 0.9288 [-0.0061, +0.0051] | 0.7093 [-0.0238, +0.2500] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | temporal_warm_25 | 0.9294 [+0.0000, +0.0000] | 0.6716 [+0.0000, +0.0000] | 0.6510 [-0.0060, +0.0111] |
| June | baseline | — | — | 0.6111 [+0.0000, +0.0000] |
| June | content_residual | — | — | 0.6111 [+0.0000, +0.0000] |
| June | temporal_warm_25 | — | — | 0.6068 [-0.0155, +0.0068] |

### Final sensitivity compared against the 35% E5 blend

| Window | Method | IPO investor AUC | IPO matching | New-holding AUC |
|---|---|---:|---:|---:|
| September | released | 0.8999 [-0.0049, +0.0022] | 0.7150 [-0.0555, +0.0232] | 0.6193 [+0.0000, +0.0000] |
| September | e5_35 | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | e5_20 | 0.9006 [-0.0023, +0.0011] | 0.7289 [-0.0208, +0.0199] | 0.6193 [+0.0000, +0.0000] |
| September | e5_50 | 0.9007 [-0.0017, +0.0009] | 0.7254 [-0.0196, +0.0128] | 0.6193 [+0.0000, +0.0000] |
| September | e5_gte | 0.9000 [-0.0023, -0.0002] | 0.7194 [-0.0330, +0.0120] | 0.6193 [+0.0000, +0.0000] |
| September | popular_24 | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6211 [-0.0030, +0.0066] |
| September | popular_33 | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6251 [-0.0020, +0.0143] |
| September | recent_buyer_prior | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| December | released | 0.9093 [-0.0080, +0.0111] | 0.7955 [-0.0685, +0.0771] | 0.6338 [+0.0000, +0.0000] |
| December | e5_35 | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | e5_20 | 0.9081 [-0.0036, +0.0039] | 0.8271 [+0.0000, +0.0741] | 0.6338 [+0.0000, +0.0000] |
| December | e5_50 | 0.9087 [-0.0035, +0.0041] | 0.8086 [-0.0776, +0.1664] | 0.6338 [+0.0000, +0.0000] |
| December | e5_gte | 0.9077 [-0.0029, +0.0014] | 0.8186 [-0.0069, +0.0675] | 0.6338 [+0.0000, +0.0000] |
| December | popular_24 | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6344 [-0.0026, +0.0041] |
| December | popular_33 | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6352 [-0.0053, +0.0086] |
| December | recent_buyer_prior | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6374 [-0.0081, +0.0159] |
| Pooled | released | 0.9010 [-0.0046, +0.0028] | 0.7273 [-0.0438, +0.0202] | — |
| Pooled | e5_35 | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | e5_20 | 0.9015 [-0.0022, +0.0013] | 0.7394 [-0.0151, +0.0162] | — |
| Pooled | e5_50 | 0.9015 [-0.0016, +0.0008] | 0.7388 [-0.0145, +0.0190] | — |
| Pooled | e5_gte | 0.9007 [-0.0021, -0.0004] | 0.7314 [-0.0230, +0.0077] | — |
| Pooled | popular_24 | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | popular_33 | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | recent_buyer_prior | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |

### Sensitivity on additional decision dates

| Window | Method | IPO investor AUC | IPO matching | New-holding AUC |
|---|---|---:|---:|---:|
| October | e5_35 | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6503 [+0.0000, +0.0000] |
| October | e5_20 | 0.9153 [-0.0024, +0.0037] | 0.8340 [-0.0741, +0.0325] | 0.6504 [-0.0002, +0.0005] |
| October | e5_50 | 0.9145 [-0.0052, +0.0036] | 0.8460 [-0.0824, +0.1154] | 0.6504 [-0.0005, +0.0011] |
| October | popular_24 | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6511 [-0.0060, +0.0077] |
| October | popular_33 | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6478 [-0.0206, +0.0119] |
| October | recent_buyer_prior | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6480 [-0.0174, +0.0123] |
| Nov 15 | e5_35 | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | e5_20 | 0.9293 [-0.0019, +0.0029] | 0.6978 [-0.1250, +0.0556] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | e5_50 | 0.9276 [-0.0028, +0.0003] | 0.7629 [+0.0000, +0.2500] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | popular_24 | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6514 [-0.0023, +0.0081] |
| Nov 15 | popular_33 | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6470 [-0.0143, +0.0093] |
| Nov 15 | recent_buyer_prior | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6546 [-0.0062, +0.0188] |
| June | e5_35 | — | — | 0.6111 [+0.0000, +0.0000] |
| June | e5_20 | — | — | 0.6111 [+0.0000, +0.0000] |
| June | e5_50 | — | — | 0.6111 [+0.0000, +0.0000] |
| June | popular_24 | — | — | 0.6090 [-0.0099, +0.0056] |
| June | popular_33 | — | — | 0.6055 [-0.0179, +0.0056] |
| June | recent_buyer_prior | — | — | 0.6111 [+0.0000, +0.0000] |

The pooled matching improvement was 0.011, paired interval [-0.0202, +0.0438], with matching gains on all five IPO windows tested. The 17 same-prefix SIC pairs improved from 0.5814 to 0.6402. On the 213 cross-prefix pairs the score improved from 0.7390 to 0.7462. The separate June new-holdings check stayed at 0.6111. The 0.24 and 0.33 popularity multipliers and the recent-buyer prior failed to improve consistently across the additional windows, so the popularity multiplier stays at 0.15.

## Existing-stock improvement

Each interval below is a paired 95% bootstrap difference from the selected E5-blend model. The winning variant uses a separate SVD of row-normalized report history to rescore stocks with owners. It preserves the manager vectors and the ownerless stock vectors exactly. An outside-portfolio nearest-profile fit was also tested and rejected. The direct 65% signal beats the 35% signal on all five warm-stock checks.

### Primary and pooled windows

| Window | Variant | IPO AUC | IPO matching | New holdings |
|---|---|---:|---:|---:|
| September | base | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6193 [+0.0000, +0.0000] |
| September | svd_project35 | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6293 [-0.0018, +0.0215] |
| September | svd_project65 | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6412 [+0.0045, +0.0388] |
| September | svd_separate | 0.9036 [+0.0002, +0.0047] | 0.7354 [-0.0088, +0.0212] | 0.6166 [-0.0255, +0.0197] |
| September | outside_loo | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6057 [-0.0292, +0.0008] |
| September | svd_outside | 0.9012 [+0.0000, +0.0000] | 0.7287 [+0.0000, +0.0000] | 0.6345 [+0.0008, +0.0279] |
| December | base | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6338 [+0.0000, +0.0000] |
| December | svd_project35 | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6439 [-0.0001, +0.0202] |
| December | svd_project65 | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6502 [-0.0019, +0.0342] |
| December | svd_separate | 0.9095 [-0.0007, +0.0031] | 0.8428 [-0.0198, +0.1176] | 0.6413 [-0.0118, +0.0265] |
| December | outside_loo | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6114 [-0.0356, -0.0101] |
| December | svd_outside | 0.9083 [+0.0000, +0.0000] | 0.7988 [+0.0000, +0.0000] | 0.6419 [-0.0035, +0.0199] |
| Pooled | base | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | svd_project35 | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | svd_project65 | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | svd_separate | 0.9035 [-0.0002, +0.0033] | 0.7449 [-0.0070, +0.0208] | — |
| Pooled | outside_loo | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |
| Pooled | svd_outside | 0.9020 [+0.0000, +0.0000] | 0.7383 [+0.0000, +0.0000] | — |

### Additional decision dates and the June outcome

| Window | Variant | IPO AUC | IPO matching | New holdings |
|---|---|---:|---:|---:|
| October | base | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6503 [+0.0000, +0.0000] |
| October | svd_project65 | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6617 [-0.0082, +0.0327] |
| October | svd_project35 | 0.9148 [+0.0000, +0.0000] | 0.8456 [+0.0000, +0.0000] | 0.6595 [-0.0032, +0.0230] |
| October | svd_separate | 0.9143 [-0.0034, +0.0015] | 0.8340 [-0.0847, +0.0621] | 0.6549 [-0.0187, +0.0289] |
| Nov 15 | base | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6484 [+0.0000, +0.0000] |
| Nov 15 | svd_project65 | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6716 [+0.0016, +0.0460] |
| Nov 15 | svd_project35 | 0.9288 [+0.0000, +0.0000] | 0.7093 [+0.0000, +0.0000] | 0.6631 [+0.0023, +0.0271] |
| Nov 15 | svd_separate | 0.9278 [-0.0037, +0.0018] | 0.6961 [-0.1250, +0.1250] | 0.6599 [-0.0105, +0.0338] |
| June | base | — | — | 0.6111 [+0.0000, +0.0000] |
| June | svd_project65 | — | — | 0.6252 [-0.0120, +0.0401] |
| June | svd_project35 | — | — | 0.6155 [-0.0109, +0.0197] |
| June | svd_separate | — | — | 0.6005 [-0.0419, +0.0207] |

Retained variant: svd_project65. Subgroup and confirmation results use the same chronology. December and two of the follow-up windows reuse the December outcome quarter.
