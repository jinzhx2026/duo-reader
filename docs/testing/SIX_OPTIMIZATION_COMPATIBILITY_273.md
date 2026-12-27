# Six independent optimization candidates · read-only compatibility review

Official source freeze 226cae75d6d1144993e5d08d6ae1812d5e6ab1ea /
8d56ac14549d661157cc9c097b18ba10463f800d. Read exact Git objects only.
Actual prior36 map 29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f,
actual activation 78e94919ff2500b96f36e271248faf99b0763621;
future42 map 3304e1f18cef9161511df6362efb50b56ddfdf0320ee99ab963505a006c86583.
Actual36 map read from frozen E07 Character manifest oldMap; future42 from
frozen consolidation manifest finalMap. No fixture rerun, patch application,
source merge, actual Mac, new compile runner or workflow, remote change.

## Path compatibility

Hash labels below are SHA256 of exact full file bytes (not Git object IDs).
"Same" means exact old hash matches candidate prerequisite. "Not audited"
means existing formal source outside these changed-path maps; not an absence
of the app file. No candidate pair within these six shares a modified path.

| Candidate / path | Exact prerequisite | Actual36 | Future42 | Exact candidate postimage |
|---|---|---|---|---|
| B10 ClosingJacket | 9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb (formal) | not audited, formal path same | not audited, formal same | 6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7 |
| C LampSettings | 5da9baea3de96b7fffbec278d5d47ddeabfba6224f9ac9b2503ddd3e0e84d0ce | same | e5198ef70aea4133968a1df469faf0996f57fcf2eeffc541795c4222bfc24136 (A06 precision), needs approved pair postimage | 7db093a033bb0f90a4c9b46320e8fb027646f9f45852879b843fdd5b2c70e202 standalone; c6430752adfdb429640c57083eea2cbb70a5fd2fbdbad6b9f7612789edea1bdd pair with A06 |
| D10 CollectionStore | cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41 | same | same | d8fa78418d6ef9b7175dc5a8e7ee22f609fbfd42e0a76ee50d331a5265ab43a6 |
| E07 AtlasCard | 9c4bd43f801ef2334327060da8a38797f26e57c176c597f23bcefc0ad70fc737 | same | same | 5dc5b7e557671ce271b7265f147ab42d0e8d9be54bea01384eee1cb82dc15a02 |
| E07 LocalInsightRequest | d334319511cfcbd2875f6319af81f719210dbe6b9058a8b43e6577e0e5155bfa (Character successor) | 3edca6c801edd1fc136851c8bc84672f039e01864bd285bf4642b2132a114212 (Character prerequisite not applied) | same actual36 | 9885c28514854f0695f07a26cb0f72e41b5395c5ac100622d432f9a282a75d1f |
| F03 CollectionPassages | 6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0 | same | same | 37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68 |
| F03 PassageIndex | 96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e | same | same | 8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d |
| A09 diagnostic ContinuousReader | 1207f69f9c35a9315ce18b2ac5bac790c4c8a2b360624455f5bd1e7a85fcde49 formal | b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757 incompatible direct apply | same actual36 | fa7d2197fdcb7f05b34db54e38e4db6272767be7b48238aa36cb3aedc3a2b6f8 formal-only |
| A09 diagnostic SpreadReader | 2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0 formal | 14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde incompatible direct apply | 5b29b8eea056e4f0fa2cb6a8b7473de66eb6ef347a53cf7f6ea55e9026421292 incompatible direct apply | b15647c2c98a1416315903324257be3038b36921cf8b3334fa9e48a0e23b925e formal-only |
| A09 new diagnostic helper ContinuousTailAudit | absent on formal, actual36 and future42 | absent | absent | 9b60961ac0c23d9837b8ca3bc49fe34c5e8d2b1bb004411da22ef56a644fedb4 |

A09 also uses ReaderLayout/ReadingRecord whose diagnostic formal pins differ
from actual36/42 (ReaderLayout formal bbbb19ec…7e54 vs actual 66208d47…ac06;
ReadingRecord formal 40c79d55…2061 vs actual fc424bc9…5f6). Prior formal fixed
A09 pair commutation post55ea36ee…4390 is *not* a proof against actual42.
Keep measurement helper entirely out of production. Its standalone CoreText
host tests may precede isolated future diagnosis; actual native proof/overlay
proof remain separate.

C's ReadingLamp a3ce55fb5a9d114f7dadff285f9264b157e3749366995b0c81ec3c3bd93f9e34
and StudioPlayer 00b0a2c2dbb45043142927b1db26e065cb199afa640816cfd05ebab1ef34f8cb
are exact unchanged on both maps. C edits audition handlers around line163;
A06 edits a helper around312 and service desk brightness around476. Root independently verified both patch orders identical at
c6430752adfdb429640c57083eea2cbb70a5fd2fbdbad6b9f7612789edea1bdd,
removing C returns exact A06. Record that pair on future42, not an overwrite
with standalone C bytes. This matrix did not reapply either patch. B10 shares ClosingJacket with dormant
ci/shared-return-candidates/closing-jacket.patch (not part of either mapped
baseline); do not stack that unrelated candidate without another review.

D10 depends on ArchiveRecoveryPlan
e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f unchanged in
both maps. Its startup/generic change guards leave all source/index calls and
archive/recover/purge/import functions after func url byte-identical. F03
changes worker/index internals only and preserves its CollectionStore-facing
API and original parsing/trust contract; ImportedBook
160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03 exact in
both maps. Thus no direct D10/F03 source overlap or obvious API conflict, but
their independent behavioral tests remain required.

E07 prior Character candidate changes only LocalInsightRequest from 3edca6…
to d33431…, map9a19258af5c49bd71a1dc05d6e4a1da2f5bc6f0e3b79a1afe043caccc0a25e7e;
its AtlasCard stays9c4bd4…, so prompt follows Character exactly, without an
E05/F05 graph-source overlap. Existing strict36 Character runner is separate;
do not count the prompt fixture as a rerun or proxy for that earlier boundary.

## Future independent compile options (not generated)

1. On actual36, B10 + C + D10 + F03 have five mutually disjoint changed
   product paths. B10 introduces one additional audited existing App source:
   prospective 37-path scope (36App + 1XCTest). If grouping desirable, only
   F03 ColdCountCheck is a newly supplied genuine Swift host; B10/C/D10
   source projections aren't independent Swift tests, don't manufacture host
   successes. Keep each source exact, original separate acceptance tests,
   actual App/Share/XCTest strict compile and plist/filelist checks. D10 and
   F03 may be split if failure-localization preferred (D10 same36, F03 same36).
2. E07 Character then prompt, separately on actual36: both same36 scopes
   (35App+1XCTest), strict compile on final prompt state only after correctly
   binding the predecessor; actual new host for prompt is the supplied
   PromptAdmissionTests on full LocalInsightRequest. Character existing
   candidate has an already prepared independent strict36 runner; if the
   precise earlier fixture has actual evidence by then, do not rerun it.
   If not, report both independently and retain order. Consent, supported
   local model/zh-Hans and actual device behavior are later independent.
3. A09 measurement-only compile diagnostic remains a distinct formal-source
   candidate; only its actual CoreText host is new, no false Duo or visual
   claim. Before app diagnostic on prepared actual36/42 obtain distinct
   reviewed source composition including changed support paths; no auto-merge.
4. A later reviewed future42 successor combining the five production
   optimizations would logically audit 43 paths (42App+1XCT, B10 new audit),
   provided the separate A06/C pair and Character prerequisite are explicitly
   bound. This is a count of planned source scope only; no new map or merge
   created here. Keep historic source maps frozen and review cross-feature
   behavior after actual independent gates; no one-run substitute for UI.

Actual source compatibility is necessary, not sufficient for compilation,
native functional acceptance, original recording or device proof. No changes
to formal product, existing 42 recipe, workflows or remote repository.
