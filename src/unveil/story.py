import base64
import json
import re
import urllib.request
from urllib.error import HTTPError

from markdown_it import MarkdownIt


def slug(url):
    m = re.fullmatch(
        r"https://github\.com/([a-zA-Z0-9-]{1,39})/([a-zA-Z0-9_.-]{1,100})/?",
        url.strip(),
    )
    if not m or not m[2].removesuffix(".git").strip("."):
        raise ValueError("Use https://github.com/autor/projeto")
    return m[1] + "/" + m[2].removesuffix(".git")


def fetch(project):
    def get(path):
        req = urllib.request.Request(
            "https://api.github.com/repos/" + project + path,
            headers={"User-Agent": "Unveil/0.1"},
        )
        with urllib.request.urlopen(req, timeout=20) as response:
            return json.loads(response.read(2000000))

    info = get("")
    if info.get("private"):
        raise ValueError("Use um projeto público.")
    try:
        doc = get("/readme")
    except HTTPError as e:
        if e.code != 404:
            raise
        doc = {}
    md = base64.b64decode(doc.get("content", "")).decode(errors="replace")
    localized = re.search(r"\((?:\./)?(README[._-]pt[-_]BR\.md)\)", md, re.IGNORECASE)
    if localized:
        try:
            alt = get("/contents/" + localized[1])
            if alt.get("content"):
                md = base64.b64decode(alt["content"]).decode(errors="replace")
                doc = alt
        except HTTPError as e:
            if e.code != 404:
                raise
    return info, md, doc.get("sha")


def clean(s):
    return " ".join(
        re.sub(r"https?://\S+|[\x00-\x1f\u202a-\u202e\u2066-\u2069]", " ", s).split()
    )


def extract(md):
    overview = []
    points = []
    blocks = []
    level = 0
    heading = False
    for t in MarkdownIt().parse(md[:100000]):
        if t.type == "heading_open":
            heading = True
        if t.type == "heading_close":
            heading = False
        if t.type == "bullet_list_open":
            level += 1
        if t.type == "bullet_list_close":
            level -= 1
        if t.type == "fence":
            lines = [
                line.expandtabs(4).rstrip()
                for line in t.content.splitlines()
                if line.strip()
            ]
            if any(
                len(line) > 100
                or re.search(
                    r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]|\|\s*(?:sh|bash)\b", line
                )
                for line in lines[:7]
            ):
                continue
            if lines and len(lines[0]) <= 74:
                blocks.append(lines[:7])
        if t.type != "inline":
            continue
        s = clean(
            " ".join(c.content for c in t.children if c.type in ("text", "code_inline"))
        )
        if heading or not s or "·" in s or "%" in s:
            continue
        if re.search(
            r"(?i)\b(contributing|sponsors?|contributors|license|support us|donate|copyright|badge|discord|documentation|changelog)\b",
            s,
        ):
            continue
        sentences = re.split(r"(?<=[.!?])\s+", s)
        s = sentences[0].rstrip(".")
        if not level and len(s) >= 35 and len(overview) < 3:
            overview.extend(a.rstrip(".") for a in sentences if 35 <= len(a) < 175)
            continue
        if not 15 <= len(s) <= 190 or s.endswith(":"):
            continue
        if level == 1 and len(s) < 105:
            points.append(s)
        elif not level and len(s) >= 35:
            overview.append(s)
    return overview, points, blocks


def translate(lines):
    import ctranslate2
    import sentencepiece

    from .assets import translation

    path = str(translation()) + "/"
    sp = sentencepiece.SentencePieceProcessor(model_file=path + "sentencepiece.model")
    model = ctranslate2.Translator(path + "model", intra_threads=4)
    out = []
    for s in lines:
        if re.search(
            r"(?i)\b(uma|para|você|seu|com|que|dos|das|por|ferramenta|criar|projeto)\b|[ãçõ]",
            s,
        ):
            out.append(s)
            continue
        result = model.translate_batch(
            [sp.encode(s + ".", out_type=str)], max_decoding_length=95
        )[0]
        pt = "".join(result.hypotheses[0]).replace("▁", " ").strip().rstrip(".")
        for a, b in [
            ("carregamento preguiçoso", "carregamento sob demanda"),
            ("composível", "modular"),
            ("o menor código necessário", "pouco código"),
            ("PythonName", "Python"),
            ("Manter-Viver & Conexão Pooling", "Keep-alive e reutilização de conexões"),
            (
                "Aninhamento arbitrário de comandos",
                "Organize seus comandos em grupos e subgrupos",
            ),
            ("de uma forma modular com pouco código", "com pouco código"),
        ]:
            pt = pt.replace(a, b)
        out.append(pt or s)
    return out


def story(info, md, translator=translate):
    overview, points, blocks = extract(md)
    name = info["name"]
    desc = clean(info.get("description") or "")
    intro = next(
        (s for s in overview[:4] if name.lower() in s.lower() and len(s) < 170),
        desc or next(iter(overview), ""),
    )
    if not intro:
        raise ValueError(
            "Faltam informações. Adicione uma descrição ou uma introdução ao README."
        )
    intro = intro[:210].rstrip(".")
    features = list(dict.fromkeys(p for p in points if p != intro))[:3]
    if intro in overview and len(intro) < 85:
        at = overview.index(intro)
        more = overview[at + 1 : at + 3]
        if len(more) == 2 and all(len(a) < 115 for a in more):
            features = more
    if not features:
        features = [s for s in overview[:3] if s != intro and len(s) < 126][:2]
    # Keep the leading project name outside machine translation.
    prefix = re.match(
        re.escape(name) + r" (?:is|provides|offers) ", intro, re.IGNORECASE
    )
    if prefix and " is " in prefix[0]:
        summary, *items = translator(["It is " + intro[prefix.end() :]] + features)
        summary = (
            prefix[0][:-4]
            + " "
            + re.sub(r"^(?:Ele |Isso |Isto |Ela )?[Éé] ", "é ", summary)
        )
    else:
        summary, *items = translator([intro] + features)
    topics = info.get("topics", [])
    title = next(
        (
            h
            for h in re.findall(r"^# (.+)$", md, re.MULTILINE)
            if h.lower() == name.lower()
        ),
        name,
    )
    hook = "Já conhece o projeto " + title + "?"
    for pattern, q in [
        (
            r"\b(cli|command.line|linha de comando)\b",
            "Criando uma ferramenta de linha de comando?",
        ),
        (r"\b(api|apis)\b", "Construindo uma API?"),
        (r"\b(testing|unit tests)\b", "Como você testa seu código?"),
        (r"\b(visualization|charts)\b", "Como dar forma aos seus dados?"),
    ]:
        if re.search(pattern, " ".join(topics + [desc, intro]), re.IGNORECASE):
            hook = q
            break
    scenes = []

    def add(kind, label, body, speech):
        scenes.append({"kind": kind, "label": label, "body": body, "speech": speech})

    add(
        "hero",
        title,
        hook,
        hook + " " + ("Conheça " + title + "." if title not in hook else ""),
    )
    add("summary", "A proposta", summary, summary + ".")
    for i, item in enumerate(items):
        add("feature", f"Destaque {i + 1:02}", item, item + ".")
    demo = next(
        (b for b in blocks if b[0].startswith("$ ") and len(b) > 1),
        next(iter(blocks), None),
    )
    if demo:
        add(
            "code",
            "No README",
            "\n".join(demo),
            "Veja este exemplo da documentação de " + title + ".",
        )
    add(
        "end",
        "Explore no GitHub",
        info["full_name"],
        "Quer experimentar? Acesse o repositório de " + title + " no GitHub.",
    )
    return scenes
