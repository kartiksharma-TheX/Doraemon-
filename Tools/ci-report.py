"""Posts the errors, build sizes and launch result of this workflow run as checks on the commit."""
import base64, glob, json, os, re, subprocess, urllib.error, urllib.request

REPO, RUN, SHA = (os.environ[k] for k in ("GITHUB_REPOSITORY", "RUN", "GITHUB_SHA"))
LIMIT = 60000  # a check holds 65535 characters
ERROR = re.compile(r"error CS|Shader error|\bException\b|\berror\b:|##\[error\]|FAILURE:|BuildFailed|Aborting batchmode|cannot be found|No space left|No seat|\berrors?\b", re.I)
NOISE = re.compile(r"Start importing|Licensing::|0 errors|\(at \./Library|echo \"::error")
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
    if job["conclusion"] != "failure":
        continue
    # Drop the time stamp in front of each line.
    lines = [l.split(" ", 1)[-1] for l in log_of(job["id"]).splitlines()]
    errors = list(dict.fromkeys(l for l in lines if ERROR.search(l) and not NOISE.search(l)))
    stop = next((i for i, l in enumerate(lines) if STOP.search(l)), len(lines))
    post(f"Log: {job['name']}", f"{len(lines)} lines, {len(errors)} different error lines", "ERRORS\n" + "\n".join(l[:600] for l in errors)[:20000] + "\n\nBEFORE IT STOPPED\n" + "\n".join(l[:400] for l in lines[max(0, stop - 400):stop + 15])[-39000:])

sizes = "\n".join(open(f).read().strip() for f in glob.glob("in/*/sizes.txt")) or "Nothing was built."
result = "\n".join(open(f).read().strip() for f in glob.glob("in/launch-evidence/result.txt")) or "The APK was not launched."
picture = ""
if os.path.exists("in/launch-evidence/screen.png"):
    subprocess.run("sudo apt-get -qq install -y imagemagick >/dev/null; convert in/launch-evidence/screen.png -resize 960x960 -quality 60 -define jpeg:extent=40KB screen.jpg", shell=True)
    if os.path.exists("screen.jpg"):
        picture = base64.b64encode(open("screen.jpg", "rb").read()).decode()
post("Build report", f"{sizes}\n\n{result}", picture)
