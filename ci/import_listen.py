"""No custom audio provider. Instrument the two production actions in a simulator build."""
import json
import base64
from pathlib import Path

def instrument(inject, epub, trace=False):
    paragraphs = ["第一章 清晨", "码头还没有人。", "清晨的小船沿着河岸慢慢前行，船上的孩子看着一群白鹭飞过石桥，远处的灯塔还亮着微弱的灯光。傍晚的渔船回到安静的港湾，岸上的人们收起缆绳，沿着铺满落叶的小路走回温暖的家。",
                  "第二章 午后", "第五段的渡船靠岸，" + "船夫慢慢收起绳索，沿着石阶走向岸上的老屋，" * 9 + "推开木门。"]
    paragraphs += [f"第{i}处路标指向山里的小径，沿途有清澈的溪水和成片的竹林。" for i in range(6, 51)]
    source = Path("ci/ImportedAudioFixture.swift").read_text()
    source = source.replace("__TXT__", base64.b64encode("\n".join(paragraphs).encode()).decode())
    source = source.replace("__EPUB__", epub(paragraphs[0], "</p><p>".join(paragraphs[1:])))
    source = source.replace("__PARAGRAPHS__", json.dumps(paragraphs, ensure_ascii=False))
    if trace:
        # Keep just the isolated import and reader. No prior trace, PCM or restart helper.
        source = source[:source.index("final class ListenTrace")] + source[source.index("struct ImportedAudioFixture:"):]
        source = source[:source.index("        let events = try JSONDecoder")] + "    }\n}\n"
        source = source.replace('status = "audio fixture failure \\(error)"', 'status = "fixture failed"')
    with Path("DuoReader/ImportedAudioFixture.swift").open("x") as out:
        out.write(source)

    inject("CollectionStore", 'appendingPathComponent("IsolatedF03")', 'appendingPathComponent("IsolatedAudio")')
    inject("DuoReaderApp", 'Text("F03").task { await collection.checkPassageLifecycle() }',
           'ImportedAudioFixture().environmentObject(collection)')
    if trace:
        return
    test = Path("ci/ImportedAudioTests.swift").read_text()
    with Path("DuoReaderUITests/ImportedAudioTests.swift").open("x") as out:
        out.write(test.replace("__LINES__", json.dumps(paragraphs[:5], ensure_ascii=False)))
    inject("PersonalShelf", "                                    let next = LampText(paragraphs[i])", """
                                    ListenTrace.shared.mark("request", i + 1)
                                    let next = LampText(paragraphs[i])""")
    inject("PersonalShelf", "                    position = target\n                    self.lamp = next", """
                    ListenTrace.shared.mark("turn", target + 1)
                    position = target
                    self.lamp = next""")
    inject("PersonalShelf", "                }) { self.lamp = nil }", """
                }) {
                    ListenTrace.shared.finish((position ?? reading.page) + 1)
                    self.lamp = nil
                }""")
    inject("ReadingLamp", "            speaker.speak(item)", """
            ListenTrace.shared.submit(item, voice)
            speaker.speak(item)""")
    inject("ReadingLamp", "            self.reply?(range, nil)", """
            ListenTrace.shared.callback("range", utterance)
            self.reply?(range, nil)""")
    inject("ReadingLamp", "    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish", """
    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didStart utterance: AVSpeechUtterance) {
        ListenTrace.shared.callback("didStart", utterance)
    }

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish""")
    inject("ReadingLamp", "                Button { voice.toggle(text.lines, profile: playbackProfile, imported: localImport) } label: {", """
                Button {
                    if localImport { ListenTrace.shared.mark(voice.playing ? "pause" : "request", page) }
                    voice.toggle(text.lines, profile: playbackProfile, imported: localImport)
                    if localImport { ListenTrace.shared.save() }
                } label: {""")

    inject("ReadingLamp", "            if synth == nil { synth = AVSpeechSynthesizer() }", "            ListenTrace.shared.stage(\"synth\", self)\n            if synth == nil { synth = AVSpeechSynthesizer() }")
    inject("ReadingLamp", "            ready()", "            ListenTrace.shared.stage(\"ready\", self)\n            ready()")
    inject("ReadingLamp", "            if let voice = AVSpeechSynthesisVoice(language: \"zh-CN\") {", "            ListenTrace.shared.stage(\"lookup\", self)\n            if let voice = AVSpeechSynthesisVoice(language: \"zh-CN\") {")
    inject("ReadingLamp", "                let first = LampChoice.options([voice])", "                ListenTrace.shared.stage(\"found\", self)\n                let first = LampChoice.options([voice])")
    inject("ReadingLamp", "            let publicVoices = AVSpeechSynthesisVoice.speechVoices().filter {", "            ListenTrace.shared.stage(\"enumerate\", self)\n            let publicVoices = AVSpeechSynthesisVoice.speechVoices().filter {")
    inject("ReadingLamp", "            let all = LampChoice.options(publicVoices)", "            ListenTrace.shared.stage(\"listed\", self)\n            let all = LampChoice.options(publicVoices)")
    inject("ReadingLamp", "            guard let voice = manual ?? preferredVoice(language) else {", "            ListenTrace.shared.stage(\"resolve\", self)\n            guard let voice = manual ?? preferredVoice(language) else {")
    inject("ReadingLamp", "            let item = profile.utterance(line, voice: voice)", "            ListenTrace.shared.stage(\"utterance\", self)\n            let item = profile.utterance(line, voice: voice)")
    inject("ReadingLamp", "            guard request.willSubmit() else { return }", "            ListenTrace.shared.stage(\"gate\", self)\n            guard request.willSubmit() else { return }")
    inject("ReadingLamp", "            if request.didSubmit { self.notice = \"语音暂不可用，仍可逐句阅读\" }", "            ListenTrace.shared.stage(\"timeout\", self)\n            if request.didSubmit { self.notice = \"语音暂不可用，仍可逐句阅读\" }")
    inject("ReadingLamp", "    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {", """
    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
        ListenTrace.shared.callback("finished", utterance)""")
