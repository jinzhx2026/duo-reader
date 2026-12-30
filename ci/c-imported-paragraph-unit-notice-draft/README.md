# Imported listening location uses paragraphs, not original pages (held)

Public pins: DuoReader/ReadingLamp.swift `015de513341eae3f961145cc8839bcb8fd7eee27`; DuoReader/PersonalShelf.swift `ad378abbd5e015fba5a144a9e52a29a7a9bcb516`.

The stock DOCX reading view accurately labels adaptive reading and original presentation unavailable. PersonalShelf passes imported paragraph array and index+1 to ReadingLamp with localImport true. ReadingLamp already shows 段 in its orbit count and fallback chapter label, but heading and lamp-position accessibility value hardcode 页. This is a reachable display inconsistency inferred from stock source; does not assert an actual tested user session.

Candidate only adds the existing localImport conditional unit to those two text expressions. Imported passage ordinal remains the paragraph, ordinary fixed-page display remains unchanged. No index/actual source, navigation, reading state, playback, audio, persistence, or accessibility identifier changes. Existing completion/replay and nested-quote candidates separate; re-pin if selected source later combines them. Exact two unique stock text anchors reversible. No compile, native UI/audio or actual VoiceOver checks; future real UI should compare same ordinal unit in the visual heading, counter and accessibility with fixed-page controls. No App/CI integration.
