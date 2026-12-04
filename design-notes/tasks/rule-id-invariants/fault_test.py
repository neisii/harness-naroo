# -*- coding: utf-8 -*-
"""release_check 10번(check_rule_ids)을 일부러 깨 보는 시험. 읽기 전용: 저장소는 고치지 않는다.
결함은 이 스크립트가 직접 만든 임시 폴더의 사본에만 넣고, 끝나면 그 임시 폴더만 지운다.
사용: python3 -I design-notes/tasks/rule-id-invariants/fault_test.py <저장소 루트>"""
import glob, importlib.util, os, shutil, sys, tempfile

SRC = os.path.abspath(sys.argv[1])
BASE = tempfile.mkdtemp(prefix='rule-id-fault-')   # 이 스크립트가 만든 폴더만 지운다
WORK = os.path.join(BASE, 'repo')


def fresh():
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    shutil.copytree(SRC, WORK, ignore=shutil.ignore_patterns('.git', '__pycache__'))


def f(pat):
    return glob.glob(os.path.join(WORK, pat))[0]


def edit(pat, old, new):
    p = f(pat)
    s = open(p, encoding='utf-8').read()
    assert old in s, (pat, old)
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))


def append(pat, text):
    with open(f(pat), 'a', encoding='utf-8') as fh:
        fh.write(text)


def prepend(pat, text):
    p = f(pat)
    s = open(p, encoding='utf-8').read()
    open(p, 'w', encoding='utf-8').write(text + s)


def wrap_line(pat, start):
    """start로 시작하는 줄 하나만 여러 줄 HTML 주석으로 감싼다."""
    p = f(pat)
    lines = open(p, encoding='utf-8').read().split('\n')
    i = [k for k, l in enumerate(lines) if l.startswith(start)][0]
    lines[i:i + 1] = ['<!--', lines[i], '-->']
    open(p, 'w', encoding='utf-8').write('\n'.join(lines))


def run():
    spec = importlib.util.spec_from_file_location('rc', os.path.join(WORK, 'design-notes', 'tools', 'release_check.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.check_rule_ids()


R = 'rules/'
R8, R10, R5, R11, R00 = R + '*_8단계*.md', R + '*10단계*.md', R + '*5단계*.md', R + '*11단계*.md', R + '*00-*.md'
DEL_AR04 = lambda: edit(R8, '- [ ] AR-04', '- 지운 줄')
DEL_TS09 = lambda: edit(R10, '- [ ] TS-09', '- 지운 줄')

# (이름, 결함, 통과해야 하나, 실패라면 나와야 할 꼬리표)
cases = [
    ('기준: 손대지 않음', None, True, None),
    # I1~I3
    ('I1 같은 문서에서 CS-01을 두 번 정의', lambda: append(R11, '\n### CS-01 · 중복\n'), False, 'I1'),
    ('I2 CS 규칙을 12단계 문서에 정의', lambda: append(R + '*12단계*.md', '\n### CS-12 · 엉뚱한 곳\n'), False, 'I2'),
    ('I3 TS-05 정의 제목을 지움(빈 번호)', lambda: edit(R10, '### TS-05', '### 지운-제목'), False, 'I3'),
    ('정의 없음: rules/ 문서를 모두 지움', lambda: [os.remove(x) for x in glob.glob(os.path.join(WORK, R, '*.md'))], False, 'rules/에서'),
    ('코드 블록 안의 ### CS-05는 정의가 아님', lambda: append(R11, '\n```\n### CS-05 · 예시\n```\n'), True, None),
    # I4 체크리스트
    ('I4 AR-04 체크리스트 줄을 지움', DEL_AR04, False, 'I4'),
    ('I4 체크리스트 절 밖 본문의 - [ ] AR-04 줄은 인정하지 않음',
     lambda: (DEL_AR04(), edit(R8, '### AR-04', '- [ ] AR-04 본문에 쓴 줄\n\n### AR-04')), False, 'I4'),
    ('I4 코드 블록 안의 - [ ] AR-04 줄은 인정하지 않음',
     lambda: (DEL_AR04(), edit(R8, '- [ ] AR-03', '```\n- [ ] AR-04 예시\n```\n- [ ] AR-03')), False, 'I4'),
    ('I4 열린 범위 AR-03~는 체크리스트에서 펼치지 않음',
     lambda: (DEL_AR04(), edit(R8, '- [ ] AR-03', '- [ ] AR-03~')), False, 'I4'),
    ('I4 띄어 쓴 TS-08 ~ 09는 범위가 아님', lambda: (DEL_TS09(), edit(R10, '- [ ] TS-08', '- [ ] TS-08 ~ 09')), False, 'I4'),
    ('I4 거꾸로 적은 범위 TS-09~08', lambda: (DEL_TS09(), edit(R10, '- [ ] TS-08', '- [ ] TS-09~08')), False, 'I4'),
    ('I4 다른 문서의 ID를 예외로 적음',
     lambda: edit(R5, '<!-- 체크리스트 제외: CM-10', '<!-- 체크리스트 제외: CS-05 — 시험 -->\n<!-- 체크리스트 제외: CM-10'), False, 'I4'),
    ('I4 예외 주석을 지움(CM-10)', lambda: edit(R5, '<!-- 체크리스트 제외: CM-10', '<!-- 지운 예외: CM-10'), False, 'I4'),
    ('I4 이유 없는 예외 주석', lambda: edit(R5, '<!-- 체크리스트 제외: CM-10 —', '<!-- 체크리스트 제외: CM-10 -->\n<!-- 옛 이유:'), False, 'I4'),
    ('I4 이유가 빈 예외 주석(— -->)', lambda: edit(R5, '<!-- 체크리스트 제외: CM-10 —', '<!-- 체크리스트 제외: CM-10 — -->\n<!-- 옛 이유:'), False, 'I4'),
    ('I4 이유가 빈 예외 주석(—-->)', lambda: edit(R5, '<!-- 체크리스트 제외: CM-10 —', '<!-- 체크리스트 제외: CM-10 —-->\n<!-- 옛 이유:'), False, 'I4'),
    ('I4 여러 줄 HTML 주석으로 막아 둔 - [ ] AR-04 줄은 인정하지 않음',
     lambda: wrap_line(R8, '- [ ] AR-04'), False, 'I4체크리스트에 없음'),
    ('I4 ~~~ 코드 블록 안의 - [ ] AR-04 줄은 인정하지 않음',
     lambda: (DEL_AR04(), edit(R8, '- [ ] AR-03', '~~~\n- [ ] AR-04 예시\n~~~\n- [ ] AR-03')), False, 'I4'),
    ('I4 H1 제목 뒤의 - [ ] AR-04 줄은 인정하지 않음', lambda: (DEL_AR04(), append(R8, '\n# 부록\n\n- [ ] AR-04 부록에 쓴 줄\n')), False, 'I4'),
    ('I4 두 번째 "## 체크리스트(옛 판)" 절은 인정하지 않음',
     lambda: (DEL_AR04(), append(R8, '\n## 체크리스트(옛 판)\n\n- [ ] AR-04 옛 줄\n')), False, 'I4'),
    ('I4 체크리스트 절 밖(문서 맨 앞)의 예외 주석', lambda: prepend(R8, '<!-- 체크리스트 제외: AR-04 — 시험 -->\n'), False, 'I4'),
    ('I4 체크리스트에 이미 있는 ID를 예외로 또 적음',
     lambda: edit(R5, '<!-- 체크리스트 제외: CM-10', '<!-- 체크리스트 제외: CM-01 — 시험 -->\n<!-- 체크리스트 제외: CM-10'), False, 'I4'),
    ('I4 정의가 없는 00 요약 문서의 예외 주석', lambda: append(R00, '\n<!-- 체크리스트 제외: CS-05 — 시험 -->\n'), False, 'I4'),
    # I5
    ('I5 docs에서 정의되지 않은 GL-99를 부름', lambda: append('docs/오케스트레이션-구성.md', '\n규칙 GL-99를 따른다.\n'), False, 'I5'),
    ('I5 루트 README에서 GL-99를 부름', lambda: append('README.md', '\n규칙 GL-99.\n'), False, 'I5'),
    ('I5 SKILL.md에서 GL-99를 부름', lambda: append('skills/dlc-gate/SKILL.md', '\n규칙 GL-99.\n'), False, 'I5'),
    ('I5 범위를 펼치면 없는 ID: CS-05~20', lambda: append('docs/오케스트레이션-구성.md', '\n규칙 CS-05~20.\n'), False, 'I5'),
    ('I5 접두어가 다른 범위 CS-01~GL-05', lambda: append('docs/오케스트레이션-구성.md', '\n규칙 CS-01~GL-05.\n'), False, 'I5'),
    ('I5 문서의 열린 범위 CS-01~는 통과', lambda: append('docs/오케스트레이션-구성.md', '\n규칙 CS-01~.\n'), True, None),
    # I6
    ('I6 README 단계 표 접두어를 바꿈', lambda: edit('README.md', '| `CC` |', '| `XX` |'), False, 'I6'),
    # 범위 읽기(통과해야 함)
    ('범위 읽기: TS-08·09', lambda: (DEL_TS09(), edit(R10, '- [ ] TS-08', '- [ ] TS-08·09')), True, None),
    ('범위 읽기: AR-03~04', lambda: (DEL_AR04(), edit(R8, '- [ ] AR-03', '- [ ] AR-03~04')), True, None),
    ('범위 읽기: AR-03~AR-04', lambda: (DEL_AR04(), edit(R8, '- [ ] AR-03', '- [ ] AR-03~AR-04')), True, None),
]

ok_all = True
try:
    for name, fault, want_ok, want_tag in cases:
        fresh()
        if fault:
            fault()
        ok, lines = run()
        hit = want_tag is None or any(l.startswith(want_tag[:2]) and want_tag[2:] in l for l in lines)
        good = (ok == want_ok) and hit
        ok_all &= good
        print('[%s] %s → %s' % ('맞음' if good else '틀림', name, '통과' if ok else '실패'))
        if not ok:
            for l in lines[:2]:
                print('      ' + l)
finally:
    shutil.rmtree(BASE, ignore_errors=True)
print('\n%d건 전부 기대대로' % len(cases) if ok_all else '\n기대와 다른 결과 있음')
sys.exit(0 if ok_all else 1)
