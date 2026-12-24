import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = "vxpipe-flow-editor"


class Publication(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.source = self.work / NAME
        shutil.copytree(ROOT / "skills" / NAME, self.source)
        self.asset = self.work / "remote"
        self.log = self.work / "operations"
        gh = self.work / "gh"
        gh.write_text("""#!/bin/sh
set -eu
echo "$*" >> operations
case "$*" in *skills-vxpipe-second-v*) mkdir -p second; cd second ;; esac
case "$1 $2" in
  "api "*)
    case "$2" in
      */git/ref/tags/*)
        if test -f orphan; then echo '{}'; exit 0; fi
        if test -f tag_outage; then echo "HTTP 503" >&2; exit 1; fi ;;
    esac
    if [ -f outage ]; then echo "HTTP 503" >&2; exit 1; fi
    if [ -f prerelease ]; then echo '{"draft":false,"prerelease":true}'; exit 0; fi
    if ! test -f remote; then echo "gh: Not Found (HTTP 404)" >&2; exit 1; fi
    echo '{"draft":false,"prerelease":false}' ;;
  "release create")
    test ! -f remote && cp "$4" remote
    if test -f corrupt; then echo broken > remote; fi ;;
  "release download") cat remote ;;
  *) exit 2 ;;
esac
""")
        gh.chmod(0o755)

    def publish(self, version="1.0.0", ok=True):
        (self.source / "VERSION").write_text(version)
        result = subprocess.run(["python3", ROOT / "bin/publish-skills", self.source],
                                cwd=self.work, capture_output=True, text=True,
                                env={**os.environ, "PATH": f"{self.work}:{os.environ['PATH']}",
                                     "GITHUB_SHA": "a" * 40})
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertEqual(result.stdout, "")

    def test_create_and_verify_without_changing_latest(self):
        record = self.publish()
        data = self.asset.read_bytes()
        self.assertEqual(record["digest"], "sha256:" + hashlib.sha256(data).hexdigest())
        self.assertEqual(record["name"], NAME)
        self.assertEqual(record["version"], "1.0.0")
        self.assertIn(f"release create skills-{NAME}-v1.0.0 ", self.log.read_text())
        self.assertIn("--repo vxpipe/skills", self.log.read_text())
        self.assertIn("--target " + "a" * 40, self.log.read_text())
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            self.assertEqual(set(tar.getnames()), {str(f.relative_to(self.source)) for f in self.source.rglob("*")
                                                   if f.is_file() and f.name != "VERSION"})
        self.assertEqual(self.publish(), record)
        (self.source / "scripts/bind_prompt.py").write_text("# changed")
        self.publish(ok=False)
        self.assertEqual(self.asset.read_bytes(), data)
        self.assertEqual(self.log.read_text().count("release create"), 1)
        self.assertNotIn("--clobber", self.log.read_text())

    def test_reject_bad_upload(self):
        (self.work / "corrupt").touch()
        self.publish(ok=False)

    def test_prerelease_stops_before_download(self):
        (self.work / "prerelease").touch()
        self.publish(ok=False)
        self.assertNotIn("release download", self.log.read_text())

    def test_missing_release_requires_a_confirmed_unused_tag(self):
        for case in ("orphan", "tag_outage"):
            with self.subTest(case=case):
                (self.work / case).touch()
                self.publish(ok=False)
                (self.work / case).unlink()
        self.assertNotIn("release create", self.log.read_text())

    def test_lookup_error_does_not_create(self):
        (self.work / "outage").touch()
        self.publish(ok=False)
        self.assertFalse(self.asset.exists())

    def test_unsafe_input_fails_before_network(self):
        self.publish("01.0.0", False)
        (self.source / "scripts/link").symlink_to(self.work)
        self.publish(ok=False)
        (self.source / "scripts/link").unlink()
        (self.source / "scripts/bind_prompt.py").unlink()
        self.publish(ok=False)
        self.assertFalse(self.log.exists())

    def batch(self):
        return subprocess.run(
            ["python3", ROOT / "bin/publish-skills", "--all", self.work],
            cwd=self.work, capture_output=True, text=True,
            env={**os.environ, "PATH": f"{self.work}:{os.environ['PATH']}", "GITHUB_SHA": "a" * 40})

    def test_invalid_second_description_prevents_all_publication(self):
        second = self.work / "vxpipe-second"
        second.mkdir()
        (second / "VERSION").write_text("1.0.0")
        for description in ("   ", "invalid <tag>"):
            with self.subTest(description=description):
                (second / "SKILL.md").write_text(
                    f"---\nname: vxpipe-second\ndescription: {description}\n---\n")
                self.assertNotEqual(self.batch().returncode, 0)
                self.assertFalse(self.log.exists())

    def test_each_skill_has_its_own_tag_archive_and_digest(self):
        (self.source / "VERSION").write_text("1.0.0")
        second = self.work / "vxpipe-second"
        second.mkdir()
        (second / "SKILL.md").write_text("---\nname: vxpipe-second\ndescription: Another skill.\n---\n")
        (second / "VERSION").write_text("2.0.0")
        (self.work / "test").mkdir()
        result = self.batch()
        self.assertEqual(result.returncode, 0, result.stderr)
        first, other = json.loads(result.stdout)
        self.assertEqual((first["name"], first["version"]), (NAME, "1.0.0"))
        self.assertEqual((other["name"], other["version"]), ("vxpipe-second", "2.0.0"))
        self.assertNotEqual(first["digest"], other["digest"])
        with tarfile.open(self.work / "second/remote") as tar:
            self.assertEqual(tar.getnames(), ["SKILL.md"])
        self.assertEqual(self.log.read_text().count("release create"), 2)

    def test_release_gates(self):
        workflow = (ROOT / ".github/workflows/release.yml").read_text()
        commands = ["unittest discover test", "bin/publish-skills --all skills", "git add -- releases.json",
                    "git push origin HEAD:main"]
        positions = [workflow.index(command) for command in commands]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("DOCS_WEBSITE_DEPLOY_KEY", workflow)
