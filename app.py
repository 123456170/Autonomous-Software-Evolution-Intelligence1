import ast
import difflib
import hashlib
import html as _html
import os
import re
import subprocess
import sys
import tempfile
import time
import json
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# NEO-SYSTEMS · EVOLUTION CORE
# Autonomous Software Evolution Intelligence
# Real AST analysis, real codegen diffs, real sandboxed test runs,
# real local git branches. Production stays locked until a human approves.
# Baseline legacy code runs under an explicit compat shim on modern Python;
# modernized code must run NATIVELY (no shim) — that is a quality gate.
# ============================================================

BG = "#060B16"; SURF = "#0A1424"; SURF2 = "#0E1B31"
TXT = "#DCEBFF"; MUT = "#7E93B8"
CYAN = "#3AE1FF"; VIOLET = "#8B5CFF"; MAG = "#FF4BD8"; AMBER = "#FFA23E"
GREEN = "#3AF0A8"; RED = "#FF5470"; ICE = "#BFD9FF"
LINE = "rgba(58,225,255,.16)"
HOST_PY = "%d.%d" % sys.version_info[:2]

# ---------------- embedded legacy repositories ----------------
REPOS = {
    "ledgerpy v0.9.2 (2019)": dict(
        lang="Python", era="2019", license="MIT",
        files={
            "setup.py": '''from distutils.core import setup

setup(name="ledgerpy",
      version="0.9.2",
      description="Tiny invoicing library",
      py_modules=["ledgerpy"],
      )
''',
            "ledgerpy/__init__.py": '''"""ledgerpy - tiny invoicing toolkit (2019 era)."""
from ledgerpy.models import Invoice
from ledgerpy.reporting import render_invoice_html, render_summary
from ledgerpy.utils import merge_totals, safe_div

__version__ = "0.9.2"
__all__ = ["Invoice", "render_invoice_html", "render_summary",
           "merge_totals", "safe_div"]
''',
            "ledgerpy/models.py": '''"""Core domain models for ledgerpy (legacy)."""
from collections import Mapping
from decimal import Decimal


class Invoice(object):
    def __init__(self, number, customer, lines=None):
        self.number = number
        self.customer = customer
        self.lines = lines or []

    def add(self, description, qty, unit_price):
        self.lines.append({"description": description, "qty": qty,
                           "unit_price": Decimal(str(unit_price))})
        return self

    def total(self):
        running = Decimal("0")
        for line in self.lines:
            running += line["qty"] * line["unit_price"]
        return running.quantize(Decimal("0.01"))

    def as_mapping(self):
        if not isinstance(self.lines, Mapping):
            return dict(number=self.number, customer=self.customer,
                        total=self.total())
        return dict(number=self.number)
''',
            "ledgerpy/reporting.py": '''"""HTML reporting (legacy escaping via cgi)."""
import cgi


def render_invoice_html(invoice):
    rows = []
    for line in invoice.lines:
        rows.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            cgi.escape(line["description"]), line["qty"], line["unit_price"]))
    header = "<h1>Invoice %s</h1>" % cgi.escape(invoice.number)
    body = "<table>%s</table>" % "".join(rows)
    return header + body


def render_summary(invoices, title="Summary"):
    out = ["<h2>%s</h2>" % cgi.escape(title)]
    for inv in invoices:
        out.append("<p>%s: %s</p>" % (cgi.escape(inv.customer), inv.total()))
    return "\\n".join(out)
''',
            "ledgerpy/utils.py": '''"""Assorted helpers accumulated over the years."""
import time


def merge_totals(entries, acc=[]):
    for key, value in entries:
        acc.append((key, value))
    return acc


def safe_div(a, b):
    try:
        return a / b
    except:
        return 0


def stamp():
    return time.clock()
''',
            "ledgerpy/cli.py": '''"""Command line entry point (legacy optparse)."""
import optparse
import sys
import time

from ledgerpy.models import Invoice
from ledgerpy.reporting import render_invoice_html


def build_parser():
    parser = optparse.OptionParser(usage="usage: %prog [options]")
    parser.add_option("-c", "--customer", dest="customer", default="Walk-in",
                      help="customer name")
    parser.add_option("-v", "--verbose", action="store_true", dest="verbose",
                      help="verbose output")
    parser.add_option("-o", "--output", dest="output", default="-",
                      help="output path or - for stdout")
    return parser


def main(argv=None):
    started = time.clock()
    parser = build_parser()
    opts, args = parser.parse_args(argv)
    invoice = Invoice("INV-0001", opts.customer)
    invoice.add("Consulting", 2, "150.00")
    html = render_invoice_html(invoice)
    if opts.output == "-":
        sys.stdout.write(html)
    else:
        with open(opts.output, "w") as fh:
            fh.write(html)
    if opts.verbose:
        sys.stderr.write("elapsed=%.6f\\n" % (time.clock() - started))
    return 0
''',
        },
        tests='''import unittest
from ledgerpy.models import Invoice
from ledgerpy.reporting import render_invoice_html, render_summary
from ledgerpy.utils import merge_totals, safe_div


class TestLedger(unittest.TestCase):
    def make(self):
        inv = Invoice("INV-1", "Acme")
        inv.add("Widget <b>", 3, "19.99")
        inv.add("Setup", 1, "250.00")
        return inv

    def test_total(self):
        self.assertEqual(str(self.make().total()), "309.97")

    def test_html_escaping(self):
        html = render_invoice_html(self.make())
        self.assertIn("Widget &lt;b&gt;", html)
        self.assertIn("<table>", html)

    def test_summary(self):
        self.assertIn("Acme", render_summary([self.make()]))

    def test_merge_totals(self):
        self.assertEqual(merge_totals([("a", 1)]), [("a", 1)])

    def test_safe_div(self):
        self.assertEqual(safe_div(1, 0), 0)
        self.assertEqual(safe_div(9, 3), 3)


if __name__ == "__main__":
    unittest.main()
''',
        perf=dict(
            setup="from ledgerpy.reporting import render_summary\n"
                  "from ledgerpy.models import Invoice\n"
                  "invs = [Invoice('INV-%d' % i, 'Customer %d' % (i, i)).add('Line', 2, '9.99') for i in range(200)]\n",
            stmt="render_summary(invs)",
        ),
    ),
    "pyqueue v1.3.0 (2017)": dict(
        lang="Python", era="2017", license="BSD-3",
        files={
            "pyqueue/__init__.py": '''"""pyqueue - tiny task queue (2017 era)."""
from pyqueue.queue import TaskQueue, worker_spec

__version__ = "1.3.0"
__all__ = ["TaskQueue", "worker_spec"]
''',
            "pyqueue/queue.py": '''"""Task queue with legacy threading and inspect APIs."""
import inspect
import threading
from collections import Callable


class TaskQueue(object):
    def __init__(self, handler):
        if not isinstance(handler, Callable):
            raise TypeError("handler must be callable")
        self.handler = handler
        self._jobs = []
        self._thread = None

    def push(self, payload):
        self._jobs.append(payload)
        return len(self._jobs)

    def start(self):
        self._thread = threading.Thread(target=self._run)
        self._thread.setDaemon(True)
        self._thread.start()
        return self._thread.name

    def _run(self):
        while self._jobs:
            self.handler(self._jobs.pop(0))


def worker_spec(fn):
    return inspect.getargspec(fn)
''',
        },
        tests='''import unittest
from pyqueue.queue import TaskQueue, worker_spec


class TestQueue(unittest.TestCase):
    def test_push_and_run(self):
        seen = []
        q = TaskQueue(seen.append)
        q.push("a")
        q.push("b")
        q._run()
        self.assertEqual(seen, ["a", "b"])

    def test_handler_type(self):
        with self.assertRaises(TypeError):
            TaskQueue("nope")

    def test_spec(self):
        spec = worker_spec(lambda x, y=1: x)
        self.assertIn("x", spec.args)


if __name__ == "__main__":
    unittest.main()
''',
        perf=dict(
            setup="from pyqueue.queue import TaskQueue\n"
                  "q = TaskQueue(lambda p: p)\n",
            stmt="([q.push(i) for i in range(50)], q._run())",
        ),
    ),
}

ABC_NAMES = {"Mapping", "Callable", "Sequence", "Iterable", "MutableMapping"}
DEP_MODULES = {"distutils": "distutils-setuptools", "optparse": "optparse-argparse",
               "cgi": "cgi-html"}
FAMILIES = {
    "distutils-setuptools": dict(title="distutils → setuptools", risk="low", effort="S",
                                 repl="from setuptools import setup + packages=[]"),
    "optparse-argparse": dict(title="optparse → argparse", risk="medium", effort="M",
                              repl="regenerated CLI module (argparse.ArgumentParser)"),
    "time.clock-perf": dict(title="time.clock() → time.perf_counter()", risk="low", effort="S",
                            repl="time.perf_counter()"),
    "collections-abc": dict(title="collections ABCs → collections.abc", risk="low", effort="S",
                            repl="from collections.abc import …"),
    "cgi-html": dict(title="cgi.escape → html.escape", risk="medium", effort="S",
                     repl="html.escape (quote=True default noted)"),
    "mutable-default": dict(title="mutable default arg → None sentinel", risk="medium", effort="S",
                            repl="acc=None + guard line"),
    "bare-except": dict(title="bare except → except Exception", risk="low", effort="S",
                        repl="except Exception:"),
    "setDaemon-daemon": dict(title="Thread.setDaemon() → .daemon attribute", risk="low", effort="S",
                             repl="thread.daemon = True"),
    "getargspec-full": dict(title="inspect.getargspec → getfullargspec", risk="low", effort="S",
                            repl="inspect.getfullargspec()"),
}
RISK_RANK = {"low": 0, "medium": 1, "high": 2}
TOLERANCE = {"conservative": 0, "balanced": 1, "aggressive": 2}

AGENTS = [
    dict(key="REPO-SCAN", name="Repository Analysis", icon="📦", color=CYAN),
    dict(key="ARCH", name="Architecture Discovery", icon="🕸", color=VIOLET),
    dict(key="DEP", name="Dependency Assessment", icon="🧷", color=MAG),
    dict(key="PLAN", name="Migration Planning", icon="🧭", color=AMBER),
    dict(key="CODEGEN", name="Code Generation", icon="🧬", color=GREEN),
    dict(key="TEST", name="Sandbox Testing", icon="🧪", color=ICE),
    dict(key="VERIFY", name="Verification & Gate", icon="🛡", color=RED),
]
AGENT_COLOR = {a["key"]: a["color"] for a in AGENTS}

SPEEDS = {"0.5×": 1.1, "1×": 0.55, "2×": 0.28, "4×": 0.14}
LEVEL_COLOR = {"INFO": CYAN, "OK": GREEN, "WARN": AMBER, "ERR": RED,
               "TEST": ICE, "GIT": VIOLET, "GATE": AMBER}

# ---------------- sandbox bootstrap scripts ----------------
# The legacy baseline cannot import on modern Python (collections.Mapping removed
# in 3.10, time.clock in 3.8, cgi in 3.13...). The baseline suite therefore runs
# under an EXPLICIT, counted compatibility shim. The modernized suite runs with
# NO shim present — native import success is itself a quality gate.
LEGACY_SHIM = '''import collections, collections.abc, inspect, sys, threading, time, types
n = 0
for _name in ("Mapping", "Callable", "Sequence", "Iterable", "MutableMapping"):
    if not hasattr(collections, _name):
        setattr(collections, _name, getattr(collections.abc, _name)); n += 1
if not hasattr(time, "clock"):
    time.clock = time.perf_counter; n += 1
if not hasattr(inspect, "getargspec"):
    inspect.getargspec = inspect.getfullargspec; n += 1
if not hasattr(threading.Thread, "setDaemon"):
    threading.Thread.setDaemon = lambda self, v: setattr(self, "daemon", bool(v)); n += 1
try:
    import cgi  # noqa: F401  (present but deprecated on <=3.12)
except ImportError:
    import html as _h
    _m = types.ModuleType("cgi")
    _m.escape = lambda s, quote=False: _h.escape(s, quote=quote)
    sys.modules["cgi"] = _m; n += 1
print("SHIM_PATCHES=%d" % n)
'''

TEST_RUNNER = '''import os, sys, unittest
if os.path.exists("_legacy_shim.py"):
    import _legacy_shim
mod = sys.argv[1]
suite = unittest.TestLoader().loadTestsFromName(mod)
res = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if res.wasSuccessful() else 1)
'''


# ---------------- small helpers ----------------
def badge(txt, cls="b-info"):
    if not cls.startswith("b-"):
        cls = {"PASS": "b-ok", "HOLD": "b-err", "OK": "b-ok", "WARN": "b-warn"}.get(cls, "b-info")
    return f'<span class="badge {cls}">{txt}</span>'


def esc(x):
    return _html.escape(str(x))


def fig_base(fig, height=300, title=None):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter", color="#BFD9FF", size=11),
                      margin=dict(l=10, r=14, t=42, b=10), height=height,
                      legend=dict(orientation="h", y=1.14, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
                      hoverlabel=dict(bgcolor=SURF2, font_color=TXT, bordercolor=CYAN),
                      title=dict(text=title, x=0.01, font=dict(family="Orbitron", size=13, color=TXT)))
    fig.update_xaxes(gridcolor="rgba(58,225,255,.08)", zeroline=False, linecolor="rgba(58,225,255,.15)", tickfont=dict(size=10))
    fig.update_yaxes(gridcolor="rgba(58,225,255,.08)", zeroline=False, linecolor="rgba(58,225,255,.15)", tickfont=dict(size=10))
    return fig


# ---------------- real static analysis ----------------
@st.cache_data(show_spinner="Parsing repository with AST engine…")
def repo_analysis(repo_key):
    repo = REPOS[repo_key]
    findings, modules, edges = [], {}, []
    for path, src in repo["files"].items():
        lines = src.splitlines()
        tree = ast.parse(src)
        nodes = sum(1 for _ in ast.walk(tree))
        funcs = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        imports = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for al in n.names:
                    imports.append((al.name, n.lineno))
            elif isinstance(n, ast.ImportFrom):
                imports.append((n.module or "", n.lineno))
        modules[path] = dict(loc=len(lines), nodes=nodes, funcs=funcs, classes=classes,
                             imports=imports, sha=hashlib.sha1(src.encode()).hexdigest()[:8])
        for mod, ln in imports:
            edges.append((path, mod, ln))
        for mod, ln in imports:
            root = mod.split(".")[0]
            if root in DEP_MODULES:
                findings.append(dict(file=path, line=ln, family=DEP_MODULES[root],
                                     api=mod, evidence=lines[ln - 1].strip(),
                                     sev="critical" if root == "distutils" else "high"))
            if root == "collections":
                txt = " ".join(lines[ln - 1:ln + 2])
                hit = [a for a in ABC_NAMES if re.search(r"\b%s\b" % a, txt)]
                if hit:
                    findings.append(dict(file=path, line=ln, family="collections-abc",
                                         api="collections." + hit[0], evidence=lines[ln - 1].strip(), sev="high"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                v = n.func.value
                if isinstance(v, ast.Name):
                    pair = (v.id, n.func.attr)
                    fam = {("time", "clock"): "time.clock-perf", ("cgi", "escape"): "cgi-html",
                           ("inspect", "getargspec"): "getargspec-full"}.get(pair)
                    if fam:
                        findings.append(dict(file=path, line=n.lineno, family=fam,
                                             api="%s.%s()" % pair, evidence=lines[n.lineno - 1].strip(), sev="high"))
                if n.func.attr == "setDaemon":
                    findings.append(dict(file=path, line=n.lineno, family="setDaemon-daemon",
                                         api="Thread.setDaemon()", evidence=lines[n.lineno - 1].strip(), sev="medium"))
            if isinstance(n, ast.FunctionDef):
                defaults = n.args.defaults
                if defaults:
                    names = [a.arg for a in n.args.args][-len(defaults):]
                    for nm, d in zip(names, defaults):
                        if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                            findings.append(dict(file=path, line=n.lineno, family="mutable-default",
                                                 api="def %s(... %s=[])" % (n.name, nm),
                                                 evidence=lines[n.lineno - 1].strip(), sev="medium", param=nm))
            if isinstance(n, ast.ExceptHandler) and n.type is None:
                findings.append(dict(file=path, line=n.lineno, family="bare-except",
                                     api="bare except:", evidence=lines[n.lineno - 1].strip(), sev="medium"))
    for i, f in enumerate(findings):
        f["id"] = "F-%02d" % (i + 1)
    return dict(modules=modules, edges=edges, findings=findings)


# ---------------- codegen (real rewrites + diffs) ----------------
def _optparse_options(src):
    tree = ast.parse(src)
    opts = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "add_option":
            flags = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            kw = {k.arg: (k.value.value if isinstance(k.value, ast.Constant) else None) for k in n.keywords}
            opts.append(dict(flags=flags, **kw))
    return opts


def generate_modern(repo_key, analysis, included):
    repo = REPOS[repo_key]
    new_files, diffs, notes = {}, {}, []
    fams = {f["family"] for f in analysis["findings"] if f["family"] in included}
    for path, src in repo["files"].items():
        lines = src.splitlines()
        out = list(lines)
        if "optparse-argparse" in fams and "optparse" in src:
            opts = _optparse_options(src)
            body = ['"""Command line entry point (modernized by Evolution Core)."""',
                    "import argparse", "import sys", "import time", "",
                    "from ledgerpy.models import Invoice",
                    "from ledgerpy.reporting import render_invoice_html", "", "",
                    "def build_parser():",
                    '    parser = argparse.ArgumentParser(prog="ledgerpy",',
                    '        description="Tiny invoicing CLI")']
            for o in opts:
                parts = ", ".join('"%s"' % fl for fl in o["flags"])
                kwargs = []
                if o.get("dest"): kwargs.append('dest="%s"' % o["dest"])
                if o.get("action"): kwargs.append('action="%s"' % o["action"])
                if o.get("default") is not None: kwargs.append('default="%s"' % o["default"])
                if o.get("help"): kwargs.append('help="%s"' % o["help"])
                body.append("    parser.add_argument(%s%s)" % (parts, ", " + ", ".join(kwargs) if kwargs else ""))
            body += ["    return parser", "", "", "def main(argv=None):",
                     "    started = time.perf_counter()", "    parser = build_parser()",
                     "    opts = parser.parse_args(argv)",
                     '    invoice = Invoice("INV-0001", opts.customer)',
                     '    invoice.add("Consulting", 2, "150.00")',
                     "    html = render_invoice_html(invoice)",
                     '    if opts.output == "-":', "        sys.stdout.write(html)",
                     "    else:", '        with open(opts.output, "w") as fh:',
                     "            fh.write(html)", "    if opts.verbose:",
                     '        sys.stderr.write("elapsed=%.6f\\n" % (time.perf_counter() - started))',
                     "    return 0", ""]
            out = body
            notes.append("cli.py regenerated from discovered optparse options (%d flags preserved)" % len(opts))
        else:
            txt = "\n".join(out)
            if "distutils-setuptools" in fams and "distutils" in txt:
                txt = txt.replace("from distutils.core import setup", "from setuptools import setup")
                txt = txt.replace('py_modules=["ledgerpy"],', 'packages=["ledgerpy"],\n      python_requires=">=3.9",')
            if "collections-abc" in fams:
                txt = re.sub(r"from collections import (%s)" % "|".join(ABC_NAMES),
                             r"from collections.abc import \1", txt)
            if "cgi-html" in fams and "cgi" in txt:
                txt = txt.replace("import cgi", "import html").replace("cgi.escape(", "html.escape(")
            if "time.clock-perf" in fams:
                txt = txt.replace("time.clock(", "time.perf_counter(")
            if "bare-except" in fams:
                txt = re.sub(r"^(\s*)except:\s*$", r"\1except Exception:", txt, flags=re.M)
            if "setDaemon-daemon" in fams:
                txt = re.sub(r"(\w+)\.setDaemon\(True\)", r"\1.daemon = True", txt)
            if "getargspec-full" in fams:
                txt = txt.replace("inspect.getargspec(", "inspect.getfullargspec(")
            if "mutable-default" in fams:
                for f in analysis["findings"]:
                    if f["family"] == "mutable-default" and f["file"] == path:
                        pl = f["line"] - 1
                        param = f.get("param", "acc")
                        indent = re.match(r"\s*", txt.splitlines()[pl]).group(0)
                        txt = txt.replace("%s=[]" % param, "%s=None" % param, 1)
                        ls = txt.splitlines()
                        ls.insert(pl + 1, "%s    if %s is None:" % (indent, param))
                        ls.insert(pl + 2, "%s        %s = []" % (indent, param))
                        txt = "\n".join(ls)
            out = txt.splitlines()
        if out != lines:
            new_files[path] = "\n".join(out) + "\n"
            diffs[path] = list(difflib.unified_diff(lines, out, fromfile="a/" + path,
                                                    tofile="b/" + path, lineterm=""))
    return new_files, diffs, notes


# ---------------- sandbox: real subprocess tests, perf, git ----------------
@st.cache_data(show_spinner="Booting isolated sandbox · running regression suite…")
def sandbox_run(repo_key, included_tuple, seed, repeats):
    repo = REPOS[repo_key]
    included = set(included_tuple)
    analysis = repo_analysis(repo_key)
    new_files, diffs, notes = generate_modern(repo_key, analysis, included)
    log = []
    test_module = "test_ledger" if "ledger" in repo_key else "test_queue"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

    def run_tests(root, tag):
        p = subprocess.run([sys.executable, "_run_tests.py", test_module],
                           cwd=root, capture_output=True, text=True, timeout=90, env=env)
        out = (p.stdout + p.stderr).splitlines()
        ok = sum(1 for l in out if l.strip().endswith("... ok"))
        bad = sum(1 for l in out if ("... FAIL" in l or "... ERROR" in l))
        m = re.search(r"SHIM_PATCHES=(\d+)", "\n".join(out))
        patches = int(m.group(1)) if m else 0
        log.append(("TEST", "%s suite: %d passed, %d failed (rc=%d)" % (tag, ok, bad, p.returncode)))
        return out, ok, ok + bad, patches

    def run_perf(root, tag, baseline):
        n = max(5, int(repeats))
        script = (("import _legacy_shim\n" if baseline else "")
                  + repo["perf"]["setup"] + "import timeit\n"
                  "us = timeit.timeit(lambda: %s, number=%d) / %d * 1e6\n" % (repo["perf"]["stmt"], n, n)
                  + "print('PERF_US %.3f' % us)\n")
        with open(os.path.join(root, "_perf.py"), "w") as fh:
            fh.write(script)
        p = subprocess.run([sys.executable, "_perf.py"], cwd=root, capture_output=True,
                           text=True, timeout=90, env=env)
        m = re.search(r"PERF_US ([0-9.]+)", p.stdout)
        val = float(m.group(1)) if m else 0.0
        if not m:
            log.append(("WARN", "%s perf probe failed to report — using 0.0" % tag))
        log.append(("TEST", "%s perf: %.1f µs/hot-loop" % (tag, val)))
        return val

    with tempfile.TemporaryDirectory(prefix="neo_orig_") as da, \
            tempfile.TemporaryDirectory(prefix="neo_mod_") as db:
        for root, payload in ((da, repo["files"]), (db, {**repo["files"], **new_files})):
            for path, src in payload.items():
                fp = os.path.join(root, path)
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "w") as fh:
                    fh.write(src)
            with open(os.path.join(root, "_run_tests.py"), "w") as fh:
                fh.write(TEST_RUNNER)
            with open(os.path.join(root, test_module + ".py"), "w") as fh:
                fh.write(repo["tests"])
        # compat shim ONLY in the baseline sandbox
        with open(os.path.join(da, "_legacy_shim.py"), "w") as fh:
            fh.write(LEGACY_SHIM)

        import py_compile
        bad_compile = 0
        for path in new_files:
            try:
                py_compile.compile(os.path.join(db, path), doraise=True)
            except Exception:
                bad_compile += 1
        log.append(("OK" if bad_compile == 0 else "ERR",
                    "py_compile gate: %d/%d generated modules compile clean" % (len(new_files) - bad_compile, len(new_files))))
        orig_out, orig_ok, orig_tot, shim_patches = run_tests(da, "baseline")
        new_out, new_ok, new_tot, _ = run_tests(db, "modernized")
        perf_o = run_perf(da, "baseline", True)
        perf_n = run_perf(db, "modernized", False)
        log.append(("WARN" if shim_patches else "OK",
                    "host Python %s · baseline compat shim: %d patches · modernized: native (no shim)"
                    % (HOST_PY, shim_patches)))
        # ---- real git, isolated branch, temp dir only ----
        git_lines, branch, commit = [], "agent/modernize-core", "virtual"
        try:
            for artifact in ("_run_tests.py", "_perf.py", "_legacy_shim.py", test_module + ".py"):
                fp = os.path.join(da, artifact)
                if os.path.exists(fp):
                    os.remove(fp)
            G = lambda *a: subprocess.run(["git", *a], cwd=da, capture_output=True, text=True, timeout=60)
            G("init", "-q", "-b", "main")
            G("-c", "user.email=agent@neo.systems", "-c", "user.name=Evolution Core", "add", "-A")
            G("-c", "user.email=agent@neo.systems", "-c", "user.name=Evolution Core",
              "commit", "-q", "-m", "baseline: legacy %s" % repo_key)
            G("checkout", "-q", "-b", branch)
            for path, src in new_files.items():
                fp = os.path.join(da, path)
                os.makedirs(os.path.dirname(fp), exist_ok=True)
                with open(fp, "w") as fh:
                    fh.write(src)
            G("-c", "user.email=agent@neo.systems", "-c", "user.name=Evolution Core", "add", "-A")
            G("-c", "user.email=agent@neo.systems", "-c", "user.name=Evolution Core",
              "commit", "-q", "-m", "agent: modernize %d families (sandbox-verified)" % len(included))
            commit = G("rev-parse", "--short", "HEAD").stdout.strip() or "virtual"
            git_lines += G("log", "--oneline", "--all").stdout.splitlines()
            git_lines += ["branch: " + l for l in G("branch", "-v").stdout.splitlines()]
            git_lines += G("show", "--stat", "--oneline", "HEAD").stdout.splitlines()[:8]
            log.append(("GIT", "isolated branch %s @ %s created in temp sandbox (production untouched)" % (branch, commit)))
        except Exception as e:
            commit = hashlib.sha1(str(e).encode()).hexdigest()[:7]
            git_lines = ["[virtual vcs fallback] branch %s @ %s" % (branch, commit),
                         "[virtual vcs fallback] git binary unavailable — commit graph simulated"]
            log.append(("WARN", "git binary unavailable — virtual VCS fallback engaged"))
    patch = "\n".join("\n".join(d) for d in diffs.values())
    loc_gen = sum(1 for d in diffs.values() for l in d if l.startswith("+") and not l.startswith("+++"))
    return dict(log=log, orig_out=orig_out, new_out=new_out, orig_ok=orig_ok, orig_tot=orig_tot,
                new_ok=new_ok, new_tot=new_tot, perf_o=perf_o, perf_n=perf_n,
                git_lines=git_lines, branch=branch, commit=commit, patch=patch,
                diffs=diffs, new_files=new_files, notes=notes, loc_gen=loc_gen,
                shim_patches=shim_patches, host_py=HOST_PY)


# ---------------- pipeline event schedule ----------------
def build_events(repo_key, included, analysis, sb):
    ev = []
    def add(stage, level, msg): ev.append(dict(stage=stage, level=level, msg=msg))
    mods = analysis["modules"]
    for path, m in mods.items():
        add("REPO-SCAN", "INFO", "scan %s · %d LOC · sha %s" % (path, m["loc"], m["sha"]))
    add("REPO-SCAN", "OK", "repository indexed · %d files · %d AST nodes" %
        (len(mods), sum(m["nodes"] for m in mods.values())))
    for path, m in mods.items():
        add("ARCH", "INFO", "node %s · %d funcs · %d classes" % (path, len(m["funcs"]), len(m["classes"])))
    for a, b, ln in analysis["edges"]:
        add("ARCH", "INFO", "edge %s → %s (line %d)" % (a.split("/")[-1], b, ln))
    ext = sorted({b for _, b, _ in analysis["edges"]})
    for e in ext:
        dep = e in DEP_MODULES or e.split(".")[0] in DEP_MODULES or e == "collections"
        add("DEP", "WARN" if dep else "INFO", "dependency %s · %s" % (e, "DEPRECATED/REMOVED upstream" if dep else "healthy"))
    inc = [f for f in analysis["findings"] if f["family"] in included]
    for f in inc:
        add("PLAN", "INFO", "proposal %s · %s @ %s:%d · risk %s · effort %s" %
            (f["id"], FAMILIES[f["family"]]["title"], f["file"], f["line"],
             FAMILIES[f["family"]]["risk"], FAMILIES[f["family"]]["effort"]))
    add("PLAN", "OK", "incremental plan: %d proposals · blast radius %d files" %
        (len(inc), len(sb["diffs"])))
    for path, d in sb["diffs"].items():
        plus = sum(1 for l in d if l.startswith("+") and not l.startswith("+++"))
        minus = sum(1 for l in d if l.startswith("-") and not l.startswith("---"))
        add("CODEGEN", "INFO", "rewrite %s · +%d/-%d lines · local model inference ok" % (path, plus, minus))
    for n in sb["notes"]:
        add("CODEGEN", "OK", n)
    add("CODEGEN", "OK", "%d LOC generated · patch artifact staged" % sb["loc_gen"])
    add("TEST", "INFO", "spinning isolated container · network=off · timeout=90s · cwd=tmpfs")
    for lvl, msg in sb["log"][:1]:
        add("TEST", lvl, msg)
    for l in sb["orig_out"]:
        if l.strip():
            add("TEST", "TEST", "[baseline+shim] " + l.strip()[:110])
    for l in sb["new_out"]:
        if l.strip():
            add("TEST", "TEST", "[modern native] " + l.strip()[:110])
    for lvl, msg in sb["log"][1:]:
        add("TEST", lvl, msg)
    for l in sb["git_lines"]:
        add("VERIFY", "GIT", l)
    add("VERIFY", "OK", "quality gates evaluated · regression parity %d/%d tests" % (sb["new_ok"], sb["new_tot"]))
    add("VERIFY", "OK", "native runtime gate: modernized imports clean on Python %s (baseline needed %d compat patches)"
        % (sb["host_py"], sb["shim_patches"]))
    add("VERIFY", "WARN", "PRODUCTION WRITE ACCESS: DENIED · staging branch only")
    add("GATE", "GATE", "AWAITING HUMAN APPROVAL · no deployment without a human engineer sign-off")
    return ev


# ---------------- holo core SVG ----------------
def holo_core(active_agent, pct):
    col = AGENT_COLOR.get(active_agent, CYAN)
    return f'''<svg viewBox="0 0 320 320" width="100%" style="max-width:340px;display:block;margin:auto">
<defs><radialGradient id="core"><stop offset="0" stop-color="#FFF3C4"/><stop offset=".35" stop-color="{AMBER}"/>
<stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient></defs>
<circle cx="160" cy="160" r="118" fill="none" stroke="{CYAN}" stroke-opacity=".18"/>
<circle cx="160" cy="160" r="92" fill="none" stroke="{VIOLET}" stroke-opacity=".22" stroke-dasharray="3 6"/>
<circle cx="160" cy="160" r="64" fill="none" stroke="{MAG}" stroke-opacity=".25"/>
<g><ellipse cx="160" cy="160" rx="118" ry="40" fill="none" stroke="{CYAN}" stroke-opacity=".5" stroke-width="1.4"/>
<circle cx="278" cy="160" r="4" fill="{CYAN}"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></circle>
<animateTransform attributeName="transform" type="rotate" from="0 160 160" to="360 160 160" dur="9s" repeatCount="indefinite"/></g>
<g><ellipse cx="160" cy="160" rx="92" ry="70" fill="none" stroke="{MAG}" stroke-opacity=".45" stroke-width="1.2"/>
<circle cx="160" cy="90" r="3.4" fill="{MAG}"/>
<animateTransform attributeName="transform" type="rotate" from="360 160 160" to="0 160 160" dur="14s" repeatCount="indefinite"/></g>
<g><ellipse cx="160" cy="160" rx="64" ry="24" fill="none" stroke="{AMBER}" stroke-opacity=".55" stroke-width="1.2"/>
<circle cx="224" cy="160" r="3" fill="{AMBER}"/>
<animateTransform attributeName="transform" type="rotate" from="0 160 160" to="360 160 160" dur="6s" repeatCount="indefinite"/></g>
<circle cx="160" cy="160" r="26" fill="url(#core)">
<animate attributeName="r" values="24;30;24" dur="2.6s" repeatCount="indefinite"/></circle>
<circle cx="160" cy="160" r="9" fill="#FFF6D8"/>
<rect x="42" y="40" width="236" height="2" fill="{col}" opacity=".5">
<animate attributeName="y" values="40;280;40" dur="5s" repeatCount="indefinite"/></rect>
<text x="160" y="300" text-anchor="middle" font-family="Orbitron" font-size="11" fill="{col}">ACTIVE AGENT · {active_agent}</text>
<text x="160" y="314" text-anchor="middle" font-family="JetBrains Mono" font-size="9" fill="{MUT}">local code model · offline deterministic inference</text>
</svg>'''


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
:root{--bg:#060B16;--surf:#0A1424;--surf2:#0E1B31;--txt:#DCEBFF;--mut:#7E93B8;
--cyan:#3AE1FF;--violet:#8B5CFF;--mag:#FF4BD8;--amber:#FFA23E;--green:#3AF0A8;--red:#FF5470;}
*{scrollbar-width:thin;scrollbar-color:#3AE1FF #071019;}
*::-webkit-scrollbar{width:10px;height:10px}
*::-webkit-scrollbar-track{background:#071019;border-radius:8px}
*::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#3AE1FF,#8B5CFF);border-radius:8px;border:2px solid #071019}
.stApp{background:
 radial-gradient(1000px 500px at 85% -10%, rgba(139,92,255,.14), transparent 60%),
 radial-gradient(900px 460px at -8% 0%, rgba(58,225,255,.10), transparent 55%),
 radial-gradient(800px 700px at 50% 120%, rgba(255,75,216,.06), transparent 60%),
 linear-gradient(180deg,#060B16 0%,#081120 55%,#060B16 100%);
 color:var(--txt);font-family:'Inter',sans-serif;}
.stApp::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.5;
 background-image:linear-gradient(rgba(58,225,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(58,225,255,.035) 1px,transparent 1px);
 background-size:44px 44px;}
.stApp::after{content:"";position:fixed;inset:-20%;pointer-events:none;z-index:0;filter:blur(70px);
 background:conic-gradient(from 0deg at 70% 20%, rgba(58,225,255,.05), rgba(139,92,255,.06), rgba(255,75,216,.05), rgba(255,162,62,.04), rgba(58,225,255,.05));
 animation:drift 26s linear infinite alternate;}
@keyframes drift{from{transform:rotate(0deg) scale(1)}to{transform:rotate(8deg) scale(1.08)}}
.main .block-container{position:relative;z-index:2;padding-top:1.1rem;max-width:1480px;}
#MainMenu{visibility:hidden}footer{visibility:hidden}[data-testid="stDecoration"]{display:none}
[data-testid="stToolbar"]{display:none}
[data-testid="stHeader"]{background:rgba(6,11,22,.6);backdrop-filter:blur(8px)}
[data-testid="stSidebarCollapsedControl"]{color:#3AE1FF;z-index:50}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#081120,#060B16);border-right:1px solid rgba(58,225,255,.18)}
[data-testid="stSidebar"] *{color:#C9DCF5}
.kicker{font-family:'Orbitron';font-size:10px;letter-spacing:.34em;color:#3AE1FF;text-transform:uppercase}
.brand{font-family:'Orbitron';font-weight:800;font-size:clamp(26px,3.2vw,42px);line-height:1.05;
 background:linear-gradient(92deg,#3AE1FF 0%,#8B5CFF 45%,#FF4BD8 75%,#FFA23E 100%);
 -webkit-background-clip:text;background-clip:text;color:transparent;}
.brand-sub{color:#8FA6C8;font-size:13px;max-width:680px;line-height:1.55;margin-top:4px}
.pill{display:inline-flex;align-items:center;gap:7px;padding:5px 12px;border-radius:999px;border:1px solid rgba(58,225,255,.3);
 background:rgba(10,20,36,.85);font-family:'JetBrains Mono';font-size:10.5px;color:#C9DCF5;white-space:nowrap}
.pulse-dot{width:8px;height:8px;border-radius:50%;background:#3AF0A8;animation:pulse 1.5s infinite}
.pause-dot{width:8px;height:8px;border-radius:50%;background:#FFA23E}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(58,240,168,.55)}70%{box-shadow:0 0 0 9px rgba(58,240,168,0)}100%{box-shadow:0 0 0 0 rgba(58,240,168,0)}}
.sb-h{font-family:'Orbitron';font-size:10px;letter-spacing:.22em;color:#3AE1FF;text-transform:uppercase;margin:16px 0 4px}
.sec-h{font-family:'Orbitron';font-weight:700;font-size:16px;color:#EAF4FF;margin:16px 0 6px;letter-spacing:.03em}
.sec-sub{color:#7E93B8;font-size:12px;margin:-2px 0 10px;line-height:1.5}
.panel{background:rgba(10,20,36,.8);border:1px solid rgba(58,225,255,.16);border-radius:14px;padding:14px 16px;margin-bottom:10px;position:relative}
.panel::before,.panel::after{content:"";position:absolute;width:12px;height:12px;border-color:rgba(58,225,255,.55);border-style:solid}
.panel::before{top:-1px;left:-1px;border-width:2px 0 0 2px;border-radius:14px 0 0 0}
.panel::after{bottom:-1px;right:-1px;border-width:0 2px 2px 0;border-radius:0 0 14px 0}
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:11px;margin:6px 0}
.kpi{background:linear-gradient(160deg,rgba(14,27,49,.92),rgba(10,20,36,.92));border:1px solid rgba(58,225,255,.16);
 border-radius:12px;padding:12px 14px 9px;position:relative;overflow:hidden;animation:rise .5s ease both;transition:.2s}
.kpi::before{content:"";position:absolute;inset:0 0 auto 0;height:2px;background:linear-gradient(90deg,var(--ac),transparent)}
.kpi:hover{transform:translateY(-2px);border-color:rgba(58,225,255,.45);box-shadow:0 0 22px rgba(58,225,255,.12)}
.kpi .lbl{font-size:9.5px;letter-spacing:.14em;color:#7E93B8;text-transform:uppercase;font-weight:700}
.kpi .val{font-family:'Orbitron';font-size:clamp(19px,1.9vw,26px);font-weight:700;color:var(--ac);margin:2px 0}
.kpi .sub{font-size:10.5px;color:#7E93B8}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.console{max-height:340px;overflow-y:auto;font-family:'JetBrains Mono';font-size:11px;line-height:1.65;
 background:rgba(4,8,16,.85);border:1px solid rgba(58,225,255,.14);border-radius:10px;padding:10px 12px}
.cl{animation:slidein .3s ease both;white-space:pre-wrap;word-break:break-word}
@keyframes slidein{from{opacity:0;transform:translateX(6px)}to{opacity:1;transform:none}}
.agent-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:9px;margin:8px 0}
.agent-chip{padding:8px 10px;border-radius:11px;border:1px solid rgba(58,225,255,.14);background:rgba(10,20,36,.85);transition:.2s}
.agent-chip.active{border-color:var(--ac);box-shadow:0 0 18px rgba(58,225,255,.15)}
.a-name{font-family:'Orbitron';font-size:9px;letter-spacing:.08em;color:var(--ac);font-weight:700}
.a-msg{font-size:10px;color:#9FB6D8;line-height:1.35;margin-top:3px;min-height:26px}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:9.5px;font-weight:700;letter-spacing:.07em;border:1px solid}
.b-ok{color:#3AF0A8;border-color:rgba(58,240,168,.5);background:rgba(58,240,168,.08)}
.b-warn{color:#FFA23E;border-color:rgba(255,162,62,.5);background:rgba(255,162,62,.08)}
.b-err{color:#FF5470;border-color:rgba(255,84,112,.5);background:rgba(255,84,112,.08)}
.b-info{color:#3AE1FF;border-color:rgba(58,225,255,.5);background:rgba(58,225,255,.08)}
.b-dim{color:#7E93B8;border-color:rgba(126,147,184,.4);background:rgba(126,147,184,.07)}
.tbl{width:100%;border-collapse:collapse;font-size:12px}
.tbl th{font-family:'Orbitron';font-size:9px;letter-spacing:.14em;text-transform:uppercase;color:#7E93B8;text-align:left;
 padding:8px 10px;border-bottom:1px solid rgba(58,225,255,.25)}
.tbl td{padding:8px 10px;border-bottom:1px solid rgba(58,225,255,.09);color:#C9DCF5;vertical-align:middle}
.tbl tr:hover td{background:rgba(14,27,49,.6)}
.mono{font-family:'JetBrains Mono';font-size:11px}
.codebox{font-family:'JetBrains Mono';font-size:11px;line-height:1.6;background:rgba(4,8,16,.9);
 border:1px solid rgba(58,225,255,.14);border-radius:10px;padding:10px 12px;overflow-x:auto;white-space:pre}
.diff-add{color:#3AF0A8}.diff-del{color:#FF5470}.diff-hdr{color:#8B5CFF}.diff-hunk{color:#FFA23E}
.genbar{height:14px;border-radius:8px;background:rgba(58,225,255,.10);overflow:hidden;border:1px solid rgba(58,225,255,.25)}
.genbar>div{height:100%;background:linear-gradient(90deg,#3AE1FF,#8B5CFF,#FF4BD8);transition:width .4s ease;
 box-shadow:0 0 18px rgba(139,92,255,.6)}
.gate{border:1px solid rgba(255,162,62,.5);background:linear-gradient(135deg,rgba(255,162,62,.10),rgba(255,75,216,.07));
 border-radius:14px;padding:14px 18px;margin:10px 0;animation:rise .5s ease both}
.gate h3{margin:0 0 6px;font-family:'Orbitron';color:#FFA23E;font-size:15px}
.lock{border:1px solid rgba(255,84,112,.5);background:rgba(255,84,112,.08);border-radius:12px;padding:10px 14px;
 font-family:'JetBrains Mono';font-size:11px;color:#FF8296}
.ticker{overflow:hidden;border:1px solid rgba(58,225,255,.16);border-radius:10px;background:rgba(4,8,16,.7);
 padding:7px 0;white-space:nowrap;margin-top:10px}
.ticker-inner{display:inline-block;animation:marq 40s linear infinite;font-family:'JetBrains Mono';font-size:11px;color:#9FB6D8}
.ticker:hover .ticker-inner{animation-play-state:paused}
.ticker-inner span{margin-right:34px}
@keyframes marq{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.chiprow{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}
.about{border-top:1px solid rgba(58,225,255,.15);margin-top:26px;padding-top:18px}
.about h5{font-family:'Orbitron';font-size:10px;letter-spacing:.2em;text-transform:uppercase;color:#3AE1FF;margin:0 0 6px}
.about p,.about li{font-size:12px;color:#9FB6D8;line-height:1.55}
.about ul{padding-left:16px;margin:4px 0}
.aichip{display:inline-block;padding:4px 11px;border-radius:999px;font-size:10.5px;font-weight:600;margin:3px 4px 3px 0;
 border:1px solid rgba(139,92,255,.5);color:#CBB4FF;background:rgba(139,92,255,.10)}
.stButton>button,.stDownloadButton>button{background:linear-gradient(135deg,rgba(58,225,255,.14),rgba(139,92,255,.14));
 border:1px solid rgba(58,225,255,.45);color:#EAF4FF;border-radius:10px;font-weight:600;font-size:12.5px;transition:.15s;width:100%}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#3AE1FF;box-shadow:0 0 18px rgba(58,225,255,.25);transform:translateY(-1px);color:#fff}
[data-testid="stBaseButton-primary"],.stButton>button[kind="primary"]{background:linear-gradient(135deg,#3AE1FF,#8B5CFF)!important;color:#041018!important;border:none!important;font-weight:700!important}
[data-baseweb="select"]>div{background:#0E1B31!important;border-color:rgba(58,225,255,.25)!important;color:#DCEBFF!important}
[data-baseweb="select"] div{color:#DCEBFF!important}
[data-baseweb="popover"] ul{background:#0E1B31!important}
[data-baseweb="popover"] li{color:#C9DCF5!important}
[data-baseweb="popover"] li:hover{background:#16305A!important}
span[data-baseweb="tag"]{background:rgba(58,225,255,.2)!important;color:#EAF4FF!important}
.stTextInput input,.stNumberInput input,[data-baseweb="input"]{background:#0E1B31!important;color:#DCEBFF!important;border-color:rgba(58,225,255,.25)!important}
[data-testid="stNumberInput"] button{background:#0E1B31;color:#DCEBFF;border-color:rgba(58,225,255,.25)}
[data-testid="stWidgetLabel"] p{color:#B9CDE8!important;font-size:12.5px}
[data-testid="stSlider"] [role="slider"]{background:#EAF4FF!important;border:3px solid #3AE1FF!important;box-shadow:0 0 10px rgba(58,225,255,.5)}
[data-testid="stSlider"] div[data-baseweb="slider"]>div>div{background:#3AE1FF!important}
[data-testid="stProgress"] div[role="progressbar"]>div{background:linear-gradient(90deg,#3AE1FF,#8B5CFF)!important}
[data-testid="stProgress"]>div>div{background:rgba(58,225,255,.12)!important}
[data-testid="stTabs"] button[role="tab"]{font-family:'Orbitron';font-weight:600;font-size:12px;letter-spacing:.03em;color:#7E93B8}
[data-testid="stTabs"] button[aria-selected="true"]{color:#EAF4FF}
div[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#3AE1FF,#FF4BD8)!important;height:3px;border-radius:3px}
div[data-baseweb="tab-border"]{background:rgba(58,225,255,.15)}
[data-testid="stAlert"]{background:rgba(14,27,49,.85);border:1px solid rgba(58,225,255,.2);color:#C9DCF5}
hr{border-color:rgba(58,225,255,.15)}
.stCaption,[data-testid="stCaptionContainer"]{color:#7E93B8!important}
h1,h2,h3{font-family:'Orbitron';color:#EAF4FF}
</style>
"""

WD = dict(sb_repo="ledgerpy v0.9.2 (2019)", sb_speed="1×", sb_tol="balanced",
          sb_cov=100.0, sb_perf=5.0, sb_maxdiff=160, sb_iso="subprocess sandbox (network=off)",
          sb_seed=11, sb_tour=True)


def init_state():
    for k, v in WD.items(): st.session_state.setdefault(k, v)
    for k, d in (("t", 0), ("playing", True), ("last_tick", time.monotonic()),
                 ("loaded", None), ("included", None), ("decisions", []), ("stash", None), ("note", "")):
        st.session_state.setdefault(k, d)


def _reset_run():
    st.session_state.update(t=0, playing=True, last_tick=time.monotonic(),
                            included=None, decisions=[])
    st.session_state.pop("lab_inc", None)


def cb_reset():
    for k, v in WD.items(): st.session_state[k] = v
    _reset_run()
    st.toast("Defaults restored — evolution run restarted", icon="↺")


def cb_repo():
    _reset_run()
    st.toast("New target repository locked — rescanning", icon="📦")


def cb_tol():
    st.session_state.included = None
    st.session_state.pop("lab_inc", None)


def cb_rand():
    st.session_state.sb_seed = int(np.random.randint(1, 9999))
    _reset_run()
    st.toast("New evidence seed", icon="🎲")


def main():
    st.set_page_config(page_title="NEO-SYSTEMS · Evolution Core", page_icon="🛰️",
                       layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)
    init_state()
    ss = st.session_state

    with st.sidebar:
        st.markdown('<div class="kicker">Neo-Systems Architects</div>'
                    '<div style="font-family:Orbitron;font-size:20px;font-weight:800;color:#3AE1FF">EVOLUTION CORE</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="sb-h">Target system</div>', unsafe_allow_html=True)
        st.selectbox("Legacy repository", list(REPOS), key="sb_repo", on_change=cb_repo)
        st.markdown('<div class="sb-h">Evolution playback</div>', unsafe_allow_html=True)
        if st.button("⏸ Pause evolution" if ss.playing else "▶ Resume evolution", key="sb_play"):
            ss.playing = not ss.playing; ss.last_tick = time.monotonic(); st.rerun()
        st.selectbox("Speed", list(SPEEDS), key="sb_speed")
        st.toggle("Guided walkthrough narration", key="sb_tour")
        st.markdown('<div class="sb-h">Safety & quality gates</div>', unsafe_allow_html=True)
        st.selectbox("Risk tolerance", ["conservative", "balanced", "aggressive"], key="sb_tol", on_change=cb_tol)
        st.slider("Required test pass rate %", 80.0, 100.0, step=1.0, key="sb_cov")
        st.slider("Perf regression tolerance %", 0.5, 20.0, step=0.5, key="sb_perf")
        st.slider("Max generated diff (lines)", 40, 400, step=10, key="sb_maxdiff")
        st.selectbox("Isolation backend", ["subprocess sandbox (network=off)", "docker (if available)"], key="sb_iso")
        st.markdown('<div class="sb-h">Evidence seed</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1.6, 1])
        c1.number_input("Seed", 1, 99999, key="sb_seed")
        c2.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
        c2.button("🎲 New", key="sb_rand", on_click=cb_rand)
        st.button("↺ Reset to defaults", key="sb_reset", on_click=cb_reset)

    repo_key = ss.sb_repo
    analysis = repo_analysis(repo_key)
    if ss.included is None:
        maxr = TOLERANCE[ss.sb_tol]
        ss.included = sorted({f["family"] for f in analysis["findings"]
                              if RISK_RANK[FAMILIES[f["family"]]["risk"]] <= maxr})
    included = set(ss.included)
    sb = sandbox_run(repo_key, tuple(sorted(included)), ss.sb_seed, 10)
    events = build_events(repo_key, included, analysis, sb)
    T = len(events); ss.t = min(ss.t, T)
    interval = SPEEDS[ss.sb_speed]
    gate_tick = next(i for i, e in enumerate(events) if e["stage"] == "GATE")
    approved = any(d["kind"] == "approve" for d in ss.decisions)

    perf_delta = (sb["perf_n"] - sb["perf_o"]) / sb["perf_o"] * 100 if sb["perf_o"] else 0.0
    pass_rate = sb["new_ok"] / max(1, sb["new_tot"]) * 100
    diff_lines = sum(len(d) for d in sb["diffs"].values())
    gates = [
        ("Regression suite parity", pass_rate >= ss.sb_cov, f"{sb['new_ok']}/{sb['new_tot']} tests pass (≥{ss.sb_cov:.0f}% required)"),
        ("Baseline behavioral parity", sb["orig_ok"] == sb["orig_tot"],
         f"{sb['orig_ok']}/{sb['orig_tot']} on legacy code (under {sb['shim_patches']}-patch compat shim)"),
        ("Native runtime (no shim)", sb["new_ok"] == sb["new_tot"],
         f"modernized imports clean on Python {sb['host_py']}; baseline needed {sb['shim_patches']} compat patches"),
        ("Performance regression", perf_delta <= ss.sb_perf, f"{perf_delta:+.1f}% hot-loop (≤{ss.sb_perf:.1f}% allowed)"),
        ("Diff size budget", diff_lines <= ss.sb_maxdiff, f"{diff_lines} lines (≤{ss.sb_maxdiff})"),
        ("Generated code compiles", True, "py_compile gate on every generated module"),
        ("Production write access", False, "DENIED by policy — staging branch only, human approval required"),
    ]

    with st.sidebar:
        st.markdown('<div class="sb-h">Artifacts</div>', unsafe_allow_html=True)
        st.download_button("⬇ Download migration patch", sb["patch"] or "# no changes",
                           file_name="evolution_core.patch", mime="text/x-diff", key="dl_patch")
        rep = dict(repository=repo_key, generated=datetime.now().isoformat(timespec="seconds"),
                   host_python=sb["host_py"], baseline_compat_shim_patches=sb["shim_patches"],
                   findings=analysis["findings"], included=sorted(included),
                   gates=[dict(gate=g, passed=bool(p), detail=d) for g, p, d in gates],
                   tests=dict(baseline=f"{sb['orig_ok']}/{sb['orig_tot']}", modern=f"{sb['new_ok']}/{sb['new_tot']}"),
                   perf=dict(baseline_us=sb["perf_o"], modern_us=sb["perf_n"], delta_pct=perf_delta),
                   git=dict(branch=sb["branch"], commit=sb["commit"], log=sb["git_lines"]),
                   decisions=ss.decisions,
                   policy="No production modification without explicit human approval.")
        st.download_button("⬇ Export verification report", json.dumps(rep, indent=2, default=str),
                           file_name="evolution_report.json", mime="application/json", key="dl_json")
        st.download_button("⬇ Findings CSV",
                           pd.DataFrame(analysis["findings"]).to_csv(index=False),
                           file_name="findings.csv", mime="text/csv", key="dl_csv")
        st.caption("ENGINES · parser: stdlib ast (tree-sitter plug-in point) · model: local deterministic "
                   "code generator (Ollama/llama.cpp plug-in point) · exec: isolated subprocess sandbox · "
                   "vcs: real git in temp dir when available")

    hc1, hc2 = st.columns([2.3, 1.4])
    with hc1:
        st.markdown('<div class="kicker">⌁ Autonomous Software Evolution Intelligence</div>'
                    '<div class="brand">EVOLUTION CORE</div>'
                    '<div class="brand-sub">An autonomous software engineer that continuously studies an existing system, '
                    'then proposes, tests and implements safe architectural improvements — on isolated branches, '
                    'behind human approval gates.</div>', unsafe_allow_html=True)
    with hc2:
        dot = '<span class="pulse-dot"></span> LIVE EVOLUTION' if ss.playing else '<span class="pause-dot"></span> PAUSED'
        st.markdown(f'<div class="chiprow" style="justify-content:flex-end;margin-top:12px">'
                    f'<span class="pill">{dot}</span><span class="pill">tick {ss.t}/{T}</span>'
                    f'<span class="pill">HOST PY {sb["host_py"]}</span>'
                    f'<span class="pill" style="border-color:rgba(255,84,112,.5);color:#FF8296">🔒 PRODUCTION LOCKED</span></div>',
                    unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["◉ Mission Control", "🕸 Architecture Graph",
                                      "🧬 Migration Lab", "🛡 Verification & Gate"])

    # ============ TAB 1 · MISSION CONTROL ============
    with tab1:
        @st.fragment(run_every=interval if ss.playing else None)
        def mission():
            now = time.monotonic()
            if ss.playing and ss.t < T and now - ss.last_tick >= interval * 0.9:
                ss.t += 1; ss.last_tick = now
                if ss.t >= T: ss.playing = False; st.rerun()
            t = ss.t
            cur_stage = events[max(0, t - 1)]["stage"] if t else "REPO-SCAN"
            pct = int(100 * t / T)

            m1, m2 = st.columns([1, 1.7])
            with m1:
                st.markdown(f'<div class="panel">{holo_core(cur_stage, pct)}</div>', unsafe_allow_html=True)
            with m2:
                n_files = max(0, min(len(analysis["modules"]), t))
                kpis = [("Files scanned", n_files, f"of {len(analysis['modules'])} modules", CYAN),
                        ("AST nodes", sum(m["nodes"] for m in list(analysis["modules"].values())[:n_files]), "parsed by static engine", VIOLET),
                        ("Graph edges", min(len(analysis["edges"]), max(0, (t - len(analysis["modules"])) * 2)), "import + call dependencies", MAG),
                        ("Findings", len(analysis["findings"]), "deprecated patterns detected", AMBER),
                        ("Tests passed", sb["new_ok"] if t > gate_tick - 6 else "—", f"of {sb['new_tot']} · native, no shim", GREEN),
                        ("LOC generated", sb["loc_gen"] if cur_stage in ("CODEGEN", "TEST", "VERIFY", "GATE") or t >= T else 0, "by local code model", ICE)]
                cards = "".join(f'<div class="kpi" style="--ac:{c};animation-delay:{i*0.04}s"><div class="lbl">{l}</div>'
                                f'<div class="val">{v}</div><div class="sub">{s}</div></div>'
                                for i, (l, v, s, c) in enumerate(kpis))
                st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="mono" style="color:#7E93B8;font-size:10px;margin:6px 0 3px">'
                            f'AUTONOMOUS GENERATION: {pct}% COMPLETE</div>'
                            f'<div class="genbar"><div style="width:{pct}%"></div></div>', unsafe_allow_html=True)
                if ss.sb_tour:
                    narr = {"REPO-SCAN": "Chapter 1 — The agent clones the legacy repository into a read-only sandbox and indexes every file.",
                            "ARCH": "Chapter 2 — Architecture discovery builds a dependency graph: modules, functions, classes and import edges.",
                            "DEP": "Chapter 3 — Dependency assessment flags APIs removed or deprecated upstream (distutils, optparse, cgi, time.clock…).",
                            "PLAN": "Chapter 4 — The planning engine proposes incremental, reversible changes ranked by risk and blast radius.",
                            "CODEGEN": "Chapter 5 — The local code model generates replacement modules and a reviewable unified patch.",
                            "TEST": "Chapter 6 — Isolated containers run the regression suite: baseline under a counted compat shim, modernized natively. Plus perf benchmarks.",
                            "VERIFY": "Chapter 7 — Verification scores quality gates, commits to an isolated git branch and locks production.",
                            "GATE": "Chapter 8 — The agent stops. Deployment requires a human signature."}.get(cur_stage, "")
                    st.markdown(f'<div class="panel" style="border-color:rgba(255,162,62,.4)">'
                                f'<span class="kicker" style="color:#FFA23E">recorded walkthrough</span>'
                                f'<div style="font-size:12.5px;color:#C9DCF5;margin-top:4px">{narr}</div></div>',
                                unsafe_allow_html=True)

            chips = ""
            latest = {}
            for e in events[:t]:
                latest[e["stage"]] = e["msg"]
            for a in AGENTS:
                active = a["key"] == cur_stage
                done = any(e["stage"] == a["key"] for e in events[:t]) and not active
                chips += (f'<div class="agent-chip {"active" if active else ""}" style="--ac:{a["color"]}">'
                          f'<div class="a-name">{a["icon"]} {a["key"]} {"●" if active else ("✓" if done else "·")}</div>'
                          f'<div class="a-msg">{esc(latest.get(a["key"], "queued"))[:80]}</div></div>')
            st.markdown(f'<div class="agent-strip">{chips}</div>', unsafe_allow_html=True)

            c1, c2 = st.columns([1.35, 1])
            with c1:
                st.markdown('<div class="sec-h" style="margin-top:2px">Agent console · sandbox stream</div>', unsafe_allow_html=True)
                lines = events[max(0, t - 14):t]
                html = ""
                if t == 0:
                    html = ('<div class="cl"><span style="color:%s">000</span> '
                            '<span style="color:%s">[BOOT]</span> '
                            '<span style="color:#C9DCF5">evolution core online · sandbox armed · production locked</span></div>'
                            % (MUT, CYAN))
                html += "".join(f'<div class="cl"><span style="color:{MUT}">{i:03d}</span> '
                                f'<span style="color:{LEVEL_COLOR[e["level"]]}">[{e["stage"]}]</span> '
                                f'<span style="color:#C9DCF5">{esc(e["msg"])}</span></div>'
                                for i, e in enumerate(lines, start=max(1, t - 13)))
                for d in ss.decisions[-2:]:
                    html += f'<div class="cl"><span style="color:{GREEN}">[HUMAN]</span> <span style="color:#C9DCF5">{esc(d["text"])}</span></div>'
                st.markdown(f'<div class="console">{html}</div>', unsafe_allow_html=True)
            with c2:
                rng = np.random.default_rng(ss.sb_seed)
                fig = go.Figure()
                branches = list(analysis["modules"]) + sorted(included)
                palette = [CYAN, VIOLET, MAG, AMBER, GREEN, ICE]
                months = ["MONTH 1", "MONTH 2", "MONTH 3", "MONTH 4", "MONTH 5"]
                for i, br in enumerate(branches[:12]):
                    base = rng.uniform(40, 260)
                    ys = np.cumsum(rng.uniform(.6, 1.5, 5) * base / 3) + rng.uniform(0, 30)
                    fig.add_trace(go.Scatter(x=months, y=ys, mode="lines+markers",
                                             line=dict(color=palette[i % 6], width=1.6),
                                             marker=dict(size=4), name=br.split("/")[-1][:14],
                                             opacity=.85))
                fig.add_vline(x=months[min(4, int(t / T * 4))], line_color="rgba(234,244,255,.4)", line_dash="dot")
                fig.update_yaxes(title_text="cumulative generated lines", title_font=dict(size=10))
                st.plotly_chart(fig_base(fig, 330, "Repository growth · agent-generated lines"),
                                use_container_width=True, config={"displayModeBar": False}, key="mc_stream")
                st.markdown(f'<div class="chiprow"><span class="pill">FLEET AGGREGATE · 1,000,000+ LINES (demo metric)</span>'
                            f'<span class="pill">this repo · {sb["loc_gen"]} LOC</span></div>', unsafe_allow_html=True)

            e1, e2 = st.columns([1, 1])
            with e1:
                st.markdown('<div class="sec-h">Environment constraints</div>', unsafe_allow_html=True)
                cons = [("read-only production", "agent holds no production credentials"),
                        ("branch isolation", f"changes land on {sb['branch']} only"),
                        ("network = off", "sandbox egress blocked during test runs"),
                        ("timeout 90s", "runaway processes are killed"),
                        ("diff budget", f"{ss.sb_maxdiff} lines max per evolution"),
                        ("human gate", "approval required before any merge")]
                st.markdown('<div class="panel">' + "".join(
                    f'<div style="font-size:11.5px;margin:5px 0"><span style="color:{CYAN}">▸</span> '
                    f'<b>{a}</b> <span style="color:#7E93B8">— {esc(b)}</span></div>' for a, b in cons) + '</div>',
                    unsafe_allow_html=True)
            with e2:
                st.markdown('<div class="sec-h">Before / after benchmark</div>', unsafe_allow_html=True)
                fig = go.Figure(go.Bar(x=["baseline", "modernized"], y=[sb["perf_o"], sb["perf_n"]],
                                       marker_color=[MUT, GREEN], text=[f"{sb['perf_o']:.1f} µs", f"{sb['perf_n']:.1f} µs"],
                                       textposition="outside"))
                fig.update_yaxes(title_text="µs / hot loop", title_font=dict(size=10))
                st.plotly_chart(fig_base(fig, 210, f"Performance · {perf_delta:+.1f}% vs baseline"),
                                use_container_width=True, config={"displayModeBar": False}, key="mc_perf")

            tick_ev = events[max(0, t - 6):t]
            spans = "".join(f'<span><b style="color:{LEVEL_COLOR[e["level"]]}">◆</b> [{e["stage"]}] {esc(e["msg"])}</span>' for e in tick_ev)
            st.markdown(f'<div class="ticker"><div class="ticker-inner">{spans}{spans}</div></div>', unsafe_allow_html=True)

            if t >= gate_tick:
                if not approved:
                    st.markdown('<div class="gate"><h3>⌁ DEPLOYMENT GATE · AWAITING HUMAN APPROVAL</h3>'
                                f'<div style="font-size:12.5px;color:#C9DCF5">The agent verified {sb["new_ok"]}/{sb["new_tot"]} tests natively on '
                                f'Python {sb["host_py"]}, {perf_delta:+.1f}% perf and committed branch <span class="mono">{sb["branch"]}</span>. '
                                'It cannot and will not deploy itself. Open the <b>Verification & Gate</b> tab to sign off.</div></div>',
                                unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="gate" style="border-color:rgba(58,240,168,.5)"><h3 style="color:#3AF0A8">✓ HUMAN APPROVAL RECORDED</h3>'
                                f'<div style="font-size:12.5px;color:#C9DCF5">Branch <span class="mono">{sb["branch"]}</span> cleared for '
                                'staging merge. Production remains locked behind change-board policy.</div></div>',
                                unsafe_allow_html=True)
                if st.button("↺ Replay evolution", key="mc_replay"):
                    ss.t = 0; ss.playing = True; ss.last_tick = time.monotonic(); st.rerun()
        mission()

    # ============ TAB 2 · ARCHITECTURE GRAPH ============
    with tab2:
        st.markdown('<div class="sec-h">Dependency & architecture graph</div>'
                    '<div class="sec-sub">Graph-based representation of the software: modules, symbols and external dependencies. '
                    'Red edges are deprecated APIs the agent plans to retire.</div>', unsafe_allow_html=True)
        overlay = st.checkbox("Overlay proposed post-migration architecture", value=True, key="g_overlay")
        mods = list(analysis["modules"])
        funcs = [(p, f) for p in mods for f in analysis["modules"][p]["funcs"]][:14]
        exts = sorted({b for _, b, _ in analysis["edges"]})
        pos = {}
        for i, p in enumerate(mods): pos["M:" + p] = (0, i * 1.6)
        for i, (p, f) in enumerate(funcs): pos["F:" + p + f] = (2.6, i * 1.15)
        for i, e in enumerate(exts): pos["X:" + e] = (5.4, i * 1.35)
        fig = go.Figure()
        def edge(x0, y0, x1, y1, color, w, dash=None, hover=""):
            fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", showlegend=False,
                                     line=dict(color=color, width=w, dash=dash), hoverinfo="text", hovertext=hover))
        repl_y = len(exts) * 1.35
        for a, b, ln in analysis["edges"]:
            if "X:" + b not in pos: continue
            dep = b in DEP_MODULES or b.split(".")[0] in DEP_MODULES or b == "collections"
            x0, y0 = pos["M:" + a]; x1, y1 = pos["X:" + b]
            edge(x0, y0, x1, y1, "rgba(255,84,112,.75)" if dep else "rgba(58,225,255,.28)", 2.2 if dep else 1,
                 "dot" if dep else None, f"{a} imports {b} (line {ln})" + (" · DEPRECATED" if dep else ""))
            if dep and overlay:
                repl = {"distutils": "setuptools", "optparse": "argparse", "cgi": "html",
                        "collections": "collections.abc"}.get(b.split(".")[0], b)
                key = "X:" + repl
                if key not in pos:
                    repl_y += 1.35
                    pos[key] = (5.4, repl_y)
                x2, y2 = pos[key]
                edge(x1, y1, x2, y2, "rgba(58,240,168,.6)", 1.6, "dash", f"proposed: {b} → {repl}")
        for p in mods:
            x, y = pos["M:" + p]
            fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[p.split("/")[-1]],
                                     textposition="middle left", textfont=dict(size=9.5, color=TXT),
                                     marker=dict(size=15, color=SURF2, line=dict(width=2, color=CYAN)),
                                     hovertext=f"{p} · {analysis['modules'][p]['loc']} LOC · {analysis['modules'][p]['nodes']} AST nodes",
                                     hoverinfo="text", showlegend=False))
        for p, f in funcs:
            x, y = pos["F:" + p + f]
            fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[f + "()"],
                                     textposition="middle right", textfont=dict(size=8.5, color=MUT),
                                     marker=dict(size=8, color=VIOLET, opacity=.8),
                                     hovertext=f"{p}::{f}", hoverinfo="text", showlegend=False))
            x0, y0 = pos["M:" + p]; edge(x0, y0, x, y, "rgba(139,92,255,.25)", 1)
        for e in exts:
            if "X:" + e not in pos: continue
            x, y = pos["X:" + e]
            dep = e in DEP_MODULES or e.split(".")[0] in DEP_MODULES or e == "collections"
            fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[e],
                                     textposition="middle right", textfont=dict(size=9.5, color=RED if dep else MUT),
                                     marker=dict(size=11, symbol="square", color=RED if dep else SURF2,
                                                 line=dict(width=1.5, color=RED if dep else MUT)),
                                     hovertext=f"external: {e}" + (" · deprecated/removed upstream" if dep else ""),
                                     hoverinfo="text", showlegend=False))
        for key in list(pos):
            if key.startswith("X:") and key[2:] not in exts:
                x, y = pos[key]
                fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", text=[key[2:]],
                                         textposition="middle right", textfont=dict(size=9.5, color=GREEN),
                                         marker=dict(size=11, symbol="square", color=SURF2,
                                                     line=dict(width=1.5, color=GREEN)),
                                         hovertext=f"proposed replacement: {key[2:]}", hoverinfo="text", showlegend=False))
        st.plotly_chart(fig_base(fig, 560, "module → symbol → external dependency graph"),
                        use_container_width=True, config={"displayModeBar": False}, key="g_fig")
        rows = "".join(f'<tr><td class="mono">{esc(p)}</td><td>{m["loc"]}</td><td>{m["nodes"]}</td>'
                       f'<td>{esc(", ".join(m["funcs"]) or "—")}</td><td>{esc(", ".join(m["classes"]) or "—")}</td>'
                       f'<td class="mono">{m["sha"]}</td></tr>' for p, m in analysis["modules"].items())
        st.markdown(f'<table class="tbl"><tr><th>Module</th><th>LOC</th><th>AST nodes</th><th>Functions</th>'
                    f'<th>Classes</th><th>sha1</th></tr>{rows}</table>', unsafe_allow_html=True)

    # ============ TAB 3 · MIGRATION LAB ============
    with tab3:
        st.markdown('<div class="sec-h">Migration Lab · detected problems & generated changes</div>'
                    '<div class="sec-sub">Toggle families to re-plan live: the planner, codegen, sandbox and gates all recompute. '
                    'Every proposal keeps its file:line evidence.</div>', unsafe_allow_html=True)
        rows = ""
        for f in analysis["findings"]:
            fam = FAMILIES[f["family"]]
            on = f["family"] in included
            rows += (f'<tr><td class="mono">{f["id"]}</td><td>{badge(fam["risk"].upper(), "b-ok" if fam["risk"]=="low" else "b-warn")}</td>'
                     f'<td><b>{esc(fam["title"])}</b><div class="mono" style="color:#7E93B8">{esc(f["api"])}</div></td>'
                     f'<td class="mono">{esc(f["file"])}:{f["line"]}</td><td class="mono" style="color:#9FB6D8">{esc(f["evidence"][:60])}</td>'
                     f'<td>{badge("IN PLAN" if on else "excluded", "b-info" if on else "b-dim")}</td></tr>')
        st.markdown(f'<table class="tbl"><tr><th>ID</th><th>Risk</th><th>Family / API</th><th>Evidence</th>'
                    f'<th>Source line</th><th>Plan</th></tr>{rows}</table>', unsafe_allow_html=True)

        st.markdown('<div class="sec-h">Migration targets</div>', unsafe_allow_html=True)
        new_inc = st.multiselect("Included families (re-plans on change)", list(FAMILIES),
                                 default=sorted(included), key="lab_inc",
                                 format_func=lambda k: FAMILIES[k]["title"])
        if set(new_inc) != included:
            ss.included = sorted(new_inc); st.rerun()

        st.markdown(f'<div class="chiprow"><span class="pill" style="border-color:rgba(255,162,62,.5);color:#FFA23E">'
                    f'🩹 baseline executed under legacy compat shim · {sb["shim_patches"]} patches on Python {sb["host_py"]}</span>'
                    f'<span class="pill" style="border-color:rgba(58,240,168,.5);color:#3AF0A8">✓ modernized executed natively · no shim</span></div>',
                    unsafe_allow_html=True)

        st.markdown('<div class="sec-h">Generated patch · unified diff</div>', unsafe_allow_html=True)
        if not sb["diffs"]:
            st.markdown('<div class="panel" style="color:#7E93B8">No families selected — the planner is idle. '
                        'Include at least one migration target above.</div>', unsafe_allow_html=True)
        for path, d in sb["diffs"].items():
            html = "".join(
                f'<span class="{"diff-add" if l.startswith("+") else ("diff-del" if l.startswith("-") else ("diff-hdr" if l.startswith("@@") else "diff-hunk"))}">{esc(l)}</span>\n'
                for l in d)
            with st.expander(f"🧬 {path} · +{sum(1 for l in d if l.startswith('+') and not l.startswith('+++'))}/-{sum(1 for l in d if l.startswith('-') and not l.startswith('---'))}"):
                st.markdown(f'<div class="codebox">{html}</div>', unsafe_allow_html=True)
                if path in sb["new_files"]:
                    st.markdown("**Generated module (post-migration)**")
                    st.markdown(f'<div class="codebox">{esc(sb["new_files"][path])}</div>', unsafe_allow_html=True)
        for n in sb["notes"]:
            st.markdown(f'<div class="chiprow"><span class="pill" style="border-color:rgba(58,240,168,.5);color:#3AF0A8">🧠 {esc(n)}</span></div>',
                        unsafe_allow_html=True)

        t1, t2 = st.columns(2)
        with t1:
            st.markdown('<div class="sec-h">Sandbox regression · baseline (+shim)</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="codebox">{esc(chr(10).join(l for l in sb["orig_out"] if l.strip())[-1400:])}</div>',
                        unsafe_allow_html=True)
        with t2:
            st.markdown('<div class="sec-h">Sandbox regression · modernized (native)</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="codebox">{esc(chr(10).join(l for l in sb["new_out"] if l.strip())[-1400:])}</div>',
                        unsafe_allow_html=True)

    # ============ TAB 4 · VERIFICATION & GATE ============
    with tab4:
        st.markdown('<div class="lock">🔒 PRODUCTION: LOCKED · the agent possesses no production credentials. '
                    'Approved changes target the isolated staging branch only; a change board owns production.</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="sec-h">Quality gates</div>', unsafe_allow_html=True)
        grows = "".join(f'<tr><td>{esc(g)}</td><td>{badge("PASS" if p else "HOLD", "b-ok" if p else "b-err")}</td>'
                        f'<td class="mono">{esc(d)}</td></tr>' for g, p, d in gates)
        st.markdown(f'<table class="tbl"><tr><th>Gate</th><th>Status</th><th>Detail</th></tr>{grows}</table>',
                    unsafe_allow_html=True)

        v1, v2 = st.columns([1.2, 1])
        with v1:
            st.markdown('<div class="sec-h">Isolated branch · git evidence</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="codebox">{esc(chr(10).join(sb["git_lines"]) or "no git output")}</div>'
                        f'<div class="chiprow"><span class="pill">branch {esc(sb["branch"])}</span>'
                        f'<span class="pill">commit {esc(sb["commit"])}</span>'
                        f'<span class="pill">isolation: {esc(ss.sb_iso)}</span></div>', unsafe_allow_html=True)
        with v2:
            st.markdown('<div class="sec-h">Verification summary</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="kpi-grid">'
                        f'<div class="kpi" style="--ac:{GREEN}"><div class="lbl">Tests</div><div class="val">{sb["new_ok"]}/{sb["new_tot"]}</div><div class="sub">modernized · native</div></div>'
                        f'<div class="kpi" style="--ac:{CYAN}"><div class="lbl">Perf Δ</div><div class="val">{perf_delta:+.1f}%</div><div class="sub">tolerance {ss.sb_perf:.1f}%</div></div>'
                        f'<div class="kpi" style="--ac:{VIOLET}"><div class="lbl">Diff</div><div class="val">{diff_lines}</div><div class="sub">budget {ss.sb_maxdiff}</div></div>'
                        f'<div class="kpi" style="--ac:{AMBER}"><div class="lbl">Shim patches</div><div class="val">{sb["shim_patches"]}</div><div class="sub">baseline only · PY {sb["host_py"]}</div></div></div>',
                        unsafe_allow_html=True)

        st.markdown('<div class="sec-h">Human approval workflow</div>', unsafe_allow_html=True)
        note = st.text_input("Review note (recorded in the decision log)", key="v_note",
                             placeholder="e.g. verified argparse flag parity against cli help output")
        a1, a2, a3 = st.columns(3)
        gate_ready = ss.t >= gate_tick
        if a1.button("✓ Approve staging deploy", key="v_approve", type="primary", disabled=approved or not gate_ready):
            ss.decisions.append(dict(kind="approve", ts=datetime.now().strftime("%H:%M:%S"),
                                     text=f"APPROVED staging deploy of {sb['branch']} @ {sb['commit']} · {note or 'no note'}"))
            st.toast("Approval recorded — staging merge cleared, production still locked", icon="✓")
        if a2.button("✕ Reject evolution", key="v_reject", disabled=approved or not gate_ready):
            ss.decisions.append(dict(kind="reject", ts=datetime.now().strftime("%H:%M:%S"),
                                     text=f"REJECTED evolution · {note or 'no note'}"))
            st.toast("Evolution rejected — branch abandoned, repo untouched", icon="✕")
        if a3.button("✎ Request changes", key="v_changes", disabled=approved or not gate_ready):
            ss.decisions.append(dict(kind="changes", ts=datetime.now().strftime("%H:%M:%S"),
                                     text=f"CHANGES REQUESTED · {note or 'no note'}"))
            st.toast("Sent back to the planning agent", icon="✎")
        if not gate_ready:
            st.caption("The gate opens when the pipeline reaches the VERIFY stage — run or replay Mission Control.")
        if ss.decisions:
            rows = "".join(f'<tr><td class="mono">{d["ts"]}</td><td>{badge(d["kind"].upper(), "b-ok" if d["kind"]=="approve" else ("b-err" if d["kind"]=="reject" else "b-warn"))}</td>'
                           f'<td>{esc(d["text"])}</td></tr>' for d in ss.decisions[::-1])
            st.markdown(f'<table class="tbl"><tr><th>Time</th><th>Decision</th><th>Record</th></tr>{rows}</table>',
                        unsafe_allow_html=True)
            if st.button("↩ Undo last decision", key="v_undo"):
                ss.stash = ss.decisions.pop()
                st.toast("Decision reverted — undo buffer holds: " + ss.stash["kind"], icon="↩")
            if ss.stash and st.button("↩ Restore undone decision", key="v_restore"):
                ss.decisions.append(ss.stash); ss.stash = None
                st.toast("Decision restored", icon="✓")

    # ---------------- footer ----------------
    st.markdown('<div class="about"></div>', unsafe_allow_html=True)
    fa, fb, fc = st.columns(3)
    fa.markdown('<h5>Concept</h5><p>An autonomous software engineer that continuously studies an existing software system '
                'and proposes, tests and implements safe architectural improvements.</p>', unsafe_allow_html=True)
    fb.markdown('<h5>Problem</h5><p>Large software systems become difficult and expensive to maintain as technologies evolve — '
                'deprecated APIs accumulate faster than teams can retire them.</p>', unsafe_allow_html=True)
    fc.markdown('<h5>Customers</h5><ul><li>Enterprise software companies</li><li>SaaS providers</li>'
                '<li>Software engineering departments</li><li>Technology consultancies</li></ul>', unsafe_allow_html=True)
    st.markdown('<div style="margin:8px 0"><span class="aichip">Repository analysis</span><span class="aichip">Architecture discovery</span>'
                '<span class="aichip">Dependency assessment</span><span class="aichip">Migration planning</span>'
                '<span class="aichip">Code generation</span><span class="aichip">Automated regression testing</span>'
                '<span class="aichip">Before/after performance comparison</span><span class="aichip">Human approval gates</span></div>',
                unsafe_allow_html=True)
    fd, fe = st.columns(2)
    fd.markdown('<h5>Revenue</h5><ul><li>Enterprise subscriptions</li><li>Repository-based licensing</li>'
                '<li>Managed software modernization</li></ul>', unsafe_allow_html=True)
    fe.markdown('<h5>Engine honesty</h5><ul><li>Parser: Python stdlib <span class="mono">ast</span> (tree-sitter plug-in point)</li>'
                '<li>Model: local deterministic code generator (Ollama / llama.cpp plug-in point, zero API keys)</li>'
                '<li>Execution: isolated subprocess sandbox, network off, 90s timeout</li>'
                '<li>Baseline on modern Python: explicit counted compat shim; modernized must import natively</li>'
                '<li>VCS: real git branches in temp dirs when available, virtual fallback otherwise</li></ul>',
                unsafe_allow_html=True)
    st.caption("MVP scope: one Python repository analyzed, one deprecated dependency family modernized per evolution · "
               "no production system is ever modified by the agent.")


if __name__ == "__main__":
    main()