"""스트리밍 전후 "첫 내용이 보이기까지 걸리는 시간" 비교 (2026-10-24) — 개발용 오프라인 스크립트.

같은 실행 안에서 기존 API(다 만들어져야 응답)와 스트리밍 API(만들어지는 대로 한 줄씩)를 번갈아 3회씩 호출한다.
스트리밍은 TestClient로는 응답을 모아서 받아버려서, 실제 서버를 띄워 HTTP로 잰다.

실행 (프로젝트 루트에서, 터미널 2개):
    python -c "import sys;sys.path.insert(0,'frontend/api');import uvicorn,roadmap;uvicorn.run(roadmap.app,port=8091)"
    cd frontend/api && python ../../perf/streaming_ttft.py
결과는 화면에 출력(정리본: docs/test-results/streaming.md). 임시 계정을 만들어 쓰고 지운다.
"""
import sys, os, time, uuid, json, httpx
sys.path.insert(0, '.')
import core
from supabase import create_client
url, anon = core._supabase_url(), core._anon_key()
admin = create_client(url, os.environ["SUPABASE_SERVICE_KEY"])
email, pw = f"tt-{uuid.uuid4().hex[:8]}@example.com", "Tt-pass-12345"
uid = admin.auth.admin.create_user({"email": email, "password": pw, "email_confirm": True}).user.id
res = {"rm_old": [], "rm_new_first": [], "rm_new_total": [], "ln_old": [], "ln_new_first": [], "ln_new_total": []}
try:
    tok = httpx.post(f"{url}/auth/v1/token?grant_type=password", headers={"apikey": anon}, json={"email": email, "password": pw}).json()["access_token"]
    H = {"Authorization": f"Bearer {tok}"}
    rid = admin.table("resume").insert({"user_id": uid, "title": "s", "is_default": True}).execute().data[0]["id"]
    ts = admin.table("techstack").select("id").in_("name", ["Java", "Python"]).execute().data
    admin.table("usertech").insert([{"user_id": uid, "techstack_id": t["id"]} for t in ts]).execute()
    c = httpx.Client(base_url="http://127.0.0.1:8091", timeout=180, headers=H)
    def stream(path, body, want):
        t0 = time.perf_counter(); first = None
        with c.stream("POST", path, json=body) as r:
            for line in r.iter_lines():
                if not line: continue
                ev = json.loads(line)
                if ev["type"] == "error": raise RuntimeError(ev["detail"])
                if first is None and ev["type"] in want: first = time.perf_counter() - t0
        return first, time.perf_counter() - t0
    for r in range(3):
        t = time.perf_counter(); c.post("/api/roadmap", json={"job_id": 12230, "resume_id": rid, "force": True}).raise_for_status(); res["rm_old"].append(time.perf_counter() - t); time.sleep(3)
        f, tot = stream("/api/roadmap/stream", {"job_id": 12230, "resume_id": rid, "force": True}, ("steps",)); res["rm_new_first"].append(f); res["rm_new_total"].append(tot); time.sleep(3)
        t = time.perf_counter(); c.post("/api/roadmap/learning", json={"job_id": 12230}).raise_for_status(); res["ln_old"].append(time.perf_counter() - t); time.sleep(3)
        f, tot = stream("/api/roadmap/learning/stream", {"job_id": 12230}, ("tech",)); res["ln_new_first"].append(f); res["ln_new_total"].append(tot); time.sleep(3)
        print(f"[{r+1}] " + ", ".join(f"{k}={v[-1]:.2f}" for k, v in res.items()), flush=True)
finally:
    admin.auth.admin.delete_user(uid); print("deleted")
avg = lambda v: sum(v) / len(v)
print("AVG " + ", ".join(f"{k}={avg(v):.2f}" for k, v in res.items()))
print("RAW", json.dumps({k: [round(x, 2) for x in v] for k, v in res.items()}))
