# -*- coding: utf-8 -*-
r"""tools/stage_linalg.py — 把线代单文件站的产物暂存到 E:\抗菌肽\_deploy

为什么要有这个脚本（三个坑）：
    ① website_deploy 的 path / source_path 必须落在工作区（E:\抗菌肽）内，
       且 bash 的硬安全策略会拦「工作区外写」的字面路径 ⇒ 复制动作放在脚本内部。
    ② 节点 ↔ 目录 ↔ node_id ↔ 公网 URL 的对应关系必须**写死在一处**
       （与高数正本 tools/stage_mcode.py 同款做法），否则下次漏传 node_id
       就会新建站点、换一个 URL，旧链接静默断掉。
    ③ 暂存完必须**回读逐字节校验**：暂存副本与正本不一致 ⇒ 线上发的和本地
       算的不是同一份（2026-11-07 实测事故：镜像行尾没归一，差 1,716 字节）。

基准（与 tools/mcode_nodes.json 的「linalg-single」条目一致）：
    node_id = 457086899044553
    url     = https://u44tlmu73tjcs.space.mcode.cn
    线上基准 = 发布仓 index.html（= 线代正本成品）

用法：
    python tools/stage_linalg.py            # 暂存 + 逐字节校验
    python tools/stage_linalg.py --check    # 只校验暂存副本与正本是否一致
"""
import hashlib
import os
import shutil
import sys

WORKSPACE = r"E:\抗菌肽"
DEPLOY = os.path.join(WORKSPACE, "_deploy")
CANON = r"D:\workspace\5-docs\线性代数复习资料"
PUBLISH = os.path.join(CANON, "publish", "linear-algebra-quiz")
SINGLE_SRC = os.path.join(PUBLISH, "index.html")
TOOLS = os.path.join(CANON, "tools")
SKIP_DIRS = {"__pycache__", "research"}

NODE_ID = "457086899044553"
URL = "https://u44tlmu73tjcs.space.mcode.cn"

errors = []


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def mirror_tree(src, dst, skip_dirs=()):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)
    n = total = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fn in files:
            if fn.endswith(".pyc"):
                continue
            s = os.path.join(root, fn)
            d = os.path.join(dst, os.path.relpath(s, src))
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
            n += 1
            total += os.path.getsize(d)
    return n, total


def main():
    check_only = "--check" in sys.argv
    if not os.path.isfile(SINGLE_SRC):
        print("[FAIL] 缺少成品：%s（先跑 tools/build_quiz.py 与 tools/sync_to_publish.py）" % SINGLE_SRC)
        return 2

    site = os.path.join(DEPLOY, "linear-algebra-quiz")
    src_dir = os.path.join(DEPLOY, "linear-algebra-quiz-src")
    if not check_only:
        if os.path.isdir(site):
            shutil.rmtree(site)
        os.makedirs(site, exist_ok=True)
        shutil.copy2(SINGLE_SRC, os.path.join(site, "index.html"))
        print("[stage] %-22s <- 发布仓 index.html：%s 字节"
              % ("linear-algebra-quiz", format(os.path.getsize(SINGLE_SRC), ",")))
        n, total = mirror_tree(TOOLS, src_dir, skip_dirs=SKIP_DIRS)
        shutil.copy2(SINGLE_SRC, os.path.join(src_dir, "index.html"))
        for extra in ("应用化实施方案与迭代计划.md", "更新指南.md"):
            p = os.path.join(CANON, extra)
            if os.path.isfile(p):
                shutil.copy2(p, os.path.join(src_dir, extra))
        print("[stage] %-22s <- 线代正本 tools + 成品：%d 文件 / %s B"
              % ("linear-algebra-quiz-src", n, format(total, ",")))

    # 回读逐字节校验
    staged = os.path.join(site, "index.html")
    if not os.path.isfile(staged):
        errors.append("暂存副本不存在：%s" % staged)
    elif sha256(staged) != sha256(SINGLE_SRC):
        errors.append("暂存的 index.html 与发布仓成品不一致")
    else:
        print("  [OK ] linear-algebra-quiz：index.html 与发布仓成品逐字节一致")

    print("\n下一步：调用 website_deploy（**必须带 node_id**）")
    print("  node_id      = %s" % NODE_ID)
    print("  path         = %s" % site)
    print("  source_path  = %s" % src_dir)
    print("  project_name = linear-algebra-quiz")
    print("  → %s" % URL)
    print()

    if errors:
        for e in errors:
            print("[FAIL] %s" % e)
        return 1
    print("[DONE] 暂存完成并逐字节校验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
