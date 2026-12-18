import io
import json
from base64 import b64encode
import unittest
from mandarin_stream import read_events, request_for, stream
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread, Event
from narrate import plan, DIRECTION

delta = dict(type="speech.audio.delta", audio=b64encode(bytes([0,4])*2400).decode(),
             response_format="pcm", sample_rate=24000, channels=1)
done = dict(type="speech.audio.done", duration=.2, truncated=False)

def mock(*events):
    return io.BytesIO(b"".join(b"data: "+json.dumps(e).encode()+b"\r\n\r\n" for e in events))

class Events(unittest.TestCase):
    def test_early(self):
        src = mock(delta,delta,done)
        audio = read_events(src)
        self.assertEqual(len(next(audio)), 4800)
        self.assertLess(src.tell(), len(src.getvalue()))
        self.assertEqual(len(b"".join(audio)),4800)
    def test_incomplete(self):
        for end in [[],[dict(done,truncated=True)],[dict(done,truncated=None)],
                    [dict(done,duration=.6)],[dict(type="speech.audio.error")]]:
            with self.assertRaises(ValueError):
                list(read_events(mock(delta,delta,*end)))
    def test_format(self):
        for bad in [dict(delta,channels=2),dict(delta,audio="AA=="),dict(delta,sample_rate=16000),
                    dict(delta,audio=b64encode(bytes(4800)).decode())]:
            with self.assertRaises(ValueError):
                list(read_events(mock(bad,bad,done)))
    def test_loopback(self):
        # Keep the final chunk blocked until the consumer actually receives the first.
        proceed = Event()
        received = []
        class Receiver(BaseHTTPRequestHandler):
            def do_POST(self):
                received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.end_headers()
                self.wfile.write(mock(delta).read())
                self.wfile.flush()
                if proceed.wait(3):
                    self.wfile.write(mock(delta,done).read())
            def log_message(self, *args):
                pass
        with HTTPServer(("127.0.0.1",0), Receiver) as server:
            thread = Thread(target=server.handle_request, daemon=True)
            thread.start()
            p = plan([dict(text="第1010页", spoken="第一千零一十页", lang="zh")])[0]
            audio = stream(p, server.server_port)
            try:
                self.assertEqual(len(next(audio)), 4800)
                self.assertEqual(received,[request_for(p)])
                proceed.set()
                self.assertEqual(len(b"".join(audio)),4800)
            finally:
                proceed.set()
                audio.close()
                thread.join(4)
    def test_profile(self):
        p = plan([dict(text="第10章", spoken="第十章", lang="zh")])[0]
        r = request_for(p)
        self.assertEqual((r["input"], r["instructions"], r["voice"]),("第十章",DIRECTION,"serena"))
        self.assertEqual(p.text, "第10章")
        with self.assertRaises(ValueError):
            request_for(plan([dict(text="Chapter ten", lang="en")])[0])

if __name__ == "__main__":
    unittest.main()
