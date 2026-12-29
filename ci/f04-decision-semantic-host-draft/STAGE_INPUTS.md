# Optional exact F04 source staging

The original `prepare_inputs.py` remains unchanged and only returns two in-memory text buffers. The independent stage helper verifies the exact original preparer Git blob `a925b6e567a6e79bf18a952ea9f5e70ddcb41d02` before evaluating its source-only function, and writes only its two exact Swift source buffers to a fresh disjoint physical directory. Both file hashes are checked before any output, and rechecked after exclusive creation. Output modes are read-only. An existing directory or symlink, source/package descendant, path traversal, missing parent, or bad source pin is refused. No decision-record files, app, actual book, compiler, workflow, receipt, signing or native operation is accessed or invoked.

    python3 -B -Werror test_stage_inputs.py /absolute/frozen-root /absolute/f04-group-package
    python3 -I -B -Werror stage_inputs.py /absolute/frozen-root /absolute/f04-group-package /absolute/fresh-external-output

Actual Python 3.12.16 local verification: seven test methods passed, including exact output files and refusal/no-overwrite cases; an independent fresh staging invocation also produced the exact buffers `06c4ae4c407b56e3380249283c9268923bb19027` and `e5680a6ad0f5f85c6af086a818c1ea3c8fe2a8b5`. This is only source preparation for a separate host-only Swift validation; the semantic fixture has not executed.
