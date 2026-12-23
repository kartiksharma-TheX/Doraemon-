"""Posts the errors, build sizes and launch result of this workflow run as checks on the commit."""
import base64, glob, json, os, re, subprocess

REPO, RUN, SHA = (os.environ[k] for k in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_SHA"))
LIMIT = 60000  # a check holds 65535 characters
ERROR = re.compile(r"error CS|Shader error|\bException\b|\berror\b:|##\[error\]|FAILURE:|BuildFailed|Aborting batchmode|cannot be found|No space left|licen[sc]", re.I)


def api(path, body=None):
    cmd = ["gh", "api", f"repos/{REPO}/{path}"] + (["--input", "-"] if body else [])
    return subprocess.run(cmd, input=json.dumps(body) if body else None, capture_output=True, text=True, errors="replace").stdout


def post(name, summary, text):
    api("check-runs", {"name": name, "head_sha": SHA, "status": "completed", "conclusion": "neutral",
                       "output": {"title": name, "summary": summary[:LIMIT], "text": text[:LIMIT]}})


for job in json.loads(api(f"actions/runs/{RUN}/jobs?per_page=50"))["jobs"]:
    if job["conclusion"] != "failure":
        continue
    # Drop the time stamp in front of each line.
    lines = [l.split(" ", 1)[-1] for l in api(f"actions/jobs/{job['id']}/logs").splitlines()]
    errors = list(dict.fromkeys(l for l in lines if ERROR.search(l)))
    post(f"Log: {job['name']}", f"{len(lines)} lines, {len(errors)} different error lines", "ERRORS\n" + "\n".join(errors)[:35000] + "\n\nLAST LINES\n" + "\n".join(lines[-250:])[-24000:])

sizes = "\n".join(open(f).read().strip() for f in glob.glob("in/*/sizes.txt")) or "Nothing was built."
result = "\n".join(open(f).read().strip() for f in glob.glob("in/launch-evidence/result.txt")) or "The APK was not launched."
picture = ""
if os.path.exists("in/launch-evidence/screen.png"):
    subprocess.run("sudo apt-get -qq install -y imagemagick >/dev/null; convert in/launch-evidence/screen.png -resize 960x960 -quality 60 -define jpeg:extent=40KB screen.jpg", shell=True)
    if os.path.exists("screen.jpg"):
        picture = base64.b64encode(open("screen.jpg", "rb").read()).decode()
post("Build report", f"{sizes}\n\n{result}", picture)
