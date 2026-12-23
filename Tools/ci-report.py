"""Posts the errors, build sizes and launch result of this workflow run as checks on the commit."""
import base64, glob, json, os, re, subprocess, urllib.error, urllib.request

REPO, RUN, SHA = (os.environ[k] for k in ("GITHUB_REPOSITORY", "RUN", "GITHUB_SHA"))
LIMIT = 60000  # a check holds 65535 characters
ERROR = re.compile(r"error CS|Shader error|\bException\b|\berror\b:|##\[error\]|FAILURE:|BuildFailed|Aborting batchmode|cannot be found|No space left|No seat|\berrors?\b", re.I)
NOISE = re.compile(r"Start importing|Licensing::|0 errors|\(at \./Library|echo \"::error")
WARNING = re.compile(r"Art/Downloaded|Resources/Props|get-assets|^\w+ ok$|\bwarning\b(?!.*(?:PackageCache|CS\d{4}))|failed to import|Cache (?:hit|not|restored|saved)", re.I)
STOP = re.compile(r"BuildFailedException|threw exception|Aborting batchmode|Scripts have compiler errors")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(path, body=None):
    request = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}", json.dumps(body).encode() if body else None,
                                     {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request) as r:
        return json.load(r)


def log_of(job):
    """The log is on another host, which must not be sent the token."""
    request = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/jobs/{job}/logs", headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    try:
        urllib.request.build_opener(NoRedirect).open(request)
        return "GitHub gave no address for the log."
    except urllib.error.HTTPError as e:
        if e.code != 302:
            return f"GitHub refused the log: {e.code} {e.read().decode(errors='replace')}"
        with urllib.request.urlopen(e.headers["Location"]) as r:
            return r.read().decode("utf-8", "replace")


def post(name, summary, text):
    api("check-runs", {"name": name, "head_sha": SHA, "status": "completed", "conclusion": "neutral",
                       "output": {"title": name, "summary": summary[:LIMIT], "text": text[:LIMIT]}})


for job in api(f"actions/runs/{RUN}/attempts/1/jobs?per_page=50")["jobs"]:
    built = job["conclusion"] == "success" and "(" in job["name"]
    if job["conclusion"] != "failure" and not built:
        continue
    # Drop the time stamp in front of each line.
    lines = [l.split(" ", 1)[-1] for l in log_of(job["id"]).splitlines()]
    if built:  # a green build can still have skipped something
        said = list(dict.fromkeys(l for l in lines if WARNING.search(l)))
        post(f"Notes: {job['name']}", f"{len(lines)} lines, {len(said)} worth a look", "\n".join(l[:300] for l in said))
        at = next((i for i, l in enumerate(lines) if "textures are missing" in l), None)
        if at: post(f"Around it: {job['name']}", str(at), "\n".join(l[:260] for l in lines[max(0, at - 170):at + 25]))
        continue
    errors = list(dict.fromkeys(l for l in lines if ERROR.search(l) and not NOISE.search(l)))
    stop = next((i for i, l in enumerate(lines) if STOP.search(l)), len(lines))
    post(f"Log: {job['name']}", f"{len(lines)} lines, {len(errors)} different error lines", "ERRORS\n" + "\n".join(l[:600] for l in errors)[:20000] + "\n\nBEFORE IT STOPPED\n" + "\n".join(l[:400] for l in lines[max(0, stop - 400):stop + 15])[-39000:])

sizes = "\n".join(open(f).read().strip() for f in glob.glob("in/*/sizes.txt")) or "Nothing was built."
results = [f"{f.split('/')[1]}: {open(f, encoding='utf-8-sig').read().strip()}" for f in sorted(glob.glob("in/launch-*/result.txt"))]
post("Build report", f"{sizes}\n\n" + ("\n".join(results) or "Nothing was launched."), open("assets.txt").read() if os.path.exists("assets.txt") else "")
for f in sorted(glob.glob("in/launch-*/unity.txt")):
    post(f"Player log: {f.split('/')[1]}", "What the game logged", open(f, encoding="utf-8", errors="replace").read())
subprocess.run("sudo apt-get -qq install -y imagemagick >/dev/null", shell=True)
for f in sorted(glob.glob("in/launch-*/*.png")):
    subprocess.run(["convert", f, "-resize", "1280x1280", "-quality", "75", "-define", "jpeg:extent=45KB", "shot.jpg"])
    if os.path.exists("shot.jpg"):
        post(f"Picture: {f[10:-4]}", "JPEG in base64", base64.b64encode(open("shot.jpg", "rb").read()).decode())
        os.remove("shot.jpg")
