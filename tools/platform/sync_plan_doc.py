# -*- coding: utf-8 -*-
r"""把《应用化实施方案与迭代计划.md》同步到线代正本那份（三份必须逐字节相同）。

为什么要有这个脚本（2026-11-29 实测）：
    这份方案文档有**三份**：平台仓 docs/（正本）、线代正本、发布仓。
    以前靠手工复制，2026-11-29 改了一个数字（dist 体积 8.17 → 8.18 MB）
    就只改了正本，另两份还停在旧数字 ⇒ 对外文档自相矛盾。
    而且这三个文件里的数字**会被 check_plan_doc.py 门禁盯**，
    三份不一致时门禁的判据本身就不成立（它按正本核对）。

    本脚本只做一件事：把正本**按字节**复制到线代正本那份，并回读校验。
    发布仓那份由线代正本的 tools/sync_to_publish.py 从**同一个正本**复制
    （它自己也会做 CRLF → LF 归一），所以三份最终一致。

用法：
    python tools/platform/sync_plan_doc.py            # 同步 + 回读校验
    python tools/platform/sync_plan_doc.py --check    # 只校验不写
"""
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLATFORM = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(PLATFORM, "docs", "应用化实施方案与迭代计划.md")
DST = r"D:\workspace\5-docs\线性代数复习资料\应用化实施方案与迭代计划.md"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    check_only = "--check" in sys.argv
    if not os.path.isfile(SRC):
        print("[FAIL] 正本不存在：%s" % SRC)
        return 2
    if not check_only:
        shutil.copyfile(SRC, DST)
    if not os.path.isfile(DST):
        print("[FAIL] 目标不存在：%s" % DST)
        return 2
    a, b = sha256(SRC), sha256(DST)
    if a != b:
        print("[FAIL] 两份方案文档不一致：正本 %s / 线代正本 %s" % (a, b))
        return 1
    print("[OK ] 线代正本的方案文档与平台仓正本逐字节一致（%s，%d 字节）"
          % (a, os.path.getsize(SRC)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
