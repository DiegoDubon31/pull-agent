# pull-agent/entrypoint.py
import json, os, subprocess, time, hashlib, hmac
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("DEPLOY_TOKEN", "")
ALLOW = json.load(open("/app/projects.json"))
HOST  = os.environ.get("BIND_ADDR", "0.0.0.0")
PORT  = int(os.environ.get("PORT", "8000"))

def run(cmd):
    return subprocess.check_call(["/bin/sh","-lc",cmd])

def safe_path(p):
    # evita path traversal
    return os.path.realpath(p).startswith("/work/")

def checkout(path, target):
    if len(target) == 40 and all(c in "0123456789abcdef" for c in target.lower()):
        ref = target                   # commit exacto
        cmd = f"cd {path} && git fetch --prune && git checkout -f {ref}"
    else:
        branch = target or "main"      # rama
        ref = f"origin/{branch}"
        cmd = f"cd {path} && git fetch --prune && git checkout -f {ref}"
    run(cmd)

def log(line):
    with open("/var/log/pull-agent.log","a") as f:
        f.write(line+"\n")

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/deploy":
            return self._res(404,b"")
        # Auth
        auth = self.headers.get("Authorization","")
        if not auth.startswith("Bearer ") or auth.split(" ",1)[1] != TOKEN:
            return self._res(401,b"unauthorized")
        # Body
        try:
            length = int(self.headers.get("Content-Length","0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            project = data.get("project","")
            target  = data.get("commit") or data.get("branch") or "main"
            build   = str(data.get("build",""))
        except Exception:
            return self._res(400,b"bad json")

        conf = ALLOW.get(project)
        if not conf: return self._res(403,b"project not allowed")
        path = conf["path"]
        if not safe_path(path): return self._res(403,b"bad path")

        ts = time.strftime("%Y-%m-%dT%H:%M:%S")
        ip = self.client_address[0]
        try:
            checkout(path, target)
            if conf.get("post"):
                # ejemplo: composer/npm/migrations, si lo necesitas
                pass
            log(f"{ts} ip={ip} project={project} target={target} build={build} ok")
            return self._res(200,b"ok")
        except subprocess.CalledProcessError as e:
            log(f"{ts} ip={ip} project={project} target={target} build={build} error={e.returncode}")
            return self._res(500,b"deploy fallido nuevo")

    def _res(self, code, body):
        self.send_response(code); self.end_headers(); self.wfile.write(body)

HTTPServer((HOST, PORT), H).serve_forever()
