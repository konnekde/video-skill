"""MCP server that records the narration with Mistral Studio (Voxtral TTS). Claude Code starts it with the plugin.

Mistral's own MCP server (api.mistral.ai/mcp) has no speech tool, so this one calls the speech API and writes the
audio straight into the project. The key comes from the plugin settings or MISTRAL_API_KEY and is sent only to Mistral.
Standard library only, so the server runs before setup.sh. Protocol: JSON-RPC, one message per line.
"""
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from project_files import LANGUAGES, add_takes, load_project, read_json, scenes_to_record

API = os.environ.get("MISTRAL_API_URL") or "https://api.mistral.ai"
KEY = os.environ.get("MISTRAL_VOICE_KEY") or os.environ.get("MISTRAL_API_KEY") or ""
MODEL = "voxtral-mini-tts-3-0"
DOLLARS_PER_MILLION = 13  # characters; docs.mistral.ai/models/voxtral-mini-tts-3-0, checked 2026-12-14
ATTEMPTS = 4


class VoiceError(Exception):
    """A problem the user can solve; its text is shown as it is."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a redirect would carry the key to another address
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def call(path, body=None):
    """GET, or POST with a body. Waits and repeats when Mistral is busy."""
    if not KEY:
        raise VoiceError("No Mistral API key. The user can enter it with /plugin configure explainer-video@video-skill, "
                         "or set MISTRAL_API_KEY before starting Claude Code. Never ask for the key in the chat.")
    request = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": "explainer-video-skill"})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with OPENER.open(request, timeout=300) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            problem, busy = explain(error), error.code == 429 or error.code >= 500
            wait = error.headers.get("Retry-After", "")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            problem, busy, wait = f"Mistral cannot be reached: {getattr(error, 'reason', error)}", True, ""
        if not busy or attempt == ATTEMPTS:
            raise VoiceError(problem)
        time.sleep(min(60, int(wait)) if wait.isdigit() else 2 ** attempt)


def explain(error):
    text = error.read().decode(errors="replace")
    try:
        data = json.loads(text)
        text = data.get("message") or data.get("detail") or text
        text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    except (ValueError, AttributeError):
        pass
    hint = {401: " Check the API key in the plugin settings.", 402: " Check the billing of the Mistral account.",
            404: " Use list_voices to find the ID of a voice."}.get(error.code, "")
    return f"Mistral answered {error.code}: {text[:400].rstrip('.')}.{hint}"


def voice_of(folder, voice):
    """(fields for the request, identity). A name ending in .wav or .mp3 is a reference recording inside the project."""
    if not voice.lower().endswith((".wav", ".mp3")):
        return dict(voice_id=voice), voice
    path = (folder / voice).resolve()
    if folder not in path.parents or not path.is_file():
        raise VoiceError(f"The reference recording {voice} is not in the project folder {folder}")
    audio = path.read_bytes()
    return dict(ref_audio=base64.b64encode(audio).decode()), hashlib.sha256(audio).hexdigest()


def speak(text, fields, target):
    answer = call("/v1/audio/speech", dict(model=MODEL, input=text, response_format="wav", **fields))
    audio = base64.b64decode(answer.get("audio_data") or "")
    if not audio.startswith(b"RIFF"):
        raise VoiceError("Mistral sent no usable WAV audio")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(audio)


def cost(characters):
    return f"{characters} characters sent to Mistral, about ${characters * DOLLARS_PER_MILLION / 1e6:.3f}"


def list_voices(progress, language="", gender=""):
    code = LANGUAGES.get(language.capitalize(), language).lower()
    lines, token = [], None
    while True:
        query = dict(page_size=50, **(dict(page_token=token) if token else {}))
        page = call("/v2/audio/voices?" + urllib.parse.urlencode(query))
        for v in page["data"]:
            spoken = [x.lower() for x in v.get("languages") or []]
            if code and not any(re.split("[-_]", x)[0] == code for x in spoken):
                continue
            if gender and (v.get("gender") or "").lower() != gender.lower():
                continue
            about = [v["name"], v["type"], "/".join(spoken), v.get("gender"), v.get("description")]
            lines.append(f"{v.get('slug') or v['id']}: " + ", ".join(x for x in about if x))
        token = page.get("next_page_token")
        if not token:
            break
    return "\n".join(lines) or ("No voice matches. A reference recording in the project, for example one made by "
                                "design_voice.py, can be used instead.")


def try_voices(progress, project, voices):
    folder, _ = load_project(project)
    text, lines = read_json(folder / "voices.json")["text"], []
    for n, voice in enumerate(voices, 1):
        fields, _ = voice_of(folder, voice)
        name = re.sub(r"[^A-Za-z0-9_-]+", "-", voice)
        target = folder / "voice" / f"mistral-{name}.wav"
        speak(text, fields, target)
        lines.append(f"{voice}: {target}")
        progress(n, len(voices))
    return "\n".join([*lines, cost(len(text) * len(voices)), 'Set the chosen one as "voice" in project.json.'])


def record_scenes(progress, project, sample=0, only=(), takes=3, force=False):
    folder, config = load_project(project)
    if config["voice_engine"] != "mistral":
        raise VoiceError('project.json has "voice_engine": "local". Set it to "mistral" if the user agreed to use Mistral.')
    fields, identity = voice_of(folder, config["voice"])
    todo = scenes_to_record(folder, config, f"mistral|{MODEL}|{identity}", sample, only, force)
    if not todo:
        return "All takes are up to date"
    lines, sent, done = [], 0, 0
    for scene_id, text, key in todo:
        for _ in range(takes):
            number = 100
            while (target := folder / "takes" / f"{scene_id}_m{number}.wav").exists():
                number += 1
            try:
                speak(text, fields, target)
            except VoiceError as error:
                raise VoiceError("\n".join([*lines, str(error), f"{done} take(s) are saved. Call again to continue."]))
            add_takes(folder, scene_id, key, [target.name])  # after every take, so nothing paid for is lost
            sent, done = sent + len(text), done + 1
            lines.append(f"takes/{target.name}")
            progress(done, len(todo) * takes)
    return "\n".join([*lines, cost(sent), "Next: mix_audio.py picks the best take of each scene."])


PROJECT = {"type": "string", "description": "Absolute path of the video project (the folder with project.json)"}
TOOLS = {
    "list_voices": (list_voices, "Lists the voices in Mistral Studio: ID, name, type (preset or the user's own), language, gender.", {
        "language": {"type": "string", "description": "English name or two-letter code, for example German or de"},
        "gender": {"type": "string", "enum": ["male", "female"]}}, []),
    "try_voices": (try_voices, "Records the sample text of voices.json in up to five voices, so the user can listen and choose. "
                   "Sends that text to Mistral and costs money.", {
        "project": PROJECT,
        "voices": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 5,
                   "description": "Voice IDs, or reference recordings in the project such as voice/warm.wav"}}, ["project", "voices"]),
    "record_scenes": (record_scenes, "Records the scenes of script.md in the voice set in project.json. Scenes whose text and voice "
                      "are unchanged are skipped. Sends the script to Mistral and costs money.", {
        "project": PROJECT,
        "sample": {"type": "integer", "minimum": 0, "description": "Only the first N scenes; 0 means all"},
        "only": {"type": "array", "items": {"type": "string"}, "description": "Only these scenes, for example [\"s03\"]"},
        "takes": {"type": "integer", "minimum": 1, "maximum": 6, "description": "Takes per scene, default 3"},
        "force": {"type": "boolean", "description": "Record further takes of scenes that already have some"}}, ["project"]),
}


def send(message):
    print(json.dumps(dict(jsonrpc="2.0", **message)), flush=True)


def run_tool(params):
    function, _, properties, required = TOOLS[params["name"]]
    arguments = params.get("arguments") or {}
    token = (params.get("_meta") or {}).get("progressToken")

    def progress(done, total):
        if token is not None:
            send(dict(method="notifications/progress", params=dict(progressToken=token, progress=done, total=total)))

    try:
        if missing := set(required) - set(arguments):
            raise VoiceError(f"Missing: {', '.join(sorted(missing))}")
        if unknown := set(arguments) - set(properties):
            raise VoiceError(f"Unknown: {', '.join(sorted(unknown))}")
        text, failed = function(progress, **arguments), False
    except (VoiceError, SystemExit) as error:  # the project helpers stop with SystemExit and a readable text
        text, failed = str(error), True
    except Exception as error:  # the server must survive, and Claude needs the reason
        text, failed = f"{type(error).__name__}: {error}", True
    return dict(content=[dict(type="text", text=text)], isError=failed)


def answer(method, params):
    if method == "initialize":
        return dict(protocolVersion=params.get("protocolVersion", "2025-06-18"), capabilities=dict(tools={}),
                    serverInfo=dict(name="mistral-voice", version="1"))
    if method == "tools/list":
        return dict(tools=[dict(name=name, description=description, inputSchema=dict(
            type="object", properties=properties, required=required, additionalProperties=False))
            for name, (_, description, properties, required) in TOOLS.items()])
    if method == "tools/call" and params.get("name") in TOOLS:
        return run_tool(params)
    return {} if method == "ping" else None


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        if not line.strip():
            continue
        message = json.loads(line)
        if "id" not in message or "method" not in message:  # notifications need no answer
            continue
        result = answer(message["method"], message.get("params") or {})
        send(dict(id=message["id"], **(dict(result=result) if result is not None else
                                       dict(error=dict(code=-32601, message="Unknown method or tool")))))


if __name__ == "__main__":
    main()
