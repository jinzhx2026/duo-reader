"""Fixed multilingual narration probes. No library input or reference voices."""
import json
from pathlib import Path

import numpy as np
from supertonic import TTS

# Each language has its own phrasing. The two contrast pairs use the same voice.
SAMPLES = {
    "en": "The fog rolled in from the harbor. On the pier, she held a letter that was three years late.",
    "ja": "港から霧が流れてきた。桟橋の先で、彼女は三年遅れで届いた手紙を握りしめていた。",
    "es": "La niebla llegó desde el puerto. Al final del muelle, ella tenía en la mano una carta que llegaba tres años tarde.",
    "ar": "تسلل الضباب من الميناء. وقفت عند نهاية الرصيف وفي يدها رسالة وصلت متأخرة ثلاث سنوات.",
    "fr": "La brume montait du port. Au bout de la jetée, elle tenait une lettre arrivée avec trois ans de retard.",
    "ko": "항구에서 안개가 밀려왔다. 부두 끝에서 그녀는 삼 년이나 늦게 도착한 편지를 꼭 쥐고 있었다.",
    "hi": "बंदरगाह से कोहरा छाने लगा। घाट के आख़िर में वह एक चिट्ठी थामे खड़ी थी, जो तीन साल देर से पहुँची थी।",
    "de": "Vom Hafen zog Nebel herauf. Am Ende des Stegs hielt sie einen Brief in der Hand, der drei Jahre zu spät gekommen war.",
    "pt": "A neblina veio do porto. Na ponta do cais, ela segurava uma carta que chegou com três anos de atraso.",
    "ru": "Из гавани надвигался туман. На краю причала она стояла с письмом, которое пришло на три года позже.",
    "en-raw": "Dr. Lee arrived at 7:15 p.m. with 2 letters.",
    "en-spoken": "Doctor Lee arrived at seven fifteen in the evening with two letters.",
    "ja-raw": "4月1日、午後7時15分に手紙が2通届いた。",
    "ja-spoken": "しがつついたち、ごごしちじじゅうごふんに、てがみがにつうとどいた。",
}


def main():
    out = Path("audition")
    out.mkdir(exist_ok=True)
    tts = TTS(auto_download=True)
    style = tts.get_voice_style(voice_name="F1")
    for name, text in SAMPLES.items():
        lang = name.split("-")[0]
        wav, duration = tts.synthesize(text, voice_style=style, lang=lang, total_steps=10)
        if not np.isfinite(wav).all() or np.std(wav) < .001:
            raise ValueError(name)
        tts.save_audio(wav, str(out / (name + ".wav")))
        print(name, duration)
    (out / "texts.json").write_text(json.dumps(SAMPLES, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
