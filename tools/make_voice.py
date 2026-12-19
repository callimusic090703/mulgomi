"""scripts/이름.txt 마다 voice/이름.mp3 와 voice/이름.json(단어 시간)을 만든다. 이미 있으면 건너뛴다."""
import base64, json, os, pathlib, sys, urllib.error, urllib.request

API = "https://api.typecast.ai"
VOICE, MODEL, TEMPO = "필재", "ssfm-v30", 1.3
MAX_CHARS = 1500      # 한 편 최대 글자 수
MAX_FILES = 3         # 한 번에 만드는 최대 편수 (크레딧 보호)

key = os.environ.get("TYPECAST_API_KEY", "").strip()
if not key:
    print("::warning::TYPECAST_API_KEY 가 아직 없습니다. 저장소 Settings > Secrets 에 넣어 주세요.")
    sys.exit(0)

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-API-KEY": key, "Content-Type": "application/json", "User-Agent": "mulgomi/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"::error::타입캐스트 오류 {e.code}: {e.read().decode(errors='replace')[:300]}")

todo = [p for p in sorted(pathlib.Path("scripts").glob("*.txt"))
        if not pathlib.Path("voice", p.stem + ".mp3").exists()]
if not todo:
    print("새 대본이 없습니다.")
    sys.exit(0)

voices = call("GET", f"/v3/voices?model={MODEL}")
hit = [v for v in voices if v["voice_name"].get("kor") == VOICE]
if not hit:
    near = [v["voice_name"].get("kor") for v in voices if VOICE in str(v["voice_name"].get("kor"))]
    sys.exit(f"::error::{MODEL} 에서 '{VOICE}' 를 찾지 못했습니다. 비슷한 이름: {near}")

for p in todo[:MAX_FILES]:
    text = " ".join(p.read_text(encoding="utf-8").split())
    if not 0 < len(text) <= MAX_CHARS:
        sys.exit(f"::error::{p.name}: 글자 수 {len(text)} (1~{MAX_CHARS} 만 가능)")
    r = call("POST", "/v1/text-to-speech/with-timestamps", {
        "voice_id": hit[0]["voice_id"], "text": text, "model": MODEL, "language": "kor",
        "output": {"audio_format": "mp3", "audio_tempo": TEMPO}})
    out = pathlib.Path("voice", p.stem)
    out.with_suffix(".json").write_text(json.dumps(
        {"voice": VOICE, "tempo": TEMPO, "duration": r["audio_duration"], "words": r["words"],
         "characters": r["characters"]}, ensure_ascii=False), encoding="utf-8")
    out.with_suffix(".mp3").write_bytes(base64.b64decode(r["audio"]))
    print(f"{p.name}: {len(text)}자, {r['audio_duration']}초")
