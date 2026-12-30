# Nested closing punctuation in listening sentence projection (held)

Pins at public dev: DuoReader/LampText.swift `d21dc5115718a258a48e4c1dd0042a0b2a1669ea`; DuoReader/ReadingLamp.swift `015de513341eae3f961145cc8839bcb8fd7eee27`; DuoReader/StudioPlayer.swift `5eaeca5a2ca0a55179a7035f705b8bafbb2b3f73`.

Source projection only: LampText.init immediately flushes when the first of ”’」』 follows 。！？!?. With a nested group `他说：“『好！』”然后。`, stock projections are `["他说：“『好！』", "”然后。"]`: outer quote moves to the front of the next sentence. The same structural boundary can occur when closing runs follow repeated terminators. No actual speech, playback transition or visible UI was observed.

Future narrowly scoped pure projection: track a pending terminal+closing suffix and discharge it only at a nonterminal, nonclosing character, newline or end. Keep supported closing characters with the sentence, retain consecutive terminators, do not generalize to unmatched openers or change legacy semicolon, title extraction or newline behavior without independent controls. Projected checks: two nested closings; repeated terminators; single closing; plain terminal; newline and terminal at end. Preserve exact byte content and avoid leading isolated closing marks introduced by the split.

ReadingLamp uses text.lines for sentence index, progress, highlight and navigation. StudioPlayer checks page.lines == LampText(original).lines; existing compiled/catalogued sentence anchors cannot be silently resegmented or assumed compatible. A future versioned new-text projection requires separate old-corpus exact line/mapping compatibility; no old ordinal mutation, no autoplay or audio changes. No new parser activated; no compile/runtime, actual stored state or native verification here.
