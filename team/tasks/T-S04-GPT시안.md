# T-S04-GPT 어종 카드 설명 부분 시안 (GPT 디자인팀)

`team/tasks/T-S04-어종설명디자인.md`를 먼저 읽고 그 배경·사용 장면·금지 사항을 따른다. 역할 방법론은 `team/design-team/skills/ux-designer.md`, `ui-designer.md`, `ux-writer.md`, `accessibility-specialist.md`를 읽고 네 역할의 눈으로 본다.

## 산출물 (코드 수정 금지, 파일 2개만 만든다)
1. `team/out/design-S04-GPT-검토.md` — 현재 설명 부분의 문제 Top 5와 개선 원칙. 수치(px·간격·토큰) 포함. 40줄 이내.
2. `team/out/design-S04-GPT-시안.html` — 폰 폭 360px 기준 단일 HTML 시안 **2가지(A, B)**. 감성돔 데이터로 그린다. 외부 이미지·외부 글꼴 사용 금지(사진 자리는 회색 상자). 앱의 CSS 토큰(`--text`, `--text-muted`, `--accent`, `--line`, `--panel-sunk` 등)을 흉내 내고, 글자는 12px 미만 금지, 터치 44px 이상, 한 문장은 한 줄 안에서 꺾이지 않게(`word-break:keep-all`). 항목 5개를 "훑기 좋게" 보여주는 서로 다른 구조여야 한다(예: 아이콘+라벨+한 줄 요약 / 시기 막대 / 접힘 카드 등 스스로 제안).

시안 맨 위에 A·B 각각의 의도를 한 줄씩 적는다. 마지막 답변은 5줄 이내.
