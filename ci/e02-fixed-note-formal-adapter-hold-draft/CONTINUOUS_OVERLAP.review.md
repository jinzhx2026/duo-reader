# Fixed and continuous held note adapters: composition review

Source at fe24ffc3f6af297906955b5c68dc6634c41360f9, both excluded reviews: fixed recipe ebeedd87de5482ba845e026520d24b9f26131429; continuous e9b0c2aa81467c282f89a5e6274ec31ca9b5740e. Matching stock SpreadReader 744cebd38fe9bdef75637e9a1d498727c0052a25, ReaderScreen 407216f2160bffe7c68f966f095d2d1c977b1992, ReadingNote fda1448452e203b3c16af12a23a6a03a5f157586, ContinuousReader aa16a281c5832595776c5cbf9b1568ab05bed790. Fixed 19 exact edits (2/9/8), continuous 20 (2/2/8/8), both individually unique per peer review. Root independently compared exact before/after pairs. 14 shared anchors: 8 divergent after, six identical after. No stacking.

| File | Fixed edit # / Continuous edit # | Result |
|---|---|---|
| SpreadReader | none | Two independent edits apiece |
| ContinuousReader | none / 1–2 | Separate continuous path |
| ReaderScreen | 1/1, 2/2, 6/5, 7/6, 8/8, 9/7 | All six different after |
| ReadingNote | 1/1, 3/3 | Two different after |
| ReadingNote | 2/2, 4/4, 5/5, 6/6, 7/7, 8/8 | Six same after; must not duplicate |

Individual sequential recipes can move anchors: peer observed fixed→continuous missing C2/5/6/7 ReaderScreen, continuous→fixed missing F2/6/7/9; ReadingNote second recipe either order missing 1/2/4/5/7 and can duplicate same status, disabled and initializer effects. Do not skip missing anchors or concatenate. Fixed F9 allows old editQuote only continuous while C7 allows only fixed: incompatible both-routes fallback. Neither old fallback is allowed in the future approved gesture path. Continuous C6 drops leaf-sized geometry that fixed F7 preserves; choose uniform intended geometry explicitly for spread/stacked/compact. Single common presentation enum with typed fixed/continuous action cases, one matching root-nominated ticket; shared editor display, save/delete intent and status, route-specific adapter dispatch; one hit/accessibility gate, layout/motion and cancel lifecycle, no duplicate overlays or raw legacy write. All old unrelated writers still need common fence before activating either port. Retain compile exclusions/HOLD. No new Swift patch, no actual root/storage or UI build in this review.
