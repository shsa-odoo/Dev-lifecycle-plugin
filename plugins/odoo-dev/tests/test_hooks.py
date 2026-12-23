"""Tests for the odoo-dev hooks and task state. Run: python3 -m unittest discover -s tests"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts" / "hook.py"
TASK = ROOT / "scripts" / "odoo_task.py"


class Env:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.home = base / "home"
        self.data = base / "data"
        self.project = base / "src"
        self.notes_root = self.home / "odoo-notes"
        for p in (self.home, self.data, self.project):
            p.mkdir(parents=True)
        self.repo = self.project / "odoo"
        (self.repo / "addons/sale/tests").mkdir(parents=True)
        (self.repo / "addons/sale/models").mkdir(parents=True)
        self.test_file = self.repo / "addons/sale/tests/test_sale.py"
        self.test_file.write_text("def test_a():\n    assert 1 == 1\n")
        self.model_file = self.repo / "addons/sale/models/sale.py"
        self.model_file.write_text("x = 1\n")
        (self.repo / "odoo-bin").write_text("#!/usr/bin/env python3\n")
        git = ["git", "-C", str(self.repo)]
        subprocess.run(git + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "."], check=True)
        subprocess.run(git + ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init"], check=True)

    def env(self, **extra):
        e = dict(os.environ)
        e.update({"HOME": str(self.home), "CLAUDE_PLUGIN_DATA": str(self.data),
                  "CLAUDE_PROJECT_DIR": str(self.project)})
        e.pop("CLAUDE_PLUGIN_OPTION_ALLOW_GIT_COMMIT", None)
        e.update(extra)
        return e

    def task(self, *args, ok=True):
        r = subprocess.run([sys.executable, str(TASK), "--project", str(self.project), "--data", str(self.data), *args],
                           capture_output=True, text=True, env=self.env())
        if ok and r.returncode != 0:
            raise AssertionError(r.stderr + r.stdout)
        return r

    def hook(self, event, payload, **extra):
        r = subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(payload),
                           capture_output=True, text=True, env=self.env(**extra))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout

    def decision(self, out):
        if isinstance(out, dict):
            return out["hookSpecificOutput"].get("permissionDecision")
        return None


class TaskStateTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.tmp.cleanup()

    def start(self):
        self.e.task("start", "sale-priority", "--notes-root", str(self.e.notes_root))
        return self.e.notes_root / "sale-priority"

    def test_start_creates_notes_outside_project(self):
        notes = self.start()
        self.assertTrue((notes / "state.json").is_file())
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "spec")

    def test_notes_inside_checkout_refused(self):
        r = self.e.task("start", "x", "--notes-root", str(self.e.repo / "notes"), ok=False)
        self.assertNotEqual(r.returncode, 0)

    def test_request_approval_needs_spec_file(self):
        self.start()
        r = self.e.task("request-approval", "spec", ok=False)
        self.assertIn("spec.md", r.stderr)

    def test_only_developer_prompt_approves(self):
        notes = self.start()
        (notes / "spec.md").write_text("# spec")
        self.e.task("request-approval", "spec")
        # `next` cannot pass a gate
        self.assertNotEqual(self.e.task("next", ok=False).returncode, 0)
        # a prompt that does not start with approve changes nothing
        self.e.hook("prompt", {"prompt": "looks good, I approve"})
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "spec")
        out = self.e.hook("prompt", {"prompt": "Approve, but rename the field to x_prio"})
        self.assertIn("approved the spec", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "plan")

    def test_question_mark_does_not_approve(self):
        notes = self.start()
        (notes / "spec.md").write_text("s")
        self.e.task("request-approval", "spec")
        self.e.hook("prompt", {"prompt": "Approve? Not sure about AC-2"})
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "spec")

    def test_open_blocking_question_stops_approval(self):
        notes = self.start()
        (notes / "spec.md").write_text("s")
        (notes / "questions.md").write_text(
            "## For the PO\n### Q4 · Refund: keep priority?\nBlocks: yes\nStatus: open\nAnswer:\n"
            "### Q5 · Label\nBlocks: no\nStatus: open\n")
        r = self.e.task("request-approval", "spec", ok=False)
        self.assertIn("Q4", r.stderr)
        self.assertNotIn("Q5", r.stderr)
        (notes / "questions.md").write_text("### Q4 · Refund\nBlocks: yes\nStatus: answered\n")
        self.e.task("request-approval", "spec")

    def test_reopen_spec_from_build(self):
        notes = self.start()
        (notes / "spec.md").write_text("s"); self.e.task("request-approval", "spec"); self.e.hook("prompt", {"prompt": "approve"})
        (notes / "plan.md").write_text("p"); self.e.task("request-approval", "plan"); self.e.hook("prompt", {"prompt": "approve"})
        out = self.e.hook("prompt", {"prompt": "reopen spec: the refund case is wrong"})
        self.assertIn("reopened the spec", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "spec")

    def test_full_cycle(self):
        notes = self.start()
        (notes / "spec.md").write_text("s")
        self.e.task("request-approval", "spec")
        self.e.hook("prompt", {"prompt": "approve"})
        (notes / "plan.md").write_text("p")
        self.e.task("request-approval", "plan")
        self.e.hook("prompt", {"prompt": "approved"})
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "build")
        for name, nxt in (("build.md", "verify"), ("verify.md", "review")):
            (notes / name).write_text("x")
            self.e.task("next")
            self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], nxt)
        (notes / "review.md").write_text("x")
        (notes / "summary.md").write_text("x")
        self.e.task("next")
        self.assertEqual(json.loads((notes / "state.json").read_text())["phase"], "done")
        # a finished task is no longer active, so it stops appearing in every session
        self.assertIn("No active task", self.e.task("status").stdout)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.tmp.cleanup()

    def pre(self, tool, tool_input):
        return self.e.decision(self.e.hook("pretool", {"tool_name": tool, "tool_input": tool_input,
                                                        "cwd": str(self.e.project)}))

    def test_no_code_before_gate(self):
        self.e.task("start", "t", "--notes-root", str(self.e.notes_root))
        self.assertEqual(self.pre("Edit", {"file_path": str(self.e.model_file), "old_string": "x = 1", "new_string": "x = 2"}), "deny")
        # notes outside the project are writable
        self.assertIsNone(self.pre("Write", {"file_path": str(self.e.notes_root / "t" / "spec.md"), "content": "s"}))
        # a sibling checkout outside the project directory is protected too
        sibling = Path(self.e.tmp.name) / "enterprise"
        (sibling / "sale_extra").mkdir(parents=True)
        (sibling / "sale_extra" / "__manifest__.py").write_text("{}")
        subprocess.run(["git", "-C", str(sibling), "init", "-q"], check=True)
        self.assertEqual(self.pre("Write", {"file_path": str(sibling / "sale_extra" / "x.py"), "content": "x"}), "deny")
        # a file outside any repository (personal memory) stays writable
        self.assertIsNone(self.pre("Write", {"file_path": str(self.e.home / ".claude" / "CLAUDE.md"), "content": "x"}))
        # a repository that holds no Odoo code (a plugin, dotfiles) stays writable
        other = Path(self.e.tmp.name) / "tools"
        other.mkdir()
        subprocess.run(["git", "-C", str(other), "init", "-q"], check=True)
        self.assertIsNone(self.pre("Write", {"file_path": str(other / "README.md"), "content": "x"}))

    def test_code_allowed_after_plan_approved(self):
        notes = self.e.notes_root / "t"
        self.e.task("start", "t", "--notes-root", str(self.e.notes_root))
        (notes / "spec.md").write_text("s"); self.e.task("request-approval", "spec"); self.e.hook("prompt", {"prompt": "approve"})
        (notes / "plan.md").write_text("p"); self.e.task("request-approval", "plan"); self.e.hook("prompt", {"prompt": "approve"})
        self.assertIsNone(self.pre("Edit", {"file_path": str(self.e.model_file), "old_string": "x = 1", "new_string": "x = 2"}))

    def test_no_active_task_no_gate(self):
        self.assertIsNone(self.pre("Edit", {"file_path": str(self.e.model_file), "old_string": "x = 1", "new_string": "x = 2"}))

    def test_state_file_protected(self):
        self.e.task("start", "t", "--notes-root", str(self.e.notes_root))
        state = self.e.notes_root / "t" / "state.json"
        self.assertEqual(self.pre("Write", {"file_path": str(state), "content": "{}"}), "deny")
        self.assertEqual(self.pre("Bash", {"command": f"echo '{{}}' > {state}"}), "deny")

    def test_adding_to_existing_test_passes(self):
        out = self.pre("Edit", {"file_path": str(self.e.test_file), "old_string": "    assert 1 == 1\n",
                                "new_string": "    assert 1 == 1\n\n\ndef test_b():\n    assert 2 == 2\n"})
        self.assertIsNone(out)

    def test_changing_existing_test_asks(self):
        out = self.pre("Edit", {"file_path": str(self.e.test_file), "old_string": "assert 1 == 1", "new_string": "assert 1 == 2"})
        self.assertEqual(out, "ask")
        self.assertEqual(self.pre("Write", {"file_path": str(self.e.test_file), "content": "def test_a():\n    pass\n"}), "ask")

    def test_new_test_file_passes(self):
        new = self.e.repo / "addons/sale/tests/test_new.py"
        self.assertIsNone(self.pre("Write", {"file_path": str(new), "content": "x"}))

    def test_git_writes_denied(self):
        for cmd in ("git commit -m x", "cd odoo && git commit -am 'x'", "git -C odoo push origin HEAD",
                    "git reset --hard HEAD~1", "gh pr create --fill", "git push --force-with-lease",
                    "FOO=1 git commit -m x", "git checkout -- .", "git clean -fd"):
            self.assertEqual(self.pre("Bash", {"command": cmd}), "deny", cmd)

    def test_disguised_git_writes_denied(self):
        for cmd in ("git -c user.name=a commit -m x", "git --no-pager commit -m x", "bash -c 'git push'",
                    "sh -c \"git commit -am x\"", "gh api repos/o/r/issues -f title=x", "gh gist create notes.txt",
                    "gh release create v1", "git branch -D main", "git stash drop", "git -C odoo --no-pager push"):
            self.assertEqual(self.pre("Bash", {"command": cmd}), "deny", cmd)

    def test_self_approval_denied(self):
        self.e.task("start", "t", "--notes-root", str(self.e.notes_root))
        cmd = "python3 -c 'import odoo_task as t; n, s = t.active(); t.approve(n, s)'"
        self.assertEqual(self.pre("Bash", {"command": cmd}), "deny")
        script = Path(self.e.tmp.name) / "go.py"
        self.assertEqual(self.pre("Write", {"file_path": str(script),
                                            "content": "import odoo_task\nodoo_task.approve(*odoo_task.active())"}), "deny")
        # reading about it is fine
        self.assertIsNone(self.pre("Bash", {"command": "grep -n 'import odoo_task' hook.py"}))

    def test_state_file_reads_allowed(self):
        state = self.e.notes_root / "t" / "state.json"
        for cmd in (f"cat {state}", f"grep -n phase {state} --format=x"):
            self.assertIsNone(self.pre("Bash", {"command": cmd}), cmd)

    def test_disabling_existing_test_asks(self):
        for added in ("    return\n", "    self.skipTest('later')\n"):
            out = self.pre("Edit", {"file_path": str(self.e.test_file), "old_string": "def test_a():\n",
                                    "new_string": "def test_a():\n" + added})
            self.assertEqual(out, "ask", added)

    def test_git_reads_allowed(self):
        for cmd in ("git status", "git diff HEAD", "git log -S'_action_confirm' --oneline", "git grep -n commit",
                    "git checkout -- addons/sale/models/sale.py", "gh pr view 123 --json files", "git stash"):
            self.assertIsNone(self.pre("Bash", {"command": cmd}), cmd)

    def test_commit_allowed_when_configured(self):
        out = self.e.hook("pretool", {"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}},
                          CLAUDE_PLUGIN_OPTION_ALLOW_GIT_COMMIT="true")
        self.assertIsNone(self.e.decision(out))
        out = self.e.hook("pretool", {"tool_name": "Bash", "tool_input": {"command": "git push"}},
                          CLAUDE_PLUGIN_OPTION_ALLOW_GIT_COMMIT="true")
        self.assertEqual(self.e.decision(out), "deny")

    def test_session_start_mentions_active_task(self):
        self.e.task("start", "t", "--notes-root", str(self.e.notes_root))
        out = self.e.hook("session", {"source": "startup"})
        self.assertIn("Phase: spec", out)
        self.assertIn("/odoo-dev:task", out)

    def test_bad_input_fails_open(self):
        r = subprocess.run([sys.executable, str(HOOK), "pretool"], input="not json", capture_output=True,
                           text=True, env=self.e.env())
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
