"""모든 qa_*.py 파일에 시험 묶음 또는 첫 줄 역할 표식이 있는지 확인한다."""
from collections import Counter
from pathlib import Path
import re
import sys

TEST_DIR = Path(__file__).resolve().parents[1] / 'test'
sys.path.insert(0, str(TEST_DIR / 'tools'))
from suites import GROUPS, known_failure_errors

MARKER = re.compile(r'^# (묶음제외|묶음지원):[ \t]*(.*)$')


def check(test_dir, groups):
    files = {path.stem: path for path in test_dir.glob('qa_*.py') if path.is_file()}
    registered = Counter(name for group in groups.values() for name in group)
    errors = []
    for name, count in sorted(registered.items()):
        if name not in files:
            errors.append(f'{name}: GROUPS에 등록된 시험 파일이 없다.')
        if count > 1:
            errors.append(f'{name}: GROUPS에 {count}번 등록됐다.')

    roles = Counter()
    for name, path in sorted(files.items()):
        with path.open(encoding='utf-8-sig') as source:
            marker = MARKER.fullmatch(source.readline().rstrip('\r\n'))
        if marker:
            role, reason = marker.groups()
            roles[role] += 1
            if not reason.strip():
                errors.append(f'{path.name}: 첫 줄 {role} 표식에 이유가 필요하다.')
            if name in registered:
                errors.append(f'{path.name}: GROUPS 등록과 첫 줄 {role} 표식이 겹친다.')
        elif name not in registered:
            errors.append(f'{path.name}: GROUPS 등록이나 첫 줄 묶음제외·묶음지원 표식이 필요하다.')
    return errors, len(files), roles


def main():
    errors, files, roles = check(TEST_DIR, GROUPS)
    errors.extend(known_failure_errors())
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print(f'시험 묶음 확인: {files}개 파일 · 등록 {files - sum(roles.values())}개'
          f' · 제외 {roles["묶음제외"]}개 · 지원 {roles["묶음지원"]}개')
    return 0


if __name__ == '__main__':
    sys.exit(main())
