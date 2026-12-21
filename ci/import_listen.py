"""No custom audio provider. Instrument the two production actions in a simulator build."""
import json
import base64
from pathlib import Path

def instrument(inject, epub):
    paragraphs = ["第一章 清晨", "码头还没有人。", "第三段的水鸟起飞，" + "穿过安静的河湾，掠过芦苇和清亮的水面，" * 9 + "向东飞去。",
                  "第二章 午后", "第五段的渡船靠岸，" + "船夫慢慢收起绳索，沿着石阶走向岸上的老屋，" * 9 + "推开木门。"]
    paragraphs += [f"第{i}处路标指向山里的小径，沿途有清澈的溪水和成片的竹林。" for i in range(6, 51)]
    source = Path("ci/ImportedAudioFixture.swift").read_text()
    source = source.replace("__TXT__", base64.b64encode("\n".join(paragraphs).encode()).decode())
    source = source.replace("__EPUB__", epub(paragraphs[0], "</p><p>".join(paragraphs[1:])))
    source = source.replace("__PARAGRAPHS__", json.dumps(paragraphs, ensure_ascii=False))
    with Path("DuoReader/ImportedAudioFixture.swift").open("x") as out:
        out.write(source)
    test = Path("ci/ImportedAudioTests.swift").read_text()
    with Path("DuoReaderUITests/ImportedAudioTests.swift").open("x") as out:
        out.write(test.replace("__LINES__", json.dumps(paragraphs[:5], ensure_ascii=False)))
    inject("CollectionStore", 'appendingPathComponent("IsolatedF03")', 'appendingPathComponent("IsolatedAudio")')
    inject("DuoReaderApp", 'Text("F03").task { await collection.checkPassageLifecycle() }',
           'ImportedAudioFixture().environmentObject(collection)')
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
                } label: {""")
