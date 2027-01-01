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
    '디자인 자동 검사': ['qa_design', 'qa_b67', 'qa_place', 'qa_msg'],
    '지도·흐름선·항내 추정': ['qa_realshape', 'qa_full', 'qa_sim', 'qa_stage1', 'qa_stage2', 'qa_stage4', 'qa_stage5',
                          'qa_h11', 'qa_levelbadge', 'qa_oneline', 'qa_reclist_1224', 'qa_tidal', 'qa_b56', 'qa_prov', 'qa_zoomsweep',
                          'qa_near', 'qa_precalc', 'qa_trap', 'qa_eddy', 'qa_edge_rim', 'qa_fine12', 'qa_coast12', 'qa_slide', 'qa_realat_edge'],
    '조석·물때': ['qa_tidechip', 'qa_newapi', 'qa_tide_cast', 'qa_edge4_1224', 'qa_edge5_1224', 'qa_edge6_1224'],
    '위 카드(M3)': ['qa_b40', 'qa_b42', 'qa_more'],
    '상태창·그래프 시트(F28·M8)·움직임': ['qa_b41', 'qa_b49', 'qa_b52', 'qa_b54', 'qa_b55', 'qa_point_dialog', 'qa_layers', 'qa_follow', 'qa_photo_manual', 'qa_graph_ex', 'qa_mask_bridge', 'qa_card_sheet', 'qa_motion_r38', 'qa_timebar', 'qa_navdest'],
    '추천(P4·P6)': ['qa_rec', 'qa_island', 'qa_b43', 'qa_b44', 'qa_ui', 'qa_card', 'qa_pinplace', 'qa_card_r31', 'qa_official_spot', 'qa_spots_r34'],
    '기록·계획·알림·안전': ['qa_rig_1231', 'qa_day_1231', 'qa_boat_1231', 'qa_zz_pick', 'qa_zz_wk3', 'qa_zz_way1', 'qa_alertsync_1230', 'qa_codex_1230', 'qa_headline_1231', 'qa_ocean_1231', 'qa_offsea_1230', 'qa_review_map2_1231', 'qa_review_night_1231', 'qa_review_nightlib_1231', 'qa_sinker_1229', 'qa_tablet_1231', 'qa_tidejitter_1230', 'qa_windmap_1231', 'qa_yeardate_1231', 'qa_zz_b49', 'qa_zz_way', 'qa_zz_wk0', 'qa_zz_wk1', 'qa_zz_yr', 'qa_unify_1231', 'qa_maponly_1231', 'qa_chip_1231', 'qa_ov2_1231', 'qa_oneday_0101', 'qa_ov3_0101', 'qa_csvpos_0101', 'qa_bwname_0101', 'qa_bwuse_0101', 'qa_search_0101', 'qa_setting_0101', 'qa_log', 'qa_import', 'qa_alert', 'qa_b63', 'qa_edge_1224', 'qa_edge2_1224', 'qa_edge3_1224', 'qa_selected', 'qa_landscape', 'qa_night_red', 'qa_startup_pref', 'qa_keep_place', 'qa_badge_fail', 'qa_resume', 'qa_yearend', 'qa_way', 'qa_stuck', 'qa_servermode', 'qa_move', 'qa_fishing_1227', 'qa_place_1227', 'qa_extras_1227', 'qa_longuse_1227', 'qa_firstuse_1227', 'qa_yearend_1227', 'qa_layers_1227', 'qa_values_1227', 'qa_small_1227', 'qa_same_1227', 'qa_night_1227', 'qa_start_1227', 'qa_shake_1227', 'qa_rockheight_1227', 'qa_sway_1227', 'qa_flow_page_1227', 'qa_flow_solver_1227', 'qa_shore_1224', 'qa_rest', 'qa_full_1224'],
    '날씨·수온': ['qa_wx', 'qa_b48', 'qa_wt'],
    '설정·백업·웹판·화면 모드': ['qa_web', 'qa_b47', 'qa_b62', 'qa_icons', 'qa_c06', 'qa_font_w30', 'qa_boot', 'qa_boot_r33', 'qa_account'],
    '이름·공유 받기': ['qa_b53', 'qa_b69'],
    '오늘·낚시·기록 탭(개편)': ['qa_redesign_today', 'qa_redesign_week', 'qa_redesign_back', 'qa_redesign_fishing', 'qa_redesign_map',
                       'qa_redesign_record', 'qa_redesign_record2', 'qa_today_point', 'qa_fix_1223', 'qa_areas_1224', 'qa_guide_1228', 'qa_away_1228', 'qa_trip_1228', 'qa_first10_1228', 'qa_months_1228', 'qa_drag_1228', 'qa_stats_1228', 'qa_offline_1228', 'qa_banline_1228', 'qa_shot_1228', 'qa_wide_1228', 'qa_idle_1228', 'qa_day_1228', 'qa_newrun_1228', 'qa_stucklabel_1228', 'qa_plan_1228', 'qa_quick_1228', 'qa_alarmtest_1228', 'qa_defects_1228', 'qa_today2_1228', 'qa_map_1229'],
    '어종·수심 탐색·바위': ['qa_species', 'qa_fish_target', 'qa_depth_search', 'qa_feat_1224', 'qa_rock_dedupe', 'qa_rock_hint'],
    '터치·감성': ['qa_b45', 'qa_sheet', 'qa_touch', 'qa_tab_swipe', 'qa_overlap_1224'],
}
QUICK = ['qa_flow', 'qa_design', 'qa_b56', 'qa_msg']  # H-15 ⑥: 흐름 방향 지키는 시험 포함
PUSH = QUICK + ['qa_log', 'qa_web', 'qa_b40', 'qa_b41', 'qa_b49']
QA_NAME = re.compile(r'qa_[A-Za-z0-9_]+')


@dataclass(frozen=True)
class KnownFailure:
    baseline: str
    backlog: str
    condition: str


KNOWN_FAIL = {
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
