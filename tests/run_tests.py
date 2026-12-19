import os
import subprocess
import sys


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STUCH = os.path.join(ROOT, "stuch.py")


def read(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def run(script, cwd):
    proc = subprocess.run(
        [sys.executable, STUCH, script],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=180,
    )
    return proc.stdout, proc.stderr, proc.returncode


def check(script, folder, base):
    name = os.path.basename(base)
    out_stdout, out_stderr, code = run(script, folder)
    expect_out = read(base + ".out")
    expect_err = read(base + ".err")
    expect_code = read(base + ".code")
    expect_code = int(expect_code.strip()) if expect_code else 0

    problems = []
    if expect_out is not None and out_stdout.replace("\r\n", "\n") != expect_out.replace("\r\n", "\n"):
        problems.append(f"stdout mismatch:\n--- got ---\n{out_stdout}--- want ---\n{expect_out}")
    haystack = out_stdout + out_stderr
    if expect_err is not None and expect_err.strip() not in haystack:
        problems.append(f"output missing {expect_err.strip()!r}:\n{haystack}")
    if code != expect_code:
        problems.append(f"exit code {code}, want {expect_code}\n{out_stderr}")
    return name, problems


def main():
    cases = []
    for item in sorted(os.listdir(HERE)):
        if item.endswith(".shk") and not item.startswith("_"):
            cases.append((os.path.join(HERE, item), HERE, os.path.join(HERE, item[:-4])))
    cases.append((os.path.join(ROOT, "test.shk"), ROOT, os.path.join(HERE, "test_shk")))
    cases.append((os.path.join(ROOT, "fibotest.shk"), ROOT, os.path.join(HERE, "fibotest_shk")))

    failed = 0
    for script, folder, base in cases:
        name, problems = check(script, folder, base)
        if problems:
            failed += 1
            print(f"FAIL {name}")
            for line in problems:
                print("  " + line.replace("\n", "\n  "))
        else:
            print(f"ok   {name}")

    examples = os.path.join(ROOT, "examples")
    for item in sorted(os.listdir(examples)):
        if not item.endswith(".shk") or item.startswith("_"):
            continue
        stdout, stderr, code = run(item, examples)
        if code != 0:
            failed += 1
            print(f"FAIL examples/{item} (exit {code})\n{stderr}")
        else:
            print(f"ok   examples/{item}")

    print(f"\n{len(cases)} 用例 + examples 全跑完，失败 {failed} 个")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
