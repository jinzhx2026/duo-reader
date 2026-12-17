#!/bin/bash
set -euo pipefail
build=$(mktemp -d)
swiftc DuoReader/LampText.swift DuoReader/LibraryTexts.swift DuoReader/LibraryCatalog.swift DuoReader/GalleryLandmark.swift DuoReader/SpineProfile.swift DuoReader/GalleryPacking.swift DuoReader/KnowledgeMap.swift ci/KnowledgeTests.swift DuoReader/ArchiveCourse.swift DuoReader/BookTransit.swift DuoReader/ArchiveLattice.swift ci/ArchiveTests.swift DuoReader/CurlMesh.swift DuoReader/ReaderLayout.swift DuoReader/ReadingWindow.swift DuoReader/ReadingRecord.swift ci/HingeLayoutTests.swift ci/CurlMeshTests.swift ci/ReadingWindowTests.swift -o "$build/reader-tests"
"$build/reader-tests"
