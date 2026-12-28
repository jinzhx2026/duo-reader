# D10 legacy serialized group identity host-test follow-up

This is a host-test-only addition to the dormant group-identity candidate
44dcc66d33dcff9164311e4dbd4db68645d24c0e. It does not change the proposed predicate,
a formal product file, existing F02/F03 migration contract or any workflow.

The prior test covers in-memory group identity and deleted archived group
fallback but not decoding the historical pre-bin JSON. F02/F03 actual migration
tests switch derived-index source and check retained raw catalog and originals,
not the new group identity predicate. Do not inherit evidence under changed
product source. The new synthetic host fixture proposes actual Swift JSON
serialization and decoding for removed absent/null/empty, duplicate group,
isolated missing inbox and an orphan live group, along with a valid occupied
anchor deletion and a retained historical group on serialized archive restore.
The fixture is standalone and writes only synthetic test manifests;
it checks decoding, group/route admission, no fabricated bin, raw file
preservation by the read-only host and existing original checks.

```sh
python3 -B -O ci/d10-group-legacy-wire-host-draft/verify.py /path/to/public-repo
node ci/d10-group-legacy-wire-host-draft/model.js
```
Both exact host test patches apply and reverse in scratch; seven synthetic
JSON model cases (six legacy shapes plus archived historical group) passed.
They do not execute Swift Codable or actual deletion. Future Apple standalone
host execution must verify the whole existing fixture and both subsequent
host-test adjuncts. Actual legacy app startup and catalog lock must separately
establish preservation of raw catalog, no jacket/index writes, and valid old
normal behavior; no real user catalogs or automatic repair. Earliest old app
assignment omitted a target-existence check; malformed legacy state is not
ruled out. No actual Swift, App, Files, migration, signing or cloud run.
