"""Installs the fonts the user chose.  get_fonts.py <project> --heading "Cormorant Garamond" --body Lato

Each font is either a name from the free catalogue at fontsource.org or the path of a font file:
  --heading ~/brand/Brand-Bold.otf --licence "Company licence, video use confirmed"
Writes fonts/ with the licence texts and records the choice in project.json.
"""
import argparse
import json
import re
import shutil
import urllib.error
import urllib.request
from pathlib import Path

from common import load_project, write_json

FORMATS = {".woff2": "woff2", ".woff": "woff", ".ttf": "truetype", ".otf": "opentype"}
SCRIPTS = {"Russian": ("latin", "latin-ext", "cyrillic", "cyrillic-ext")}  # others: Latin only
WHOLE = ("Chinese", "Japanese", "Korean")  # these fonts come in many numbered parts; all are needed

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("project")
parser.add_argument("--heading", required=True)
parser.add_argument("--body", required=True)
parser.add_argument("--licence", help="required for own font files: what the licence allows")
args = parser.parse_args()
folder, config = load_project(args.project)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "explainer-video"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def own_file(role, path, target):
    if path.suffix.lower() not in FORMATS:
        raise SystemExit(f"{path.name}: use one of {', '.join(FORMATS)}")
    if not args.licence:
        raise SystemExit(f"{path.name}: ask the user what its licence allows and pass it with --licence")
    name = f"{role.lower()}{path.suffix.lower()}"
    shutil.copy(path, target / name)
    rule = f'@font-face{{font-family:{role};src:url({name}) format("{FORMATS[path.suffix.lower()]}")}}\n'
    return rule, dict(name=path.stem, licence=args.licence)


def from_catalogue(role, name, target, weights):
    key = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    try:
        info = json.loads(fetch(f"https://api.fontsource.org/v1/fonts/{key}"))
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        raise SystemExit(f'"{name}" is not in the catalogue; search https://fontsource.org or give a font file') from None
    wanted = SCRIPTS.get(config["language"], ("latin", "latin-ext"))
    if config["language"] == "Russian" and "cyrillic" not in info["subsets"]:
        raise SystemExit(f"{info['family']} has no Cyrillic letters; choose another font")
    if config["language"] in WHOLE and set(info["subsets"]) <= {"latin", "latin-ext", "cyrillic", "cyrillic-ext", "greek", "vietnamese"}:
        raise SystemExit(f"{info['family']} has no {config['language']} characters; choose another font")
    base = f"https://cdn.jsdelivr.net/npm/@fontsource/{key}"
    rules = ""
    for weight in sorted({min(info["weights"], key=lambda w: abs(w - x)) for x in weights}):
        for style in ("", "-italic"):
            if style and "italic" not in info["styles"]:
                continue
            for block in re.findall(r"@font-face \{.*?\}", fetch(f"{base}/{weight}{style}.css").decode(), re.S):
                file = re.search(r"files/([\w.\[\]-]+\.woff2)", block)[1]
                subset = file.removeprefix(f"{key}-").rsplit(f"-{weight}-", 1)[0]
                if config["language"] not in WHOLE and subset not in wanted:
                    continue
                (target / file).write_bytes(fetch(f"{base}/files/{file}"))
                letters = re.search(r"unicode-range: ([^;]+);", block)
                rules += (f"@font-face{{font-family:{role};font-weight:{weight};font-style:{'italic' if style else 'normal'};"
                          f"src:url({file}) format(\"woff2\")" + (f";unicode-range:{letters[1]}" if letters else "") + "}\n")
    (target / f"LICENCE-{key}.txt").write_bytes(fetch(f"{base}/LICENSE"))
    return rules, dict(name=info["family"], licence=info["license"])


target = folder / "fonts"
target.mkdir(exist_ok=True)
css, chosen = "", {}
for role, value, weights in (("Head", args.heading, (600, 700)), ("Body", args.body, (400, 700))):
    path = Path(value).expanduser()
    rule, entry = own_file(role, path, target) if path.is_file() else from_catalogue(role, value, target, weights)
    css += rule
    chosen["heading" if role == "Head" else "body"] = entry
    print(f"{role}: {entry['name']}, licence {entry['licence']}")
(target / "fonts.css").write_text(css, encoding="utf-8")
config["fonts"] = chosen
write_json(folder / "project.json", config)
