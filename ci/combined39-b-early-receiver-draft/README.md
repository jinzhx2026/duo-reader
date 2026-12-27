# Private Group39-B V3 early failure receipt — source-only receiver

For exact sender schema COMBINED39-B-V3-EARLY-1, bound to reviewed V3
bootstrap source SHA256
2c496197eafc14d64a58978945d6d4238711d4013811382fdcc693269cf23c4a.
Not a replacement for the compiler diagnostic receiver. Earlier actual
group39-B run52047958112 V2 failed INPUTS with no artifact; this receiver
does not retroactively authenticate that run and does not indicate a new
actual cloud result.

## Required caller provenance

Get the official artifact ZIP and its independent official SHA256, plus
the sender's ciphertext SHA256 from the official public run, not just a
locally computed checksum. Bind exact official run, activation commit,
and public COMBINED39_B_V3_EARLY_INPUT_DIAGNOSTICS phase/exit marker.
Use a trusted installed age executable and authorized private identity;
never place these or decrypted logs in the public repository. The receipt
is encrypted to the recipient, not a cryptographic sender signature;
trust in origin also relies on independently verified official artifact
and run/cipher digests. No key, private material or real artifact accessed
or generated here.

From private authorized receiver context:
    python3 -I -B ci/combined39-b-early-receiver-draft/verify.py "$zip" \
      --zip-sha "$official_zip_sha" --cipher-sha "$sender_cipher_sha" \
      --run "$official_run" --commit "$exact_activation" \
      --phase "$public_early_phase" --exit "$public_early_exit" \
      --identity "$private_identity" --age "$trusted_age"

ZIP independently copied/hashed into anonymous temporary file, exact sole
regular diagnostics.age member, ciphertext hash checked before age is
invoked. Bounds: ZIP ≤15MiB, cipher ≤14MiB, plaintext ≤13MiB. No disk
extraction, raw log output, secret/error traceback, or network.
Actual age must return zero; only then parse its plaintext. Header exact
canonical sorted JSON, duplicate keys, extra fields, wrong run/commit,
phase/exit disagreement, statuses other than fail, malformed/noninteger
line/exit, and overflows rejected. Stage journal must have precisely the
successful prefix ENCRYPTOR→... and the one current failing END with the
exact phase/exit/line. Both mandatory logs present; source-stage logs
present for completed phases, absent for future phases; failed stage log
may be missing if redirection itself failed. Six ordered allowlisted
frames, one each, with exact byte length or MISSING and exact bounded
head/mid-omitted-marker/tail representation; any duplicated, unknown,
malformed, truncated or trailing frame rejected. Arbitrary log bytes
remain opaque even if they resemble a frame header. No semantic use of
log words as pass markers.

CLI prints only PRIVATE EARLY DIAGNOSTIC VERIFIED <schema> fail <phase>
<exit> (or generic REJECTED). Exit zero means verification succeeded,
never compilation or successful source execution. Verified result has
result=fail and compiler_result=None. The programmatic verify function
returns private in-memory opaque log records for authorized diagnosis
only; repr excludes raw logs, no returned archive file or persistent
plaintext. Do not use internal _parse_authenticated directly outside
synthetic tests; receiver verifies archive, hashes, age first.

## Source tests

    python3 -B ci/combined39-b-early-receiver-draft/test_verify.py \
      ci/combined39-b-early-diagnostics-v3-draft/bootstrap.txt -v

Actual local 5/5 PASS0.148s. The test extracts and executes exact reviewed
sender Python framing from pinned bootstrap in an isolated temporary
folder containing only invented logs; actual sender bytes compare
exactly with the synthetic frame builder, including truncation marker.
Negative cases: duplicate/malformed/overflow/trailing frames,
phase/journal/order/missing/future log and identity/status mismatches,
duplicate/extra/wrong/symlink ZIP entry and cipher/ZIP hash mismatch,
mock authentication failure cannot parse, bounded oversized decrypted
output rejected. Age invocation mocked because age is unavailable here;
no claim of actual decryption/authentication or native run, no private
material access, workflow/push/formal source change.
