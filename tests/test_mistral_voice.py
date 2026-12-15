"""Runs the mistral-voice server as Claude Code does (JSON-RPC over stdin) against a stand-in for the proxy and Mistral.

python3 -m unittest discover tests      needs neither a key nor setup.sh
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SKILL = Path(__file__).parent.parent / "skills/explainer-video"
WAV = b"RIFF\x00\x00\x00\x00WAVE"
KEY = "not-a-real-key"
VOICES = [{"name": "Heidi", "id": "1", "slug": "voice_481", "type": "preset", "languages": ["de"], "gender": "female"},
          {"name": "Fred", "id": "2", "slug": "voice_591", "type": "preset", "languages": ["en_gb"], "gender": "male"},
          {"name": "Own", "id": "abc", "slug": None, "type": "custom", "languages": ["de"], "gender": None}]


class Mistral(BaseHTTPRequestHandler):
    requests, failures = [], []

    def reply(self, code, data):
        self.send_response(code)
        self.send_header("Retry-After", "0")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        second = "page_token=next" in self.path
        self.reply(200, {"data": VOICES[2:] if second else VOICES[:2], "next_page_token": None if second else "next"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.requests.append((self.headers["Authorization"], body))
        if self.failures:
            return self.reply(*self.failures.pop(0))
        self.reply(200, {"audio_data": base64.b64encode(WAV).decode()})

    def log_message(self, *args):
        pass


class VoiceServer(unittest.TestCase):
    def setUp(self):
        Mistral.requests.clear()
        Mistral.failures.clear()
        self.api = HTTPServer(("127.0.0.1", 0), Mistral)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name).resolve() / "film"
        shutil.copytree(SKILL / "assets/template", self.project)
        self.configure(voice_engine="mistral", voice="voice_591")
        env = dict(os.environ, MISTRAL_PROXY_PORT=str(self.api.server_port), MISTRAL_API_KEY=KEY, PYTHONDONTWRITEBYTECODE="1")
        self.server = subprocess.Popen([sys.executable, SKILL / "scripts/mistral_voice.py"], env=env, text=True,
                                       encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def tearDown(self):
        self.server.stdin.close()
        self.server.wait(10)
        self.server.stdout.close()
        self.stop_proxy()
        self.temp.cleanup()

    def stop_proxy(self):
        self.api.shutdown()
        self.api.server_close()

    def configure(self, **changes):
        path = self.project / "project.json"
        path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **changes}), encoding="utf-8")

    def ask(self, method, **params):
        self.server.stdin.write(json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)) + "\n")
        self.server.stdin.flush()
        self.progress = []
        while "id" not in (message := json.loads(self.server.stdout.readline())):
            self.progress.append(message["params"]["progress"])
        return message

    def tool(self, name, **arguments):
        result = self.ask("tools/call", name=name, arguments=arguments, _meta=dict(progressToken=7))["result"]
        return result["isError"], result["content"][0]["text"]

    def takes(self):
        return json.loads((self.project / "takes/index.json").read_text(encoding="utf-8"))

    def test_handshake_lists_three_tools(self):
        self.assertEqual(self.ask("initialize", protocolVersion="2025-06-18")["result"]["serverInfo"]["name"], "mistral-voice")
        names = [t["name"] for t in self.ask("tools/list")["result"]["tools"]]
        self.assertEqual(names, ["list_voices", "try_voices", "record_scenes"])
        self.assertIn("error", self.ask("resources/list"))

    def test_voices_are_filtered_over_all_pages(self):
        failed, text = self.tool("list_voices", language="German")
        self.assertFalse(failed)
        self.assertEqual([line.split(":")[0] for line in text.splitlines()], ["voice_481", "abc"])
        self.assertIn("voice_591", self.tool("list_voices", language="en", gender="male")[1])

    def test_records_takes_and_skips_unchanged_scenes(self):
        failed, text = self.tool("record_scenes", project=str(self.project), sample=1, takes=2)
        self.assertFalse(failed, text)
        self.assertEqual(self.takes()["s01"]["files"], ["s01_m100.wav", "s01_m101.wav"])
        self.assertEqual((self.project / "takes/s01_m100.wav").read_bytes(), WAV)
        self.assertEqual(self.progress, [1, 2])
        header, body = Mistral.requests[0]
        self.assertIsNone(header)  # the key is the business of the proxy, even if one is in the environment
        self.assertEqual((body["voice_id"], body["response_format"]), ("voice_591", "wav"))
        self.assertIn("up to date", self.tool("record_scenes", project=str(self.project), sample=1)[1])
        self.tool("record_scenes", project=str(self.project), only=["s01"], takes=1, force=True)
        self.assertEqual(self.takes()["s01"]["files"], ["s01_m100.wav", "s01_m101.wav", "s01_m102.wav"])

    def test_another_voice_needs_new_takes(self):
        self.tool("record_scenes", project=str(self.project), sample=1, takes=1)
        self.configure(voice="voice_481")
        self.tool("record_scenes", project=str(self.project), sample=1, takes=1)
        self.assertEqual(self.takes()["s01"]["files"], ["s01_m101.wav"])
        self.assertTrue((self.project / "takes/s01_m100.wav").exists())

    def test_reference_recording_must_be_in_the_project(self):
        (self.project / "voice").mkdir()
        (self.project / "voice/warm.wav").write_bytes(b"sound")
        self.assertFalse(self.tool("try_voices", project=str(self.project), voices=["voice/warm.wav"])[0])
        self.assertEqual(base64.b64decode(Mistral.requests[0][1]["ref_audio"]), b"sound")
        self.assertNotIn("voice_id", Mistral.requests[0][1])
        (self.project.parent / "private.wav").write_bytes(b"secret")
        failed, text = self.tool("try_voices", project=str(self.project), voices=["../private.wav"])
        self.assertTrue(failed)
        self.assertIn("not in the project", text)
        self.assertEqual(len(Mistral.requests), 1)

    def test_nothing_is_sent_without_consent_in_the_project(self):
        self.configure(voice_engine="local")
        failed, text = self.tool("record_scenes", project=str(self.project))
        self.assertTrue(failed)
        self.assertIn("voice_engine", text)
        self.assertEqual(Mistral.requests, [])

    def test_busy_is_repeated_and_other_errors_are_explained(self):
        Mistral.failures.append((429, {"message": "Rate limit exceeded"}))
        self.assertFalse(self.tool("record_scenes", project=str(self.project), sample=1, takes=1)[0])
        self.assertEqual(len(Mistral.requests), 2)
        Mistral.failures.append((404, {"message": "Voice 'x' not found."}))
        failed, text = self.tool("record_scenes", project=str(self.project), only=["s02"], takes=1)
        self.assertTrue(failed)
        self.assertIn("Voice 'x' not found. Use list_voices", text)

    def test_missing_proxy_is_explained(self):
        self.stop_proxy()
        failed, text = self.tool("list_voices")
        self.assertTrue(failed)
        self.assertIn("proxy is not running", text)
        self.assertIn("mistral_proxy.js", text)

    def test_delivery_settings_reach_mistral_per_scene(self):
        self.configure(delivery=dict(expressiveness=2.5, tags="[emotion=warm][pace=moderate]",
                                     scenes={"s02": "[emotion=confident][pace=moderate]"},
                                     pronunciation={"beehive": ["b", "i", "h", "aɪ", "v"]}))
        failed, text = self.tool("record_scenes", project=str(self.project), sample=2, takes=1)
        self.assertFalse(failed, text)
        first, second = (body for _, body in Mistral.requests)
        self.assertTrue(first["input"].startswith("[emotion=warm][pace=moderate] "))
        self.assertTrue(second["input"].startswith("[emotion=confident][pace=moderate] "))
        self.assertEqual((first["expressiveness"], first["phoneme_hints"]), (2.5, {"beehive": ["b", "i", "h", "aɪ", "v"]}))
        self.assertNotIn("phoneme_hints", second)  # s02 does not contain the word
        self.assertIn("up to date", self.tool("record_scenes", project=str(self.project), sample=2)[1])
        self.configure(delivery=dict(expressiveness=2.5, tags="[emotion=warm][pace=moderate]",
                                     scenes={"s02": "[emotion=calm][pace=slow]"},
                                     pronunciation={"beehive": ["b", "i", "h", "aɪ", "v"]}))
        self.tool("record_scenes", project=str(self.project), sample=2, takes=1)
        self.assertEqual(len(Mistral.requests), 3)  # only s02 changed
        self.assertEqual(self.takes()["s02"]["files"], ["s02_m101.wav"])

    def test_without_delivery_the_request_is_as_before(self):
        self.tool("record_scenes", project=str(self.project), sample=1, takes=1)
        body = Mistral.requests[0][1]
        self.assertFalse({"expressiveness", "phoneme_hints"} & set(body))
        self.assertFalse(body["input"].startswith("["))

    def test_wrong_delivery_settings_are_refused_before_anything_is_sent(self):
        for delivery, word in [(dict(expressiveness=0.5), "expressiveness"), (dict(tags="[emotion=ecstatic]"), "ecstatic"),
                               (dict(scenes={"s01": "[pace=quick]"}), "quick"), (dict(pronunciation={"x": "k"}), "pronunciation"),
                               (dict(speed=2), "speed")]:
            self.configure(delivery=delivery)
            failed, text = self.tool("record_scenes", project=str(self.project), sample=1, takes=1)
            self.assertTrue(failed)
            self.assertIn(word, text)
        self.assertEqual(Mistral.requests, [])

    def test_try_voices_uses_the_delivery_too(self):
        self.configure(delivery=dict(tags="[emotion=warm]"))
        self.tool("try_voices", project=str(self.project), voices=["voice_591"])
        self.assertTrue(Mistral.requests[0][1]["input"].startswith("[emotion=warm] "))


if __name__ == "__main__":
    unittest.main()
