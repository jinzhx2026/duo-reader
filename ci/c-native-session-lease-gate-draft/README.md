# Dormant native audio session lease gate

The stock LampVoice at ReadingLamp.swift lines 227-275 maintains per-instance mediaActive while calling the shared AVAudioSession. A sharing preview still has its own local flag and stock release clears it even if the native call fails. This is a source risk, not an observed native failure. Existing request-token terminal guards and speaker rebind proposals remain unchanged.

This package contains a typed, MainActor-isolated lease gate, a fake-backend fixture, and a dormant Apple-only AVAudioSession backend. The actual native adapter uses the existing playback/spokenAudio category and activation/deactivation options. Its process singleton is not referenced from the product. No source or workflow activation.

The fake backend verifies exact call order, same-owner refusal, foreign/old/duplicate token refusal without native operations, re-entrant acquisition/release refusal, and hold with owner retained after any configure/activate/deactivate fault. Compile only the gate and fake fixture in isolated Swift; do not claim compilation of the Apple backend, actual device activation, callback/audio, UI, or recording.

Future integration must authenticate explicit user playback before beginExplicit, bind a locally stored lease to current request and continuation (including zero-volume callback), and ensure the exact owner's pending speaker/studio operations really stop before close. A stale local request may clear only its own UI state, never the shared speaker or session. Do not add an automatic takeover or treat route/interruption notifications as owner-specific events. A single process-level observer and real owner handoff/reconciliation need separate design and native testing with original audible recordings.

The gate conservatively holds across any uncertain native failure; an independent recovery policy is not supplied. The actual Apple adapter is source-only and uncompiled. No AVFoundation call was executed.
