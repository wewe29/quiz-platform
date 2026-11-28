# -*- coding: utf-8 -*-
r"""反向测试：check_calculus_unit_tests 这道门禁自己有没有牙齿（2026-11-29）。

规则（项目纪律）：**每加一道门禁必须配反向测试——造错必须报错**。
这道门禁跑的是高数模块化的 node --test 套件，万一它「怎么都过」，
那它就不是门禁而是摆设。

做法：把 sources/calculus/ 拷到临时目录，注入「还原缺陷」的改动，
再跑门禁——必须报错；另外未改动的副本必须通过（证明不是见谁报谁）。

【注入的两处】
    ① core/session.js 的 facetCounts 去掉筛选条件 ⇒ 计数退回**全库题量**
       （2026-11-29 实测的原始缺陷：面板上「当前筛选 42 题」与「基础 70」并存）。
    ② ui/filters.js 的 build() 不再重算计数 ⇒ 数字不再跟着筛选走。
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLATFORM = os.path.abspath(os.path.join(HERE, "..", ".."))
GATE = os.path.join(HERE, "check_calculus_unit_tests.py")

# (用例名, 相对路径, 锚点字节, 替换成什么, 报错里必须出现的关键字)
MUTATIONS = [
    ("分面计数退回全库题量（筛选面板又开始说谎）",
     os.path.join("sources", "calculus", "tools", "assets", "js", "core", "session.js"),
     b"      if (!passes(q, f, dim)) return;\n", b"",
     "勾了「多选」后难度计数只算多选那几题"),
    ("筛选变了不重算计数（括号里的数不再跟着筛选走）",
     os.path.join("sources", "calculus", "tools", "assets", "js", "ui", "filters.js"),
     b"  function build() {\n    var filter = session.raw.filter;\n    recount();",
     b"  function build() {\n    var filter = session.raw.filter;\n",
     "面板上渲染出来的难度 chip 之和"),
]

failures = []
passed = 0


def check(name, cond, detail=""):
    global passed
    if cond:
        passed += 1
        print("  PASS  " + name)
    else:
        failures.append(name + ("：" + detail if detail else ""))
        print("  FAIL  " + name + ("：" + detail if detail else ""))


def stage(root, name):
    """把 sources/calculus 拷到临时目录的一个副本（返回副本根）。"""
    dst = os.path.join(root, name)
    shutil.copytree(os.path.join(PLATFORM, "sources", "calculus"),
                    os.path.join(dst, "sources", "calculus"))
    return dst


def run_gate(root):
    p = subprocess.run([sys.executable, GATE, "--root", root],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def main():
    if not os.path.isfile(GATE):
        print("[FAIL] 门禁脚本不存在：%s" % GATE)
        return 1
    root = tempfile.mkdtemp(prefix="calculus-tests-", dir=os.environ.get("QUIZ_TMPDIR") or None)
    try:
        # 0) 正样本：未改动的副本必须通过（门禁不能见谁报谁）
        print("· 未改动的高数模块化代码应当通过")
        clean = stage(root, "clean")
        rc, out = run_gate(clean)
        check("未改动的代码通过门禁（门禁不误报）", rc == 0,
              out.strip().splitlines()[-1] if out.strip() else "")

        # 1) 反向样本：逐个撤掉修复，门禁必须报错，且**点名**那条断言
        for i, (name, relpath, needle, repl, keyword) in enumerate(MUTATIONS):
            print("· 注入缺陷：" + name)
            dst = stage(root, "mut%d" % i)
            target = os.path.join(dst, relpath)
            if not os.path.isfile(target):
                check("注入缺陷的文件存在", False, target)
                continue
            b = open(target, "rb").read()
            if b.count(needle) != 1:
                check("注入缺陷的锚点存在（源码改了名字就要同步改这里）", False,
                      "锚点命中 %d 次：%r" % (b.count(needle), needle[:60]))
                continue
            with open(target, "wb") as f:
                f.write(b.replace(needle, repl, 1))
            rc, out = run_gate(dst)
            check("门禁对注入的缺陷报错：" + name, rc != 0,
                  "门禁居然通过了：%s" % out.strip().splitlines()[-1] if out.strip() else "")
            if rc != 0:
                hit = [l for l in out.splitlines() if l.strip().startswith("- ")]
                check("报错里点名了被撤掉的那条断言：" + name, len(hit) > 0,
                      "报错里没有任何断言明细")
                check("报错里点名的是**对的那条**断言：" + name,
                      any(keyword in l for l in hit),
                      "报错明细里找不到关键字 %r" % keyword)

        # 2) 反向样本：测试文件缺失时必须报错而不是「通过」
        print("· 测试文件缺失时必须报错")
        broken = stage(root, "broken")
        os.remove(os.path.join(broken, "sources", "calculus", "tools", "tests",
                               "filters.test.js"))
        rc, out = run_gate(broken)
        check("门禁对缺失的测试文件报错", rc != 0,
              "门禁居然通过了：%s" % out.strip().splitlines()[-1] if out.strip() else "")
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print("")
    if failures:
        print("[FAIL] %d 项不通过（共 %d 项）：" % (len(failures), passed + len(failures)))
        for f in failures:
            print("  - " + f)
        return 1
    print("[OK ] %d 项全部通过（门禁有牙齿：撤掉修复必报错）" % passed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
