Scratch-only Swift guard/fixtures, not App, delegate capture or receiver.
Compile without UIKit on a host with Swift:
    swiftc -swift-version 5 -parse-as-library ControllerBinding.swift main.swift -o check
    ./check
Do not use -Ounchecked. No stdout as evidence and no Swift compiler in this Linux workspace.

Exact dormant insertion sites at c982507d PersonalShelf.swift:
makeUIViewController after assigning picker.delegate, before returning picks
up the host-admitted test-only session guard and a fresh presentation token
held on that Coordinator. The two real methods observe internally at entry,
before resolve(nil) or resolve(urls); observation result is not a branch
on the existing calls, which remain unconditional and each runs only once.
Observer absence (formal product), rejection, exception in any external
collector, and duplicate or stale callback cannot suppress existing forwarding.
There is deliberately no logging, host receipt emission, or injection hook here.
A real collector must independently validate this event's authority, navigation
and terminal completeness. No sheet onDismiss call can publish a delegate row.
