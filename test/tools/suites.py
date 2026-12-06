"""화면·기능별 브라우저 시험을 실행하고 결과를 집계한다."""
import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_paths import QA_DIR, run_log

GROUPS = {
    '할 일(처음부터 끝까지)': ['qa_flow'],
    '디자인 자동 검사': ['qa_design', 'qa_b67'],
    '지도·흐름선·항내 추정': ['qa_realshape', 'qa_full', 'qa_sim', 'qa_stage1', 'qa_stage2', 'qa_stage4', 'qa_stage5',
                          'qa_h11', 'qa_nest', 'qa_levelbadge', 'qa_tidal', 'qa_b56', 'qa_prov', 'qa_zoomsweep',
                          'qa_near', 'qa_precalc', 'qa_trap'],
    '조석·물때': ['qa_tidechip', 'qa_newapi'],
    '위 카드(M3)': ['qa_b40', 'qa_b42', 'qa_b46', 'qa_more'],
    '상태창·그래프 시트(F28·M8)·움직임': ['qa_b41', 'qa_b49', 'qa_b52', 'qa_b54', 'qa_b55'],
    '추천(P4·P6)': ['qa_rec', 'qa_island', 'qa_b43', 'qa_b44', 'qa_ui', 'qa_card', 'qa_pinplace'],
    '기록·계획·알림·안전': ['qa_log', 'qa_plan', 'qa_alert', 'qa_b63', 'qa_cal'],
    '날씨·수온': ['qa_wx', 'qa_b48', 'qa_wt'],
    '설정·백업·웹판·화면 모드': ['qa_web', 'qa_b47', 'qa_b62', 'qa_icons', 'qa_c06'],
    '이름·공유 받기': ['qa_b53', 'qa_b69'],
    '터치·감성': ['qa_b45'],
}
QUICK = ['qa_flow', 'qa_design', 'qa_b56']  # H-15 ⑥: 흐름 방향 지키는 시험 포함
PUSH = QUICK + ['qa_log', 'qa_web', 'qa_b40', 'qa_b41', 'qa_b49']
QA_NAME = re.compile(r'qa_[A-Za-z0-9_]+')


@dataclass(frozen=True)
class KnownFailure:
    baseline: str
    backlog: str
    condition: str


KNOWN_FAIL = {
    'qa_plan': {
        'P8': KnownFailure('1e09b0a', 'E-T', '계획 탭에서 다음 날을 눌러 일별 카드·단추 표기를 확인'),
        'P12': KnownFailure('1e09b0a', 'E-T', '열흘 뒤 카드를 이 날 지도로 열어 시간 막대·현재로 단추를 확인'),
        'P14': KnownFailure('1e09b0a', 'E-T', '열흘 뒤 지도에서 현재로를 눌러 지금 단추·따라가기를 확인'),
        'P15': KnownFailure('1e09b0a', 'E-T', '이틀 뒤 카드의 이 날 추천을 눌러 추천 탭 날짜를 확인'),
    },
    'qa_b45': {
        'H4': KnownFailure('1e09b0a', 'E-T', '지점 시트 즐겨찾기 단추의 전환 시간과 button:active 축소 규칙을 확인'),
        'H11': KnownFailure('1e09b0a', 'E-T', '추천에서 저장한 핀을 지우고 되돌려 핀 수 1→0→1 확인'),
    },
    'qa_island': {
        'I8': KnownFailure('3672412', 'E-V', '가짜 사천시 자료로 세 종류를 함께 추천하면 상위 다섯 곳이 모두 육지라 배 섬 길게 누르기 표본이 없음'),
    },
    'qa_b67': {
        'B1': KnownFailure('b55a247', 'E-AA', '밝은 모드에서 밤낚시 단추 윤곽이 2.43 : 1 — build-121이 어두운 패널용 칩을 흰 시트로 옮긴 결과이고, 앱 수정이라 승인 대기'),
        'B2': KnownFailure('b55a247', 'E-AC', '지금 카드 1쪽에서 만조·간조 칩이 폭을 다 쓰면 최강 유속 칩이 밀려 사라진다 — nowrap + flex:0 0 auto 때문이고, 앱 수정이라 승인 대기'),
    },
    'qa_b54': {
        'P2': KnownFailure('b55a247', 'E-AB', '추천 핀 팝업이 420px로 지도의 56%를 덮는다 — 승인받은 작업들이 줄을 늘린 결과이고, 앱 수정이라 승인 대기'),
    },
    'qa_h11': {
        'H3': KnownFailure('b55a247', 'E-Z', '다시 켜는 데 7.5초가 든다 — 계산 0회(저장분 재사용)는 통과하고 시간만 못 잰다. 모의 서버가 지점마다 178시각을 300행씩 잘라 답하는 탓이라 실데이터 키로 다시 센다'),
    },
    'qa_b63': {
        'R2': KnownFailure('b55a247', 'E-Z', '바위 잠김 경고 단추가 52px로 build-63이 요구한 56px보다 낮다 — 안전 창이라 사용자 판정이 필요하다(되돌리기를 권한다)'),
    },
    'qa_realshape': {
        'R2': KnownFailure('3672412', 'E-Z', '9단계로 옮겨 모의 ROMS 호출을 센다 — 모의 서버가 육지 마스크 없이 지점마다 178시각을 300행씩 잘라 답해 실제 호출 수를 여기서 잴 수 없다(실데이터 키로 다시 센다)'),
    },
    'qa_newapi': {
        'N12': KnownFailure('3672412', 'E-V', 'QA_DIR/depth에 번들 수심 인덱스와 사천 타일이 없는 로컬 모의 시험에서는 격자 수심 마찰을 확인할 수 없음'),
    },
}


def known_failure_errors():
    for name, entries in KNOWN_FAIL.items():
        for item, entry in entries.items():
            if not re.fullmatch(r'[A-Z]+-(?:[A-Z]+|[0-9]+)', entry.backlog):
                yield f'{name} {item}: 알려진 실패에 백로그 번호가 필요하다.'
            if not re.fullmatch(r'[0-9a-f]{7,40}', entry.baseline) or not item.strip() or not entry.condition.strip():
                yield f'{name} {item}: 기준 커밋·항목 ID·재현 조건이 필요하다.'


RESULT = re.compile(r'^결과(?:[ \t]*:[ \t]*|[ \t]+)(\d+)[ \t]*/[ \t]*(\d+)(?:[ \t]+통과)?[ \t]*$', re.M)
VERDICT = re.compile(r'^([✅❌]) (\S+)', re.M)
STOPPED = '예외로 중단'
MISSING_RESULT = '판정 있음·결과 줄 없음'
NOT_RUN = '시험이 아예 안 돎'


@dataclass
class Outcome:
    passed: int
    total: int
    status: str | None
    notes: list[str]

    @property
    def failed(self):
        return self.status is not None or self.passed != self.total


def read_outcome(name, log, returncode):
    verdict_rows = list(VERDICT.finditer(log))
    last_verdict = verdict_rows[-1].end() if verdict_rows else 0
    summaries = RESULT.findall(log, last_verdict)
    counts = tuple(map(int, summaries[-1])) if summaries else None
    verdicts = [row.groups() for row in verdict_rows]
    if counts is not None and counts[1] > 0 and counts[0] <= counts[1]:
        passed, total = counts
        status = None
    else:
        passed = sum(mark == '✅' for mark, _ in verdicts)
        total = len(verdicts)
        status = MISSING_RESULT if verdicts else NOT_RUN

    failed_ids = {item for mark, item in verdicts if mark == '❌'}
    passed_ids = {item for mark, item in verdicts if mark == '✅'}
    notes = []
    if returncode == 124:
        status = STOPPED
        notes.append('시간 초과')
    elif 'Traceback (most recent call last):' in log or returncode < 0 or (returncode and passed == total):
        status = STOPPED
        notes.append(f'종료 코드 {returncode}' if returncode else 'Traceback')
    elif not status and passed == total and failed_ids.intersection(KNOWN_FAIL.get(name, {})):
        status = '판정과 결과 줄 불일치'

    for item, entry in KNOWN_FAIL.get(name, {}).items():
        if item in failed_ids:
            notes.append(f'{item} 알려진 실패 [{entry.backlog} · {entry.baseline}] {entry.condition}')
        elif item in passed_ids:
            notes.append(f'{item} 통과 [{entry.backlog}] — 등록을 걷어라')
    return Outcome(passed, total, status, notes)


def run(names):
    here = Path(__file__).resolve().parent
    started = time.perf_counter()
    subprocess.run([sys.executable, here / 'mkqa.py'], check=True)
    lines = []
    failed = []
    statuses = Counter()
    passed = total = 0
    for name in names:
        start = time.perf_counter()
        path = run_log(name)
        path.unlink(missing_ok=True)
        process = subprocess.run([sys.executable, here / 'run_one.py', name])
        log = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
        outcome = read_outcome(name, log, process.returncode)
        passed += outcome.passed
        total += outcome.total
        if outcome.failed:
            failed.append(name)
        if outcome.status:
            statuses[outcome.status] += 1

        mark = '❌' if outcome.failed else '✅'
        counts = f'{outcome.passed}/{outcome.total}' if outcome.total else '판정 없음'
        if outcome.status:
            counts = f'{outcome.status} ({counts})'
        elapsed = time.perf_counter() - start
        row = [f'{mark} {name:16s} {counts}  {elapsed / 60:4.1f}분']
        row.extend(f'   {note}' for note in outcome.notes)
        lines.extend(row)
        print('\n'.join(row), flush=True)

    counts = f'{passed}/{total}' if total else '판정 없음'
    elapsed = time.perf_counter() - started
    summary = (f'\n합계 {counts} · {len(names)}개 묶음 · {elapsed / 60:.1f}분'
               f' · 실패 묶음 {len(failed)}개 {failed}'
               f' · {STOPPED} {statuses[STOPPED]}개'
               f' · {MISSING_RESULT} {statuses[MISSING_RESULT]}개'
               f' · {NOT_RUN} {statuses[NOT_RUN]}개')
    print(summary)
    (QA_DIR / 'qa_summary.txt').write_text('\n'.join([*lines, summary]) + '\n', encoding='utf-8')
    return not failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='*', help='quick | push | full | 묶음 이름 | qa_xxx ...')
    args = parser.parse_args()
    if errors := list(known_failure_errors()):
        parser.error('\n'.join(errors))
    choices = {'quick': QUICK, 'push': PUSH, 'full': [name for group in GROUPS.values() for name in group], **GROUPS}
    names = args.names or ['quick']
    if len(names) == 1 and names[0] in choices:
        names = choices[names[0]]
    if any(not QA_NAME.fullmatch(name) for name in names):
        parser.error('지원하는 묶음 이름 또는 qa_xxx 시험 이름을 지정해야 한다.')
    return 0 if run(names) else 1


if __name__ == '__main__':
    sys.exit(main())
