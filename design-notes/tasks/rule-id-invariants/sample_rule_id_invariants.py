# -*- coding: utf-8 -*-
"""규칙 ID 불변식 샘플 (읽기 전용). 사용: python3 rule_id_invariants.py <저장소 루트>

I1 한 ID는 한 곳에서만 정의된다
I2 한 접두어(CS·GL…)는 한 단계 문서에만 정의된다
I3 정의된 번호에 빈 번호가 없다
I4 정의된 ID는 같은 문서의 체크리스트에 나온다(범위 표기 포함)
I5 공개 문서가 부르는 ID는 모두 정의돼 있다
I6 README 단계 표의 접두어 = 정의된 접두어
"""
import glob, os, re, sys
from collections import defaultdict

ROOT = sys.argv[1]
ID = r"(?<![A-Za-z])([A-Z]{2})-(\d{2})(?!\d)"
DEF_HEAD = re.compile(r"^### " + ID)
DEF_ROW = re.compile(r"^\|\s*" + ID + r"\s*\|")
# CS-01~05 · CS-01~CS-05 · CS-01~ (열린 범위)
RANGE = re.compile(ID + r"\s*~\s*(?:([A-Z]{2})-)?(\d{2})?")

def ids_in(text, known_max):
    """본문에서 부르는 ID 집합. 범위는 펼친다."""
    out = set()
    for m in RANGE.finditer(text):
        p, a = m.group(1), int(m.group(2))
        b = m.group(4)
        b = int(b) if b else known_max.get(p, a)  # 열린 범위는 끝까지
        out |= {f"{p}-{n:02d}" for n in range(a, b + 1)}
    for m in re.finditer(ID, text):
        out.add(f"{m.group(1)}-{m.group(2)}")
    return out

rules = sorted(glob.glob(os.path.join(ROOT, "rules", "*.md")))
defs = defaultdict(list)          # ID -> [파일]
prefix_files = defaultdict(set)   # 접두어 -> {파일}
for f in rules:
    for line in open(f, encoding="utf-8"):
        m = DEF_HEAD.match(line) or DEF_ROW.match(line)
        if m:
            i = f"{m.group(1)}-{m.group(2)}"
            defs[i].append(os.path.basename(f))
            prefix_files[m.group(1)].add(os.path.basename(f))
known_max = defaultdict(int)
for i in defs:
    p, n = i.split("-"); known_max[p] = max(known_max[p], int(n))

fails = defaultdict(list)
# I1
for i, fs in defs.items():
    if len(fs) > 1: fails["I1"].append(f"{i}: {fs}")
# I2
for p, fs in prefix_files.items():
    if len(fs) > 1: fails["I2"].append(f"{p}: {sorted(fs)}")
# I3
for p, mx in known_max.items():
    have = {int(i.split('-')[1]) for i in defs if i.startswith(p + "-")}
    gap = sorted(set(range(1, mx + 1)) - have)
    if gap: fails["I3"].append(f"{p}: 빈 번호 {gap}")
# I4
for f in rules:
    text = open(f, encoding="utf-8").read()
    mine = {i for i, fs in defs.items() if os.path.basename(f) in fs}
    if not mine: continue
    checklist = "\n".join(l for l in text.splitlines() if l.lstrip().startswith("- [ ]"))
    missing = sorted(mine - ids_in(checklist, known_max))
    if missing: fails["I4"].append(f"{os.path.basename(f)}: 체크리스트에 없음 {missing}")
# I5
public = rules + glob.glob(os.path.join(ROOT, "docs", "**", "*.md"), recursive=True) \
    + glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md")) \
    + glob.glob(os.path.join(ROOT, "*.md"))
for f in public:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        for i in sorted(ids_in(line, known_max)):
            if i.split("-")[0] in prefix_files and i not in defs:
                fails["I5"].append(f"{os.path.relpath(f, ROOT)}:{n} {i}")
# I6
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
table_prefixes = set(re.findall(r"^\|\s*\d+\s*\|\s*`([A-Z]{2})`", readme, re.M))
if table_prefixes != set(prefix_files):
    fails["I6"].append(f"README 표에만 {sorted(table_prefixes - set(prefix_files))}, 규칙에만 {sorted(set(prefix_files) - table_prefixes)}")

names = {"I1": "ID 정의 하나", "I2": "접두어 문서 하나", "I3": "빈 번호 없음",
         "I4": "체크리스트에 있음", "I5": "부르는 ID가 정의됨", "I6": "README 단계 표"}
print(f"정의된 ID {len(defs)}개, 접두어 {len(prefix_files)}개")
for k in names:
    v = fails.get(k, [])
    print(f"[{'통과' if not v else '실패'}] {k} {names[k]}" + ("" if not v else f" — {len(v)}건"))
    for x in v[:12]: print("    " + x)
    if len(v) > 12: print(f"    … 외 {len(v) - 12}건")
sys.exit(1 if fails else 0)
