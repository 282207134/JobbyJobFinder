"""Turn exported Jobby SVGs and Pixso bounds into app assets and screen metadata."""
from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
from svg_compat import flutter_svg

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)
PROJECT = Path(__file__).resolve().parents[1]
ASSETS = PROJECT / "assets" / "design"
IMAGE_CACHE = {}

CANDIDATE_TABS = {
    "home": "164:2084", "jobs": "320:4938", "chat": "332:6791",
    "quiz": "362:7964", "quizz": "362:7964", "account": "337:7155",
}
EMPLOYER_TABS = {
    "home": "128:3119", "search": "869:11480", "post": "878:12115",
    "chat": "160:2018", "account": "868:11001",
}
ONBOARDING = ["91:852", "94:1899", "95:2063", "95:2095", "97:1450", "110:1259"]
SIGNUP = [
    "123:4555", "123:5098", "123:5173", "123:5325", "123:5411",
    "123:5520", "123:5634", "123:5691", "123:6191", "123:6247",
    "123:6330", "123:6483", "123:6646", "123:6811", "123:6905",
    "123:6974", "123:7050",
]
RESET = ["123:1424", "123:2003", "123:2315", "123:2431", "110:1259"]
CANDIDATE_LINKS = {
    "favorite": "323:8531", "favorited": "323:8531", "favourite": "323:8531", "applied": "323:8743",
    "rejected": "323:8949", "matching": "320:4938", "your criteria": "323:5321",
    "search from your criteria": "323:8155", "fulfill your work criteria": "323:5321", "contact info": "356:7691",
    "work experience": "356:7934", "academic level": "356:8069",
    "education": "356:8069", "career goal": "356:7848", "skill": "356:8175",
    "skills": "356:8175", "language": "356:8463", "prize": "356:8533",
    "reference person": "356:8685", "manage cv": "356:8763",
    "account setting": "356:9217", "account settings": "356:9217",
    "your jobby's profile": "337:7784", "jobby's profile": "337:7784",
    "notification": "371:10422", "notifications": "371:10422",
    "password": "358:7749", "share with your friend": "358:8057",
    "id identification": "361:8368", "leader board": "362:8434",
    "leaderboard": "362:8434", "how to get more turns": "363:9798",
    "programming language": "363:10096", "start quiz": "371:8571",
    "blog": "256:6364", "blogs": "256:6364", "events": "259:4788",
    "ebooks": "256:6731", "upload cv": "241:4904", "company info": "233:4018",
}
EMPLOYER_LINKS = {
    "manager post": "175:2686", "manage post": "175:2686",
    "manager candidates": "602:9397", "manage candidates": "602:9397",
    "service packages": "823:10213", "service package": "823:10213",
    "gift": "841:9997", "loyalty": "841:10307", "payment": "862:9815",
    "add new card": "868:10499", "update card": "868:10836",
    "add card": "868:10499", "job details": "309:5210",
    "jobs details": "309:5210", "timeline": "344:7321",
    "notes": "348:7507", "hiring teams": "351:7700",
    "hiring team": "351:7700", "job paused": "221:3826",
    "paused": "221:3826", "job expired": "267:5841", "job has expired": "267:5841", "expired": "267:5841",
    "job pending": "221:4212", "pending": "221:4212", "job reject": "267:5552",
    "rejected": "267:5552", "reject": "267:5552",
    "candidates": "301:5262", "active": "175:2686", "job showing": "175:2686", "timeline & notes": "344:7321",
    "company profile": "875:10533", "add member": "875:10590",
    "account setting": "875:10776", "account settings": "875:10776",
    "notification": "875:10822", "notifications": "875:10822",
    "password": "868:11279", "about": "869:11385", "about jobby": "869:11385", "member": "875:10590", "post job": "878:12115",
    "add owner": "628:9418", "add note": "728:9568", "rating": "629:9661",
    "view resume": "822:9700", "next state": "716:9597", "delete": "716:9777",
}
VARIANTS = {
    "301:5673": ["301:5262"], "602:9397": ["814:9879"],
    "814:9879": ["602:9397"], "241:4904": ["241:5149", "241:5590", "323:8743"],
    "323:9434": ["323:9695", "323:9894", "323:10330"],
    "323:5321": ["323:6265", "323:6382", "323:6684", "323:6984", "323:7291",
                 "323:7619", "323:5660", "323:6826", "323:7134", "323:7452",
                 "323:6510", "323:5966"],
    "362:7964": ["363:10096", "362:8434", "363:9798"],
}
ACTION_SHEETS = {
    "175:2686": "301:5673", "221:3826": "221:4044", "267:5841": "271:4813",
    "221:4212": "267:5370", "267:5552": "267:5677", "406:9031": "609:9898",
    "607:9752": "609:9898",
}


def plain(value):
    return re.sub(r"\s+", " ", value.replace("’", "'")).strip().lower()


def next_in(sequence, id):
    index = sequence.index(id)
    return sequence[index + 1] if index + 1 < len(sequence) else None


def find_action(id, title, role, label, name, y):
    label = plain(label)
    name = plain(name)
    title = title.lower()
    employer = role == "employer"
    detail = "job detail" in title
    auth = "sign in" in title or "sign up" in title or "password" in title and id in RESET
    chat = title.startswith("chat")
    if name in ("24/arrow-left", "24/chevron-left", "24/close", "24/end-call"):
        return ("back", "")
    if name == "24/eye" or name == "24/eye-off":
        return ("password", "")
    if name in ("24/bookmark", "24/heart", "24/star-outline") and (
        detail or title.startswith(("job -", "home - seeker"))
    ):
        return ("save", "product-manager" if detail else f"job-at:{id}:{y:g}")
    if name in ("24/more", "24/menu", "24/dot") and id in ACTION_SHEETS:
        return ("go", ACTION_SHEETS[id])
    if name == "24/notification" and (title.startswith("home") or title == "account"):
        return ("go", "875:10822" if employer else "371:10422")
    if name in ("24/filter", "24/filter 2"):
        target = "718:10108" if employer else "323:5321"
        return ("go", target)
    if name == "24/attach" and chat:
        return ("go", "163:3794" if employer else "332:7085")
    if name == "24/video-call" and chat:
        return ("go", "163:3205" if employer else "332:7314")
    if name == "24/send" and chat:
        return ("send", "")
    if name == "24/search" and not auth and not chat:
        return ("go", "869:12087" if employer else "323:9434")
    if name in ("24/user", "24/user-active") and title.startswith("home") and y < 150:
        return ("go", EMPLOYER_TABS["account"] if employer else CANDIDATE_TABS["account"])
    if name == "24/arrow-right" and id in ONBOARDING[:-1]:
        return ("go", next_in(ONBOARDING, id))
    if "checkbox/" in name or "radio button/" in name or "toggleswitch/" in name:
        return ("select", f"{id}:{label or name}:{y}")
    if "continue as guest" in label or label in {"change account", "switch account"}:
        return ("roles", "")
    if "forgot password" in label and id not in RESET[:-1]:
        return ("go", RESET[0])
    if label in {"log out", "logout", "sign out"}:
        return ("logout", "")
    if id in ONBOARDING[:-1]:
        if label in {"skip", "sign in", "log in", "get started"}:
            return ("go", "110:1259")
        if label in {"next", "continue", "start", "start now"}:
            return ("go", next_in(ONBOARDING, id))
    if label == "prev" and id in ONBOARDING[2:-1]:
        return ("go", ONBOARDING[ONBOARDING.index(id)-1])
    if "already have an account" in label and id in SIGNUP:
        return ("go", "110:1259")
    if label in {"job seeker", "head hunter"} and id in SIGNUP:
        return ("go", "123:5098" if label == "job seeker" else "123:5634")
    if id in {"123:5691", "123:6191", "123:6330"} and label in {"individual", "enterprise"}:
        return ("go", "123:6191" if label == "individual" else "123:6330")
    if "sign up" in label and id not in SIGNUP:
        return ("go", SIGNUP[0])
    if auth and label in {"sign in", "log in", "back to sign in"}:
        return ("signin", "") if "sign in" in title else ("go", "110:1259")
    if id in SIGNUP and (label in {"next", "continue", "skip", "sign up",
                                 "create account", "complete", "done", "save", "finish"}
                         or label.startswith("verify")):
        registration = {
            "123:4555": "123:5173", "123:5098": "123:5173",
            "123:5173": "123:5411", "123:5325": "123:5411",
            "123:5634": "123:5691", "123:5691": "123:6191",
            "123:6191": "123:6247", "123:6330": "123:6483",
            "123:6483": "123:6811", "123:6646": "123:6811",
            "123:6811": "123:6974", "123:6905": "123:6974",
        }
        if id in {"123:6247", "123:6974", "123:7050"}:
            return ("employer", "")
        if id in {"123:5411", "123:5520"}:
            return ("candidate", "")
        following = registration.get(id)
        return ("go", following) if following else None
    if id in RESET[:-1] and "already have an account" in label:
        return ("go", "110:1259")
    if id in RESET[:-1] and (label in {"next", "continue", "send", "verify", "save",
                                    "reset password", "create password", "done", "confirm",
                                    "get otp"} or label.startswith("send code")):
        return ("go", "123:2431" if id in {"123:2003", "123:2315"} else next_in(RESET, id))
    if label in {"cancel", "back", "close", "dismiss"}:
        return ("back", "")
    links = EMPLOYER_LINKS if employer else CANDIDATE_LINKS
    if label in links and links[label] != id and not auth:
        if label != "password" or "account" in title:
            return ("go", links[label])
    if chat:
        linked_chat = ("163:2520", "163:3794", "170:2351") if employer else (
            "332:6874", "332:7085", "332:7192")
        if title == "chat" and 105 < y < 742:
            return ("go", linked_chat[0])
        if label in {"gallery", "photo", "photos"}:
            return ("go", linked_chat[1])
        if label in {"files", "file"}:
            return ("go", linked_chat[2])
        if label == "send":
            return ("send", "")
    if label == "go to home":
        return ("go", "362:7964") if id == "371:9672" else ("candidate", "")
    if label == "filter candidates" or label == "filter" and employer:
        return ("go", "718:10108")
    if label == "post" and title in {"post job", "post jobs"}:
        return ("post-job", "221:4212")
    if id == "164:2084" and label == "see all":
        return ("go", "189:3447")
    if id == "362:7964" and ("quiz" in label and y > 225):
        return ("go", "371:8571")
    if label == "search" and title.startswith("job -") and "search" not in title:
        return ("go", "323:9434")
    if label == "go" and title == "job - search":
        return ("search", "323:10330")
    if label == "apply now" and ("job -" in title or title == "home - seeker"):
        return ("go", "231:3675")
    if "upload cv" in title:
        if label in {"apply", "apply now", "submit", "send", "done", "confirm"} and y > 620:
            return ("apply", "product-manager") if id == "241:5149" else ("go", "241:5149")
        if "upload" in label and "file" in label and y < 700:
            return ("go", "241:5149" if id == "241:4904" else "241:5590")
    if detail:
        if "apply" in label and (label in {"apply", "apply now", "apply job", "applied"}
                                 or label.startswith("apply for")):
            return ("go", "241:4904")
        if label in {"company", "about company", "view company", "view profile"}:
            return ("go", "233:4018")
        if label in {"see more", "show more", "see less", "show less"}:
            return ("go", "219:3558" if id != "219:3558" else "241:4761")
    if employer and title.startswith("manager post") and y > 140 and (
            label.rstrip(" ⚡️").endswith(("designer", "developer", "manager", "engineer", "analyst", "writer", "executive"))
            or label == "view details"):
        return ("go", "301:5262")
    if name in {"24/more-vertical", "24/ellipsis", "24/more-horizontal"} and id in ACTION_SHEETS:
        return ("go", ACTION_SHEETS[id])
    if employer and ("manager candidates" in title or "tab candidates" in title or title == "search"):
        if len(label.split()) in (2, 3) and y > 125 and not any(
            word in label for word in ("selected", "candidate", "data", "job", "all", "new")
        ):
            return ("go", "607:9752" if "manager" in title else "406:9031")
    if not employer and (title.startswith("job -") or title.startswith("home")) and (
        label.rstrip(" ⚡️").endswith(("designer", "developer", "manager", "engineer", "analyst", "writer", "executive"))
        or label in {"view job", "job details"}
    ):
        return ("go", "231:3675")
    if not employer and title.startswith("job - search") and label in {
        "search", "show results", "apply", "view results", "find jobs"
    }:
        return ("search", "323:10330")
    if employer and title == "search" and label in {"search", "find candidates"}:
        return ("search", "869:12087")
    if label == "tmrw.studio" and id == "128:3119" or (
        label.startswith("hello ") and title == "home - seeker"
    ):
        return ("roles", "")
    if title == "account" and label in {"hieu nguyen", "tmrw.studio", "jobby."}:
        return ("roles", "")
    if employer and title == "payment" and label in {"pay", "pay now", "checkout"}:
        return ("notice", "Payment preview is complete")
    if employer and title in {"service packages", "service pakage"} and (
        label.startswith(("buy", "purchase", "subscribe")) or "$" in label
    ):
        return ("go", "862:9815")
    if title.startswith("programming language") and label in {
        "start", "start quiz", "play", "start now", "start test"
    }:
        return ("go", "371:8571")
    if id in {"371:8571", "371:8917", "371:10307"}:
        if label in {"we don't need usability", "early in the sdlc",
                     "after selling the product", "none of above"}:
            return ("quiz-answer", label)
        if label == "hint":
            return ("go", "371:9039")
        if label == "submit":
            return ("quiz-submit", id)
    if id == "371:9039" and label.startswith("take"):
        return ("go", "371:8917")
    if id in {"371:9192", "371:9390"} and label == "next question":
        return ("go", "371:10307")
    if label in {"continue", "next"} and id in VARIANTS:
        return ("go", VARIANTS[id][-1])
    if label in {"save", "submit", "confirm", "done", "save changes", "update"} and y > 100:
        return ("notice", "Changes saved for this demo")
    if label in {"follow", "unfollow", "select", "accept", "join now"}:
        return ("select", f"{id}:{label}:{y}")
    return None


def controls_for(id, title, role, nodes, height, footer_h):
    by_id = {n[0]: n for n in nodes}
    text_nodes = [n for n in nodes if n[2] == "TEXT" and len(n) > 8 and n[8]]
    inputs = []
    actions = []

    def descendants(candidate, ancestor):
        parent = candidate[7]
        for _ in range(10):
            if parent == ancestor:
                return True
            if parent not in by_id:
                return False
            parent = by_id[parent][7]
        return False

    def add(rect, label, action, value="", on_footer=False):
        x, y, width, tall = rect
        bound = footer_h if on_footer else height-footer_h
        x2, y2 = min(x+width, 375), min(y+tall, bound)
        x, y = max(x, 0), max(y, 0)
        if x2-x < 3 or y2-y < 3:
            return
        box = [round(v, 1) for v in (x, y, x2-x, y2-y)]
        target = inputs if action == "field" else actions
        if any(row[:4] == box or (row[4:7] == [label, action, value]
                                 and abs(row[1]-y) < 12
                                 and abs(row[0]-x) < 35) for row in target):
            return
        target.append(box + [label, action, value, on_footer])

    if footer_h > 36:
        tabs = EMPLOYER_TABS if role == "employer" else CANDIDATE_TABS
        labels = ["Home", "Search", "Post", "Chat", "Account"] if role == "employer" else [
            "Home", "Jobs", "Chat", "Quiz", "Account"]
        for index, label in enumerate(labels):
            add((index*75, 0, 75, footer_h-28), label, "tab", tabs[label.lower()], True)

    for n in nodes:
        node, name, kind, x, y, width, tall, parent = n[:8]
        if y >= height-footer_h-1 or x >= 375 or y < -2:
            continue
        word = plain(name)
        header_search = (word.startswith("search/") and title.lower().startswith("job -")
                         and "search" not in title.lower())
        if header_search:
            add((x, y, width, tall), "Search jobs", "go", "323:9434")
        if not header_search and kind == "INSTANCE" and any(word.startswith(p) for p in (
            "field/", "password/", "search/", "textarea/", "input/", "dropdown/"
        )) and (width >= 75 and tall >= 25 or kind == "INSTANCE" and width >= 32 and "otp" in title.lower()):
            labels = [m[8] for m in text_nodes if descendants(m, node)]
            near = [m[8] for m in text_nodes if m[7] == parent and m[4] < y and m[4]+m[6] >= y-31]
            placeholder = plain(" ".join(near + labels))
            key = "password" if "password" in placeholder or "password" in word else (
                "email" if "email" in placeholder else "phone" if "phone" in placeholder
                else "search" if "search" in word else re.sub(r"[^a-z0-9]+", "-", placeholder).strip("-")[:40])
            if plain(title).startswith("chat"):
                key = "message"
            label = next((s for s in labels if plain(s).startswith(("enter ", "search", "type "))),
                         (near or labels or [name.split("/")[0]])[-1])
            inset = 16 if width > 100 else 6
            if word.startswith("search/"):
                inset += 24
            pad = 44 if key == "password" or word.startswith("search/") else 15
            add((x+inset, y+5, width-inset-pad, tall-10), label, "field", key or node)
        if len(n) > 11 and n[11]:
            add((x, y, width, tall), name, "go", n[11][0])
        if kind == "TEXT" and len(n) > 8 and n[8]:
            label = n[8].replace("\n", " ")
            instruction = find_action(id, title, role, label, name, y)
            if len(label) > 110 or not instruction:
                continue
            button = by_id.get(parent)
            if instruction[0] == "quiz-answer":
                x, y, width, tall = 16, y-32, 343, 72
            elif button and button[2] == "INSTANCE" and plain(button[1]).startswith("button"):
                x, y, width, tall = button[3:7]
            else:
                x, y, width, tall = x-6, y-5, width+12, tall+10
            add((x, y, width, tall), label, *instruction)
        elif kind in {"INSTANCE", "FRAME"} and width <= 60 and tall <= 64:
            instruction = find_action(id, title, role, "", name, y)
            if instruction:
                add((x-6, y-6, width+12, tall+12), name.split("/")[-1].replace("-", " "), *instruction)

    if id in {"332:6874", "163:2520"}:
        if not any(row[6] == "message" for row in inputs):
            message = next((n for n in text_nodes if plain(n[8]) == "type a message"), None)
            y = message[4]-8 if message else height-footer_h-68
            add((65, y, 188, 35), "Type a message", "field", "message")
        if not any(row[5] == "send" for row in actions):
            add((310, height-footer_h-53, 48, 40), "Send", "send")
    if title.startswith("Home") and id in {"164:2084", "128:3119"}:
        add((16, 56, 54, 60), "Switch between Candidate and Employer", "roles")
    if id == "320:4938":
        add((16, 164, 343, 72), "Your work criteria", "go", "323:5321")
    if id == "362:7964":
        add((16, 39, 44, 46), "Home", "tab", "164:2084")
        add((246, 39, 42, 44), "Leaderboard", "go", "362:8434")
        add((291, 39, 71, 44), "How to get more turns", "go", "363:9798")
    if id == "128:3119":
        for x, y, key, destination in (
            (25, 639, "Manager Post", "175:2686"),
            (156, 639, "Manager Candidates", "602:9397"),
            (294, 639, "Service Packages", "823:10213"),
            (25, 757, "Loyalty", "841:10307"),
            (155, 757, "Gift", "841:9997"),
        ):
            add((x, y, 73, 98), key, "go", destination)
    if id in {"231:3675", "219:3558", "241:4761"}:
        add((310, 49, 44, 43), "Save job", "save", "product-manager")
    if id == "110:1259":
        add((294, 51, 66, 29), "Choose a role", "roles")
    if id in ONBOARDING[:-1] and not any(row[6] == next_in(ONBOARDING, id) for row in actions):
        add((16, height-footer_h-75, 343, 62), "Next", "go", next_in(ONBOARDING, id))
    if not title.startswith("Home") and not any(row[5] == "back" for row in actions) and 0 < footer_h < 40:
        add((8, 49, 43, 42), "Back", "back")
    return actions + inputs


def bitmap_frame(path):
    with Image.open(path) as image:
        width, height = image.size
        scale = 375 / width
        pixel = image.convert("RGB").getpixel((0, 0))
        root = ET.Element(f"{{{SVG}}}svg", {"data-bg": "#%02x%02x%02x" % pixel})
        for top in range(0, height, 600):
            bottom = min(top+600, height)
            target = io.BytesIO()
            image.crop((0, top, width, bottom)).save(target, "WEBP", quality=93, method=4)
            ET.SubElement(root, f"{{{SVG}}}image", {
                "y": f"{top*scale:.3f}", "width": "375",
                "height": f"{(bottom-top)*scale:.3f}",
                f"{{{XLINK}}}href": "data:image/webp;base64," +
                base64.b64encode(target.getvalue()).decode("ascii"),
            })
    return root


def raw_svg(path):
    root = ET.parse(path).getroot()
    root.attrib.pop("id", None)
    return root


def image_data(value, element):
    try:
        width, height = (float(element.get(key, "0").removesuffix("px"))
                         for key in ("width", "height"))
    except ValueError:
        width = height = 375
    limit = min(800, max(64, math.ceil(max(width, height)*2/32)*32))
    key = (value, limit)
    if key in IMAGE_CACHE:
        return IMAGE_CACHE[key]
    try:
        _, content = value.split(",", 1)
        raw = base64.b64decode(content)
        if len(raw) < 1800:
            return value
        with Image.open(io.BytesIO(raw)) as image:
            image.thumbnail((limit, limit))
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
            target = io.BytesIO()
            image.save(target, "WEBP", quality=87, method=3)
            optimized = target.getvalue()
        result = value if len(optimized) >= len(raw) else (
            "data:image/webp;base64," + base64.b64encode(optimized).decode("ascii"))
    except (ValueError, OSError):
        return value
    IMAGE_CACHE[key] = result
    return result


def clean(root):
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag in (f"{{{SVG}}}filter", f"{{{SVG}}}effect", f"{{{SVG}}}mask"):
                parent.remove(child)
    for element in root.iter():
        for key in ("customFrame", "filter", "mask"):
            element.attrib.pop(key, None)
    refs = set()
    defs = [n for n in root.iter(f"{{{SVG}}}defs")]
    indexed = {n.get("id"): n for parent in defs for n in parent if n.get("id")}

    def collect(element):
        for key, value in element.attrib.items():
            matches = re.findall(r"url\(#([^)]*)\)", value)
            if key.endswith("href") and value.startswith("#"):
                matches.append(value[1:])
            for ref in matches:
                if ref in indexed and ref not in refs:
                    refs.add(ref)
                    for desc in indexed[ref].iter():
                        collect(desc)

    for element in root.iter():
        if element.tag != f"{{{SVG}}}defs":
            collect(element)
    for parent in defs:
        for node in list(parent):
            if node.get("id") and node.get("id") not in refs:
                parent.remove(node)
    for element in root.iter(f"{{{SVG}}}image"):
        for attribute in ("href", f"{{{XLINK}}}href"):
            value = element.attrib.get(attribute, "")
            if value.startswith("data:image/") and not value.startswith("data:image/webp;"):
                element.set(attribute, image_data(value, element))
    return root


def footer_layout(root, nodes, height):
    tabs = [n for n in nodes if n[1].lower().startswith("tabbar/")
            and height-130 < n[4] < height-45]
    indicators = [n for n in nodes if "native / home indicator" in n[1].lower()
                  and height-39 <= n[4] < height]
    tab_names = {n[1] for n in tabs}
    tab_group = next((n for n in root if n.get("id") in tab_names), None)
    if tab_group is not None:
        top = next(n[4] for n in tabs if n[1] == tab_group.get("id"))
        return top, [tab_group]
    if root.get("data-bg"):
        top = tabs[0][4] if tabs else indicators[0][4] if indicators else height
        return top, list(root) if top < height else []
    indicator = next((n for n in root if "native / home indicator" in n.get("id", "").lower()), None)
    if indicator is not None and indicators:
        return indicators[0][4], [indicator]
    return height, []


def layer(root, children, height, offset=0.0):
    new = ET.Element(f"{{{SVG}}}svg", {
        "viewBox": f"0 0 375 {height:g}", "width": "375", "height": f"{height:g}", "fill": "none",
    })
    for defs in root.findall(f"{{{SVG}}}defs"):
        new.append(copy.deepcopy(defs))
    group = new
    if offset:
        group = ET.SubElement(new, f"{{{SVG}}}g", {"transform": f"translate(0 {-offset:g})"})
    for node in children:
        group.append(copy.deepcopy(node))
    return clean(new)


def write_svg(root, name=None):
    if name is None:
        identifiers = {}
        for node in root.iter():
            if "id" in node.attrib:
                key = node.attrib["id"]
                identifiers.setdefault(key, f"d{len(identifiers)}")
                node.set("id", identifiers[key])
        for node in root.iter():
            for key, value in node.attrib.items():
                if value.startswith("url(#") and value[5:-1] in identifiers:
                    node.set(key, "url(#" + identifiers[value[5:-1]] + ")")
    data = ET.tostring(root, encoding="utf-8")
    if name is None:
        name = "footer-" + hashlib.sha256(data).hexdigest()[:12] + ".svg"
    path = ASSETS / name
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)
    return name


def background(root):
    value = root.get("data-bg") or next((n.get("fill") for n in root
        if n.tag.endswith("}rect") and n.get("fill", "").startswith(("rgb", "#"))), "#ffffff")
    if value.startswith("#") and len(value) == 7:
        return 0xff000000 | int(value[1:], 16)
    components = re.findall(r"[0-9.]+", value)
    if len(components) >= 3:
        r,g,b = [min(255, int(float(c))) for c in components[:3]]
        return 0xff000000 | r << 16 | g << 8 | b
    return 0xffffffff


def tabs_asset(source, role, nodes, height):
    tabs = [n for n in nodes if n[1].lower().startswith("tabbar/")
            and height-130 < n[4] < height-34]
    if not tabs:
        return None
    tab = tabs[0]
    kind = tab[1].split("/")[-1].lower().removeprefix("empl-").removesuffix("-active")
    if kind == "quizz":
        kind = "quiz"
    style = source / "footers" / f"{role}-{kind}.svg"
    return (tab[4], style) if style.exists() else None


def generate(source):
    ASSETS.mkdir(parents=True, exist_ok=True)
    index = json.loads((source / "index.json").read_text(encoding="utf-8"))
    included_ids = {row[1] for row in index}
    screens = []
    missing = []
    for role, id, title, height in index:
        role = role.lower()
        name = id.replace(":", "-")
        model = source / "full" / f"{name}.json"
        source_svg = source / "svg" / f"{name}.svg"
        source_png = source / "svg" / f"{name}.png"
        if not model.exists() or not (source_svg.exists() or source_png.exists()):
            missing.append((id, title, model.exists(), source_svg.exists()))
            continue
        try:
            if source_svg.exists():
                root = flutter_svg(raw_svg(source_svg))
                origin = "pixso-svg"
            else:
                root = bitmap_frame(source_png)
                origin = "pixso-png"
        except ET.ParseError as exc:
            missing.append((id, title, str(exc)))
            continue
        metadata = json.loads(model.read_text(encoding="utf-8"))
        nodes = metadata["nodes"]
        height = float(metadata["height"])
        fixed_tab = tabs_asset(source, role, nodes, height)
        end, footer = footer_layout(root, nodes, height)
        body_elements = [n for n in root if
                         (n not in footer or n.tag == f"{{{SVG}}}image")
                         and not n.tag.endswith("}defs")]
        if fixed_tab is not None:
            end, tab_file = fixed_tab
            footer_root = clean(raw_svg(tab_file))
            bounds = next(n for n in footer_root if n.get("id", "").startswith("Tabbar/"))
            left, top, width, height_footer = (float(bounds.get(k, "0"))
                       for k in ("x", "y", "width", "height"))
            footer_root.set("width", f"{width:g}")
            footer_root.set("height", f"{height_footer:g}")
            footer_root.set("viewBox", f"{left:g} {top:g} {width:g} {height_footer:g}")
            footer_asset = write_svg(footer_root)
        else:
            height_footer = height-end
            footer_asset = write_svg(layer(root, footer, height_footer, end)) if footer else None
        body = write_svg(layer(root, body_elements, end), f"screen-{name}.svg")
        controls = controls_for(id, title, role, nodes, end + height_footer, height_footer)
        screens.append(dict(id=id, title=title, role=role, height=end, color=background(root),
                            asset=body, footer=footer_asset, footerHeight=height_footer, source=origin,
                            controls=[c for c in controls if c[5] not in ("go","search","tab")
                                      or c[6] in included_ids]))
    present_ids = {row["id"] for row in screens}
    for screen in screens:
        screen["controls"] = [c for c in screen["controls"]
                              if c[5] not in ("go","search","tab") or c[6] in present_ids]
    (ASSETS / "screens.json").write_text(
        json.dumps(screens, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(screens)} screens · {len(missing)} missing · {sum(len(r['controls']) for r in screens)} controls")
    for item in missing:
        print(*item)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    generate(parser.parse_args().source)
