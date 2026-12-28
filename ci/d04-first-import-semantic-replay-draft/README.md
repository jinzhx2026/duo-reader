# D04 recorded-command semantic replay (dormant, read-only)

Source freeze f431a838ce654f181d3725902a3653be1ffb1e44 / tree 018dcbe5bd80ebd69d77b2c241b7540ffd864d1c. Exact lifecycle source map ed562b493a6b163adf1488f4a3634179ccb848c07691b5e40a8dc53907ac8308, 134 inputs. The expected identity must come from a future authenticated actual build/lifecycle: source commit/map, exact Native/Host/probe source hashes, chosen case/lease/UUID, creation and start bracket, one scoped probe path, three actual binary and plugin/probe digests. This module validates the expected digest shapes and source manifest; it does not establish actual binary bytes. It never opens command-reported filesystem paths, runs a native command, signs, uploads or creates a receipt. No P0 approval workaround.

A read-only sentinel namespace reuses the existing exact Native uid, row and proc_result parsers. Exact 69 completed host commands: prior inventory/create/after sole UUID delta (3); Booted constructor inventory, runtime/model and six containers (9); fresh preflight inventory and six containers (7); five authority rounds each checking inventory, six unchanged paths and three ordered raw kernel probes (50). Require unchanged lexical canonical container/executable scope and distinct same PID/start tuples, exact case/clock and source, no missing, failed, extra or invented outputs. Optional explicit cleanup command scope validates same owned UUID, distinct already-Shutdown versus explicit shutdown, exact delete and final absence. This remains command-only evidence, not a full cleanup receipt.

Outputs are bounded non-sensitive counts and scope; all filesystemMetadataReplayed, binaryBytesReplayed, hostStateACKReplayed, actualXCTestReplayed, originalMediaReplayed, nativeAccepted and receiptCreated remain false. A synthetic record is not actual authority. Actual signed build, raw filesystem metadata and binary bytes, callback/state/ACK, original video/PTS, real native summary and strict cleanup, independent optical review and encrypted receiver remain separate. No raw path or stream is printed.

Offline test in a private working tree:

    PYTHONDONTWRITEBYTECODE=1 python -B ci/d04-first-import-semantic-replay-draft/test_replay.py "$PWD" -v

The test fixtures deliberately use synthetic records and actual exact source reconstruction only; no actual simulator, Device/OS command, user files, account, network transfer or cloud test.
