"""Conservative planning-only original capture retry classifier.
No dispatch or UI changes. Caller must verify native receipt independently.
"""
def next_step(*, functional_pass, recorder_completed, decoded_strict, independent_original_strict,
              same_codec_retries, alternate_codec_attempted):
    values=(functional_pass,recorder_completed,decoded_strict,independent_original_strict,alternate_codec_attempted)
    if any(type(x) is not bool for x in values) or type(same_codec_retries) is not int or not 0<=same_codec_retries<=1:
        raise ValueError("explicit verified status and at most one same-codec retry")
    # A failed functional test is never rescued by another capture.
    if not functional_pass:
        return "resolve-native-functional-failure"
    if recorder_completed and decoded_strict and independent_original_strict:
        return "eligible-for-independent-receipt-and-visual-review"
    if same_codec_retries==0 and not alternate_codec_attempted:
        return "one-fresh-complete-same-product-test-original-capture"
    if not alternate_codec_attempted:
        return "consider-one-controlled-native-codec-experiment"
    return "stop-and-investigate-native-capture-platform"
