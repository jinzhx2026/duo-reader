# E02 ordinary phone separate build ref / UUID correction

Authenticated actual 52128460076 exact activation 1662ee20e35bc03721dc27bbd06455ea302f0dda failed after actual prepared source/decoder and device create, before generated build binding/boot/UI/phone/clip. Exact failure ValueError: exact E02 activation ref in old adapter build dispatch; same UUID cleanup verified. This is not a native Canvas or recording result. Actual activation parent and exact subject match its workflow guard.

Old run.sh sends build "$PHONE_UDID"; previous adapter incorrectly uses the UUID as the 40-hex activation ref before invoking the UID build. Narrow new private adapter derives and checks exact HEAD separately, verifies historical immutable ordinary source/activation, validates exact command UUID against PHONE_UDID and created.json before invoking the unchanged generated a.build(uid). New private marker binds commit plus actual UUID after create/before build completion; independent positive receipt replay requires this exact marker, retains full previous original product/source/build/record/cleanup/decoder gates. Distinct E02-CANVAS-ORDINARY-PHONE-2 receipt; old failure not relabeled. Shell body unchanged except adapter path. No formal source, UI, recorder or gate change.

Offline one regression with multiple concrete assertions, actual detached activation source:
    python -B ci/e02-ordinary-build-ref-draft/test_adapter.py "$PWD" -q

The calling adapter dispatch is mocked only at actual build boundary, real git HEAD/frozen checks executed, exact UUID used, wrong created UUID/ref/env/duplicate marker rejected. No actual Mac build/UI. Future separately frozen exact generator and receipt replay tests are still required; no workflow activation, native retry or push here.

Independent full existing synthetic source/build/original receipt fixture:
    python -B ci/e02-ordinary-build-ref-draft/test_receipt.py "$PWD" "$(git rev-parse HEAD)" -q
Positive exact new marker, independent replay, wrong commit/UUID/order/
duplicate/missing marker rejection, previous V1 pass/fail isolation and
new fail native-null are covered. No native footage claimed.
