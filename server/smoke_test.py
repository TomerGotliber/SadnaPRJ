"""End-to-end smoke test hitting the running FastAPI backend.

Run AFTER `uvicorn app.main:app` is up. Exercises the data flow and, in
particular, proves the teacher's invariant: adding a song and adding a phrase
both keep PHRASE_OCCURRENCES in sync.
"""

import sys
import urllib.error
import urllib.request
import json

BASE = "http://localhost:8000"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main():
    ok = lambda c: 200 <= c < 300
    print("health:", call("GET", "/api/health"))

    # Two songs that share the phrase "hello world".
    call("POST", "/api/songs", {"song": {"title": "Song A", "artist": "X", "release_year": 2001},
                                "lyrics": "hello world hello\nthis is the first line\n\nhello world again"})
    call("POST", "/api/songs", {"song": {"title": "Song B", "artist": "Y", "release_year": 2002},
                                "lyrics": "nothing to see\nhello world over here"})
    s, songs = call("GET", "/api/songs")
    print(f"songs ({len(songs)}):", [(x['title'], x['word_count']) for x in songs])

    # Add the phrase AFTER the songs already exist -> sync must backfill.
    call("POST", "/api/phrases", {"text": "hello world"})
    s, phrases = call("GET", "/api/phrases")
    pid = phrases[0]["id"]
    print("phrases:", phrases)

    ids = [x["id"] for x in songs]
    s, res = call("POST", "/api/concordance/phrase",
                  {"phraseId": pid, "songIds": ids, "limit": 50, "contextWords": 3})
    print("phrase search totalCount:", res["totalCount"], "(expect 3: 2 in A + 1 in B)")
    for d in res["data"]:
        print("   ", d["songTitle"], "| v", d["verseNumber"], "l", d["lineNumber"],
              "|", d["before"], "[", d["match"], "]", d["after"])

    # Add a THIRD song after the phrase exists -> sync must pick it up too.
    call("POST", "/api/songs", {"song": {"title": "Song C", "artist": "Z", "release_year": 2003},
                                "lyrics": "say hello world to everyone"})
    s, songs2 = call("GET", "/api/songs")
    ids2 = [x["id"] for x in songs2]
    s, res2 = call("POST", "/api/concordance/phrase",
                   {"phraseId": pid, "songIds": ids2, "limit": 50, "contextWords": 3})
    print("phrase totalCount after new song:", res2["totalCount"], "(expect 4)")

    # Word search + a couple of stats.
    s, w = call("POST", "/api/concordance/word",
                {"word": "hello", "songIds": ids2, "limit": 50, "contextWords": 2})
    print("word 'hello' totalCount:", w["totalCount"])
    s, stats = call("POST", "/api/concordance/stats", {"songIds": ids2})
    print("stats:", [(d["song"], d["count"]) for d in stats["data"]])
    s, mu = call("POST", "/api/concordance/most-used", {"songIds": ids2, "limit": 5})
    print("most-used:", [(d["word"], d["count"]) for d in mu["data"]])

    # XML round-trip export.
    req = urllib.request.Request(BASE + "/api/export.xml")
    with urllib.request.urlopen(req) as r:
        xml = r.read().decode()
    print("export.xml bytes:", len(xml), "| has <phrase>:", "<phrase" in xml)

    print("\nSMOKE TEST PASSED" if res2["totalCount"] == 4 else "\nUNEXPECTED RESULT")


if __name__ == "__main__":
    main()
