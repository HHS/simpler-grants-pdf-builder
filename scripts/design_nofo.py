#!/usr/bin/env python3
"""Design a NOFO locally from Word and export a Builder design file."""

import argparse
import http.client
import json
import os
import re
import runpy
import secrets
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path
from uuid import UUID

VERSION = "0.2.0"
ACCOUNT = "local-reviewer@example.test"
MAX_REPLY = 16 * 1024 * 1024
SCRIPT = Path(__file__).resolve()
REPO = SCRIPT.parents[1]
SESSION_SECONDS = 3600


class Done(Exception):
    def __init__(self, message, hint, code=1):
        self.message, self.hint, self.code = message, hint, code


def output(**fields):
    for key, value in fields.items():
        print(f"{key}: {json.dumps(value, ensure_ascii=False)}")


def private_write(path, data):
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as f:
        f.write(data)


def private_json(path, data):
    private_write(path, json.dumps(data).encode())


def private_read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_size > 16 * 1024
        ):
            raise Done("Run state is not private.", "Start a new run.")
        return json.load(f)


def state_for(root):
    if root.is_symlink() or not root.is_dir():
        raise Done(
            "Run directory is missing or invalid.",
            "Use the run path returned by start.",
        )
    info = root.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Done(
            "Run directory is not private.", "Use the run path returned by start."
        )
    data = private_read(root / "run.json")
    UUID(data["candidate"])
    if not 1 <= data["port"] <= 65535:
        raise Done("Run state has an invalid port.", "Start a new run.")
    return data


def clean_env(root):
    return {
        "PATH": os.defpath + ":/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
        "PYTHONNOUSERSITE": "1",
        "DJANGO_SETTINGS_MODULE": "bloom_nofos.design_pilot_settings",
        "DESIGN_PILOT_ROOT": str(root),
    }


def request(data, route, payload=None):
    # No proxy, redirects, cookies, caller-supplied URLs, or arbitrary headers.
    conn = http.client.HTTPConnection("127.0.0.1", data["port"], timeout=25)
    try:
        path = f"/design-pilot/{data['candidate']}/tools/{route}"
        body = None if payload is None else json.dumps(payload).encode()
        conn.request(
            "GET" if body is None else "POST",
            path,
            body,
            {
                "Authorization": "Bearer " + data["key"],
                "Content-Type": "application/json",
            },
        )
        reply = conn.getresponse()
        content = reply.read(MAX_REPLY + 1)
    except (OSError, http.client.HTTPException):
        raise Done(
            "The local Builder is not responding.",
            "Start a fresh run if the session stopped.",
        ) from None
    finally:
        conn.close()
    if len(content) > MAX_REPLY:
        raise Done(
            "Builder response exceeds the local limit.", "Open the current review page."
        )
    if reply.status != 200:
        if reply.status == 401:
            raise Done(
                "Candidate access ended or expired.",
                "The operator can still review in Builder; start a new run for tool access.",
            )
        if reply.status == 409:
            reason = json.loads(content).get(
                "error", "The current proposal was refused."
            )
            raise Done(
                reason, "Read the latest candidate before preparing a new preflight."
            )
        raise Done(
            f"Builder returned HTTP {reply.status}.",
            "Check the local run and current candidate.",
        )
    return content


BOOTSTRAP = """
import json, os, secrets
from pathlib import Path
from django.conf import settings
from django.core.files import File
from nofos import design_pilot_host as host, design_pilot_tools as tools
from users.models import BloomUser

root = settings.DESIGN_PILOT_ROOT
doc = Path(os.environ['BUILDER_LOCAL_SOURCE'])
email = os.environ['BUILDER_LOCAL_ACCOUNT']
password = secrets.token_urlsafe(24)
owner = BloomUser.objects.create_user(email=email, password=password, group='bloom', force_password_reset=False)
with doc.open('rb') as source:
    run = host.import_candidate(owner, File(source, name=doc.name))
key, _ = tools.issue_access(owner, run.pk)
for filename, value in [
    ('review-login.txt', 'Email: ' + email + '\\nPassword: ' + password + '\\n'),
    ('candidate.json', json.dumps({'candidate': str(run.pk), 'key': key})),
]:
    with os.fdopen(os.open(root / filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
        f.write(value)
"""

EXPORT = """
import json, os, sys
from contextlib import redirect_stdout

result_stdout = sys.stdout
with redirect_stdout(sys.stderr):
    import django
    django.setup()
    from nofos.design_candidate import DesignRequestError
    from nofos.design_replay import export_candidate
    from users.models import BloomUser

    owner = BloomUser.objects.get(email=os.environ["BUILDER_LOCAL_ACCOUNT"])
    try:
        candidate, revision, build = sys.argv[1:]
        payload = export_candidate(owner, candidate, revision, build=build,
                                   link_suggestion=json.load(sys.stdin))
    except DesignRequestError as error:
        print(str(error), file=result_stdout)
        sys.exit(4)
sys.stdout.buffer.write(payload)
"""


def run_step(args, env, log, why):
    try:
        result = subprocess.run(
            args, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, timeout=120
        )
    except (OSError, subprocess.TimeoutExpired):
        raise Done(
            why, "Check the configured Builder checkout and its Python environment."
        ) from None
    if result.returncode:
        raise Done(
            why, "Check the private setup log. No document or credential was printed."
        )


def find_builder_python(override):
    def usable(path):
        # Do not resolve a venv's Python symlink: its invocation path selects the venv.
        path = Path(path).absolute()
        try:
            check = subprocess.run(
                [str(path), "-I", "-c", "import django, mammoth, constance"],
                env={"PATH": os.defpath},
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        return path if check.returncode == 0 else None

    if override:
        result = usable(override)
        if not result:
            raise Done(
                "The requested Python does not have Builder dependencies.",
                "Use the checkout's development Python or omit --python for automatic discovery.",
                2,
            )
        return result

    for path in (sys.executable, REPO / ".venv/bin/python"):
        if result := usable(path):
            return result
    if poetry := shutil.which("poetry"):
        try:
            result = subprocess.run(
                [poetry, "env", "info", "--executable"],
                cwd=REPO,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0 and result.stdout.strip():
                if python := usable(result.stdout.strip()):
                    return python
        except (OSError, subprocess.TimeoutExpired):
            pass
    raise Done(
        "No Python with Builder dependencies was found.",
        "Set up Builder's local Poetry environment (documentation/LOCAL_DEVELOPMENT.md), then retry.",
        2,
    )


def start(args):
    source = args.source.resolve()
    manage = REPO / "nofos" / "manage.py"
    # Share the host's limit without requiring Django in the launcher's Python.
    limits = runpy.run_path(
        str(manage.parent / "nofos" / "readability_upload_limits.py")
    )
    if (
        source.suffix.lower() != ".docx"
        or not source.is_file()
        or not 0 < source.stat().st_size <= limits["WORD_UPLOAD_BYTES"]
    ):
        raise Done(
            f"Expected a readable .docx up to {limits['WORD_UPLOAD_BYTES'] // limits['MIB']} MiB.",
            "Pass the Word file for this run with --source.",
            2,
        )
    if any(
        (manage.parent / "bloom_nofos" / name).exists()
        for name in (".env", ".env.docker", ".env.production")
    ):
        raise Done(
            "This checkout contains a dotenv file.",
            "Use a clean Builder checkout; do not move or change your existing settings.",
            2,
        )
    python = find_builder_python(args.python)
    root = Path(tempfile.mkdtemp(prefix="nofo-design-")).resolve()
    env = clean_env(root)
    try:
        with (root / "setup.log").open("xb") as log:
            run_step(
                [str(python), str(manage), "migrate", "--noinput"],
                env,
                log,
                "Could not initialize the local Builder database.",
            )
            run_step(
                [str(python), str(manage), "shell", "-c", BOOTSTRAP],
                {
                    **env,
                    "BUILDER_LOCAL_SOURCE": str(source),
                    "BUILDER_LOCAL_ACCOUNT": ACCOUNT,
                },
                log,
                "Builder could not import the Word source.",
            )
        data = private_read(root / "candidate.json")
        (root / "candidate.json").unlink()
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        data["port"] = port
        data["nonce"] = secrets.token_hex(16)
        worker_args = [
            sys.executable,
            str(SCRIPT),
            "_serve",
            str(root),
            data["nonce"],
            str(python),
            str(manage),
            str(port),
        ]
        with (root / "server.log").open("xb") as log:
            process = subprocess.Popen(
                worker_args,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
        try:
            deadline = time.monotonic() + 12
            while True:
                try:
                    baseline = json.loads(request(data, "read"))
                    break
                except Done:
                    if process.poll() is not None or time.monotonic() >= deadline:
                        raise Done(
                            "The localhost server failed its startup check.",
                            "Check the private server log.",
                        ) from None
                    time.sleep(0.2)
            data["pid"] = process.pid
            private_json(root / "run.json", data)
        except BaseException:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
            raise
    except Done as exc:
        raise Done(exc.message, f"{exc.hint} Run directory: {root}") from None
    url = f"http://127.0.0.1:{port}{baseline['review_url']}"
    output(
        status="candidate imported",
        run=str(root),
        review_url=url,
        reviewer_login=str(root / "review-login.txt"),
        revision=baseline["revision"],
        local_proof=configured_renderer() is not None,
        help=f"python3 scripts/design_nofo.py read --run {shlex.quote(str(root))} --out {shlex.quote(str(root / 'before.json'))}",
    )


def worker(argv):
    root, _, python, manage, port = argv
    child = subprocess.Popen(
        [python, manage, "runserver", f"127.0.0.1:{port}", "--noreload", "--insecure"],
        env=clean_env(Path(root)),
    )

    def stop(*unused):
        if child.poll() is None:
            child.terminate()

    signal.signal(signal.SIGTERM, stop)
    try:
        child.wait(timeout=SESSION_SECONDS)
    except subprocess.TimeoutExpired:
        stop()
        child.wait(timeout=10)


def worker_command(pid):
    """Return a worker's command line without requiring ``ps`` in containers."""
    try:
        command = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        command = None
    if command:
        return [part.decode(errors="replace") for part in command.split(b"\0") if part]
    try:
        owner = subprocess.run(
            ["ps", "-p", str(pid), "-o", "command="],
            text=True,
            capture_output=True,
        )
    except OSError:
        return []
    return owner.stdout if owner.returncode == 0 else []


def stop_run(data, root):
    pid = data["pid"]
    if not isinstance(pid, int) or pid < 2:
        raise Done("Invalid server process identity.", "The run directory is intact.")
    marker = [str(SCRIPT), "_serve", str(root), data["nonce"]]
    command = worker_command(pid)
    is_worker = (
        any(
            command[index : index + len(marker)] == marker
            for index in range(len(command))
        )
        if isinstance(command, list)
        else f"{' '.join(marker)} " in command
    )
    if not is_worker:
        output(status="already stopped", run=str(root))
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    output(status="stop requested", run=str(root))


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        raise Done(
            message,
            "Use design_nofo.py --help or <command> --help for valid arguments.",
            2,
        )


def input_json(path):
    with path.open("rb") as f:
        payload = f.read(MAX_REPLY + 1)
    if len(payload) > MAX_REPLY:
        raise Done(
            "Input is too large.",
            "Use a candidate proposal or preflight from this run.",
        )
    return json.loads(payload)


def save_design_file(args, root, data):
    out = args.out.absolute()
    if out.suffix.lower() != ".json" or not out.parent.is_dir():
        raise Done(
            "Choose a .json file in an existing local folder.",
            "Pass a new --out path in the approved folder for this design.",
            2,
        )
    if os.path.lexists(out):
        raise Done("Output already exists.", "Choose a new --out path.", 2)

    # Read the saved candidate in the clean scratch profile. No network receiver.
    python = find_builder_python(args.python)
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
        )
        build = revision.stdout.strip() if revision.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        build = ""
    try:
        result = subprocess.run(
            [str(python), "-c", EXPORT, data["candidate"], args.revision, build],
            cwd=REPO / "nofos",
            env={**clean_env(root), "BUILDER_LOCAL_ACCOUNT": ACCOUNT},
            input=json.dumps(args.suggest_link).encode(),
            capture_output=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise Done(
            "Could not run Builder's local export.",
            "Keep the preview and check the local development Python.",
        ) from None
    if result.returncode == 4:
        raise Done(
            result.stdout.decode("utf-8", errors="replace").strip()
            or "Builder could not export the design settings.",
            "Review the current design, then retry export with its current revision.",
        )
    if result.returncode != 0:
        raise Done(
            "Builder could not read the local design for export.",
            "Check the run and local development Python.",
        )
    try:
        private_write(out, result.stdout)
    except FileExistsError:
        raise Done("Output already exists.", "Choose a new --out path.", 2) from None
    output(
        status="design settings ready",
        design_file=str(out),
        next_step="In Builder’s Import NOFO screen, select the Word file used for this run and these settings.",
    )


def configured_renderer():
    """Return a callable taking prepared HTML bytes and returning PDF bytes and diagnostics."""
    path = Path(os.environ.get("NOFO_DESIGN_PRINCE", ""))
    if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
        return partial(render_prince, path)
    return None


def render_prince(prince, html):
    result = subprocess.run(
        [
            str(prince),
            "--no-network",
            "--no-local-files",
            "--media=print",
            "--pdf-profile=PDF/UA-1",
            "--input=html",
            "-",
            "-o",
            "-",
        ],
        input=html,
        capture_output=True,
        timeout=90,
        check=True,
        env={"PATH": os.defpath},
    )
    return result.stdout, dict(
        renderer="prince",
        renderer_errors=result.stderr.count(b"error:"),
        skipped_heading_pages=sorted(
            set(
                int(page)
                for page in re.findall(
                    rb"skipped heading level \d+ on page (\d+)", result.stderr
                )
            )
        ),
        renderer_warnings=result.stderr.count(b"warning:"),
        profile_rejected=b"not identifying as PDF/UA" in result.stderr,
        resource_warning=any(
            token in result.stderr.lower()
            for token in (
                b"failed to load",
                b"cannot resolve",
                b"not found",
                b"disabled",
                b"denied",
            )
        ),
    )


def print_proof(args, data):
    render = configured_renderer()
    hint = "Continue with HTML review; PDF pagination is unverified."
    if render is None:
        raise Done("Local print renderer is not configured.", hint)
    if args.out.suffix.lower() != ".pdf":
        raise Done("Expected a .pdf output.", "Choose a new PDF in the run directory.")
    if args.proposal:
        proposal = input_json(args.proposal)
        if (
            not isinstance(proposal, dict)
            or proposal.get("expected_revision") != args.revision
        ):
            raise Done(
                "Proposal revision mismatch.", "Read the current candidate again."
            )
        preview = json.loads(request(data, "preflight", proposal))
        html = preview["html"].encode()
    else:
        html = request(data, "html?revision=" + args.revision)
    python = find_builder_python(args.python)
    fonts = os.environ.get("NOFO_DESIGN_FONTS", "")
    try:
        prepared = subprocess.run(
            [str(python), "-I", str(SCRIPT.with_name("design_print.py"))],
            input=html,
            capture_output=True,
            timeout=30,
            check=True,
            env={**clean_env(args.run.absolute()), "NOFO_DESIGN_FONTS": fonts},
        )
        pdf, diagnostics = render(prepared.stdout)
    except (OSError, subprocess.SubprocessError):
        raise Done("Offline rendering failed.", hint) from None
    if not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF"):
        raise Done("Incomplete offline proof.", hint)
    output(
        proof="proposed" if args.proposal else "saved",
        revision=args.revision,
        preview_digest=preview["preview_digest"] if args.proposal else None,
        font_pack=bool(fonts),
        limits="Filtered local layout only; link styling, logos, fonts and contents may differ. Not production or accessibility verification.",
        **diagnostics,
    )
    return pdf


def main():
    if sys.argv[1:] in (["--version"], ["-v"], ["-V"]):
        print(VERSION)
        return
    if len(sys.argv) == 7 and sys.argv[1] == "_serve":
        worker(sys.argv[2:])
        return
    parser = Parser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    init = sub.add_parser("start", help="Launch a private local candidate from Word")
    init.add_argument(
        "--python", type=Path, help="Override automatic development Python discovery"
    )
    init.add_argument("--source", type=Path, required=True)
    for command in (
        "read",
        "capabilities",
        "html",
        "proof",
        "preflight",
        "apply",
        "export",
        "stop",
    ):
        child = sub.add_parser(command)
        child.add_argument("--run", type=Path, required=True)
        if command != "stop":
            child.add_argument(
                "--out",
                type=Path,
                required=True,
                help="New private output file; never overwritten",
            )
        if command in ("preflight", "apply"):
            child.add_argument("--proposal", type=Path, required=True)
        if command == "apply":
            child.add_argument("--preview", type=Path, required=True)
        if command == "proof":
            child.add_argument("--proposal", type=Path)
        if command in ("html", "proof", "export"):
            child.add_argument("--revision", required=True)
        if command == "export":
            child.add_argument(
                "--suggest-link",
                nargs=3,
                metavar=("SOURCE", "OLD", "NEW"),
                help="Suggest one internal link for human review (subsection HTML ID and two #fragments).",
            )
        if command in ("proof", "export"):
            child.add_argument(
                "--python",
                type=Path,
                help="Override automatic development Python discovery",
            )
    args = parser.parse_args()
    if not args.command:
        output(
            bin=str(SCRIPT).replace(str(Path.home()), "~", 1),
            description=__doc__,
            status="no run selected",
            help="python3 scripts/design_nofo.py start --source <file.docx>",
        )
        return
    if args.command == "start":
        start(args)
        return
    root = args.run.absolute()
    data = state_for(root)
    if args.command == "stop":
        stop_run(data, root)
        return
    if args.command in ("html", "proof", "export") and not re.fullmatch(
        r"[0-9a-f]{64}", args.revision
    ):
        raise Done(
            "Expected a revision from read or apply.",
            "Copy the exact revision returned by Builder.",
            2,
        )
    if args.command == "export":
        save_design_file(args, root, data)
        return
    if args.out.parent.resolve() != root.resolve():
        raise Done(
            "Output must be inside this run directory.",
            "Choose a new --out path in the directory returned by start.",
            2,
        )
    route, payload = args.command, None
    if route == "html":
        route += "?revision=" + args.revision
    if args.command in ("preflight", "apply"):
        payload = input_json(args.proposal)
        if args.command == "apply":
            preview = input_json(args.preview)
            export_check = preview.get("design_export", {})
            if export_check.get("ready") is not True:
                raise Done(
                    export_check.get("error")
                    or "Preflight did not check design export.",
                    "Revise the proposal and run preflight again before applying it.",
                )
            payload = {
                "proposal": payload,
                "preview_digest": preview["preview_digest"],
            }
    try:
        fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise Done(
            "Output already exists.",
            "Choose a new --out path; existing files are preserved.",
            2,
        ) from None
    try:
        with os.fdopen(fd, "wb") as f:
            result = (
                print_proof(args, data)
                if route == "proof"
                else request(data, route, payload)
            )
            f.write(result)
    except BaseException:
        args.out.unlink(missing_ok=True)
        raise
    fields = {"status": "ok", "output": str(args.out)}
    if args.command == "capabilities":
        catalog = json.loads(result)
        fields["proposal_operations"] = catalog.get("proposal_operations", {})
        fields["help"] = (
            "Check proposal targets and choices in the catalog before preflight."
            if catalog["proposal"]["supported"]
            else "Design proposals are unavailable for this candidate."
        )
    if args.command in ("read", "apply"):
        fields["revision"] = json.loads(result)["revision"]
    output(**fields)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Done as exc:
        output(error=exc.message, help=exc.hint)
        sys.exit(exc.code)
    except (OSError, ValueError, KeyError, TypeError):
        output(
            error="Could not read or write the requested local files.",
            help="Check file paths, permissions, and the proposal or state format.",
        )
        sys.exit(1)
