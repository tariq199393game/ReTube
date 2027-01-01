"""Small YouTube helpers (search for playlists, read a playlist) through YouTube's own web API, via curl."""
import json, re, subprocess
CTX = {"client": {"clientName": "WEB", "clientVersion": "2.20241201.00.00", "hl": "ar", "gl": "EG"}}
def call(endpoint, body):
    out = subprocess.run(["curl", "-sS", "-m", "40", "-X", "POST", "-H", "Content-Type: application/json", "--data-binary",
                          json.dumps({"context": CTX, **body}), f"https://www.youtube.com/youtubei/v1/{endpoint}?prettyPrint=false"],
                         capture_output=True, text=True, timeout=60).stdout
    return json.loads(out) if out.strip().startswith("{") else {}
def walk(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key: yield v
            yield from walk(v, key)
    elif isinstance(o, list):
        for v in o: yield from walk(v, key)
def text(o):
    if not o: return ""
    if isinstance(o, str): return o
    if "simpleText" in o: return o["simpleText"]
    if "runs" in o: return "".join(r.get("text", "") for r in o["runs"])
    if "content" in o: return o["content"]
    return ""
def search_playlists(q):
    d = call("search", {"query": q, "params": "EgIQAw%3D%3D"})
    res = []
    for lv in walk(d, "lockupViewModel"):
        if lv.get("contentType") != "LOCKUP_CONTENT_TYPE_PLAYLIST": continue
        pid = lv.get("contentId", "")
        meta = lv.get("metadata", {}).get("lockupMetadataViewModel", {})
        title = text(meta.get("title"))
        rows = json.dumps(meta.get("metadata", {}), ensure_ascii=False)
        parts = re.findall(r'"content": "([^"]+)"', rows)
        owner = parts[0] if parts else ""
        cnt = 0
        for t in re.findall(r'"text": "([^"]+)"', json.dumps(lv.get("contentImage", {}), ensure_ascii=False)):
            m = re.search(r'(\d[\d,]*)', t)
            if m and ("فيديو" in t or "video" in t.lower() or "مقطع" in t): cnt = int(m.group(1).replace(",", ""))
        verified = "CHECK_CIRCLE" in rows or "verified" in rows.lower()
        res.append({"p": pid, "title": title, "owner": owner, "n": cnt, "verified": verified})
    return res

def playlist(pid, max_pages=8):
    """the videos of a playlist that play (title, id, duration), and the playlist's title / channel"""
    d = call("browse", {"browseId": "VL" + pid})
    vids, pages = [], 0
    title = text((d.get("metadata", {}).get("playlistMetadataRenderer") or {}).get("title")) if d else ""
    owner = ""
    for h in walk(d, "playlistHeaderRenderer"): owner = text(h.get("ownerText")); break
    if not owner:
        for t in walk(d, "pageHeaderViewModel"):
            owner = json.dumps(t, ensure_ascii=False); m = re.search(r'"content": "([^"]{2,60})"', owner.split('"metadata"', 1)[-1] if '"metadata"' in owner else owner); owner = m.group(1) if m else ""; break
    while d and pages < max_pages:
        pages += 1
        for v in walk(d, "playlistVideoRenderer"):
            if not v.get("isPlayable", True) or not v.get("lengthText"): continue
            vids.append({"vid": v["videoId"], "title": text(v.get("title")), "dur": text(v.get("lengthText"))})
        for lv in walk(d, "lockupViewModel"):                  # newer layout
            if lv.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO": continue
            meta = lv.get("metadata", {}).get("lockupMetadataViewModel", {})
            badges = re.findall(r'"text": "(\d{1,2}(?::\d\d){1,2})"', json.dumps(lv.get("contentImage", {})))
            if not badges: continue                             # no duration = private / removed / live
            vids.append({"vid": lv.get("contentId"), "title": text(meta.get("title")), "dur": badges[0]})
        tok = next((c.get("token") for c in walk(d, "continuationCommand") if isinstance(c, dict) and c.get("token")), None)
        if not tok: break
        d = call("browse", {"continuation": tok})
    seen = set(); vids = [v for v in vids if not (v["vid"] in seen or seen.add(v["vid"]))]
    return {"title": title, "owner": owner, "videos": vids}

def search_videos(q, pages=2, params="EgQQARgC"):
    """long videos (>20 min) for a query: vid, title, dur, owner, channel id, verified"""
    d = call("search", {"query": q, "params": params}); res = []
    for _ in range(pages):
        for v in walk(d, "videoRenderer"):
            if not v.get("lengthText"): continue
            ow = (v.get("ownerText") or {}).get("runs", [{}])[0]
            badges = json.dumps(v.get("ownerBadges", []))
            res.append({"vid": v["videoId"], "title": text(v.get("title")), "dur": text(v.get("lengthText")), "owner": ow.get("text", ""),
                        "ch": ow.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId", ""),
                        "verified": "VERIFIED" in badges or "CHECK" in badges})
        tok = next((c.get("token") for c in walk(d, "continuationCommand") if isinstance(c, dict) and c.get("token")), None)
        if not tok: break
        d = call("search", {"continuation": tok})
    return res
