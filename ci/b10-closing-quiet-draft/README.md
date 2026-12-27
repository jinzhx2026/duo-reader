# B10 ClosingJacket quiet-desk preference · independent dormant source
Exact current preimage: ClosingJacket reads only system accessibility Reduce Motion, despite LibraryView/LampSettings/ReaderScreen using desk.quiet. When OS=false and desk.quiet=true, the existing ribbon insertion is reduced while closing jacket still rotates -90 degrees and recedes. This is an independently observable source-path divergence, not a completed UI test.

The one-path reversible patch uses the existing system OR in-app preference, without changing states, animation constants, callbacks, shelf/reader or hit testing. Existing E04 changes ReadingNote/Constellation and B02 canopy; neither touches this source. The separate shared-return ClosingJacket candidate changes hit testing; do not layer it without a new reviewed postimage. No formal product source changed.

Exact preimage SHA256 9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb, postimage 6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7, patch aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad.

Source check from the full clean formal checkout: python3 -B ci/b10-closing-quiet-draft/test_source.py "$PWD" -q. The cases are source-bound synthetic projections and exact apply/reverse tests; they are not Swift compilation, actual animation, recording or physical evidence.

Separate actual native case after compilation: OS Reduce Motion off/on × desk.quiet off/on, actual page2/final-page ribbon position, close to shelf and reopen same page. Quiet or OS setting must preserve existing static cover .16s plus blend .14s; normal retains original board arc and .68/.42/.14s sequence. Independently verify original recorded actions and same book anchor; no -stillLab, no fake geometry or physical paper stiffness claim. Genuine Duo 180° horizontal/stacked marker side after actual mapping is a separate real-device-shape scope.
