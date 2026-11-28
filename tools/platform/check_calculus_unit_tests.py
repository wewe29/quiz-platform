# -*- coding: utf-8 -*-
r"""高数模块化路径的**单测**门禁（2026-11-29 新增）。

为什么要有这道门禁：
    高数走的是**另一套架构**（多文件 core/ + ui/，自带 tools/tests/ 的
    node --test 套件），不归 check_app_behavior 管（后者只装载单文件 app.js）。
    2026-11-22 把高数的 core/ui 单测接进 CI 时，**只接了 CI、没接本地构建链**
    ⇒ 本地 `build_all.py --dist` 全绿，却一条高数模块化的断言都没跑到。
    这与 2026-11-22 那次「本地只跑 1 道门禁、CI 跑 10 道」是**同一类病**：
    检查集合两边不一样 ⇒「本地全绿」是假信号。
    修法：把高数模块化的单测也收敛成一道**门禁**，登记进 gate_manifest.json
    —— CI 与本地构建链都按同一份清单跑。

【覆盖】
    sources/calculus/tools/tests/*.test.js（core / ui / filters 三套）

【失败输出契约】
    每条失败断言一行，以 "- " 开头 —— 反向测试依赖这个前缀来确认
    「门禁确实点名了被撤掉的那条断言」，而不是随便报个错就算数。

【不许静默跳过】
    node 找不到、测试文件缺失、目录不存在 ⇒ 一律判失败。
    「找不到就当通过」是本项目明令禁止的病根。

用法：
    python tools/platform/check_calculus_unit_tests.py
    python tools/platform/check_calculus_unit_tests.py --root <仓库根>   # 反向测试用
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLATFORM = os.path.abspath(os.path.join(HERE, "..", ".."))

# 高数模块化路径的三套单测（相对仓库根）
TEST_FILES = [
    os.path.join("sources", "calculus", "tools", "tests", "core.test.js"),
    os.path.join("sources", "calculus", "tools", "tests", "ui.test.js"),
    os.path.join("sources", "calculus", "tools", "tests", "filters.test.js"),
]


def node_exe():
    """找 node。找不到就报错退出——不许「找不到就当通过」。"""
    for name in ("node", "node.exe"):
        p = shutil.which(name)
        if p:
            return p
    raise SystemExit(
        "[calculus-tests] 找不到 node：这道门禁要跑高数模块化的 node --test 套件。\n"
        "    找不到 node 就判失败，不静默跳过（那等于没有门禁）。")


def rel(path, root):
    try:
        return os.path.relpath(path, root).replace("\\", "/")
    except ValueError:
        return path


def failing_lines(out):
    """从 node --test 输出里挑出失败项，统一成 '- ' 前缀的一行一条。"""
    hits = []
    for line in out.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("✖") or s.startswith("not ok"):
            name = s.lstrip("✖ ").lstrip("not ok ").strip()
            name = name.split(" (")[0]
            hits.append(name)
    return hits


def main():
    ap = argparse.ArgumentParser(description="高数模块化路径的单测门禁")
    ap.add_argument("--root", default=PLATFORM, help="仓库根目录（默认：平台仓自身）")
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    node = node_exe()
    bad = 0
    for relpath in TEST_FILES:
        path = os.path.join(root, relpath)
        if not os.path.isfile(path):
            print("[FAIL] 缺测试文件：%s" % relpath)
            bad += 1
            continue
        p = subprocess.run([node, "--test", path], cwd=root,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = p.stdout.decode("utf-8", "replace")
        if p.returncode == 0:
            summary = [l.strip() for l in out.splitlines() if l.strip().startswith("ℹ pass")]
            print("[OK ] %s —— %s" % (relpath, summary[0] if summary else "通过"))
        else:
            bad += 1
            print("[FAIL] %s —— 单测不通过：" % relpath)
            hits = failing_lines(out)
            if not hits:
                # 解析不到失败项也必须报红（不许「没看懂就当过了」）
                print("       - 单测失败了，但输出里解析不到失败项（最后几行如下）")
                for l in out.splitlines()[-8:]:
                    print("       " + l)
            else:
                for h in hits:
                    print("       - " + h)
    if bad:
        raise SystemExit("[calculus-tests] %d 套高数模块化单测未通过。" % bad)
    print("[OK ] 高数模块化单测：%d 套全部通过" % len(TEST_FILES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
