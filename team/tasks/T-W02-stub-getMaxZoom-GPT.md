# [작업 T-W02] 가짜 leaflet(stub)이 build-117을 못 따라왔다
- 담당: GPT
- 배경: 윈도우에서 QA가 돌기 시작했는데(T-W01) `qa_design`이 첫 `moveend`에서 죽는다.
  겉보기 오류는 `Cannot access 'MULSYS' before initialization`인데, **그건 결과지 원인이 아니다.**

## 고장탐구 (내가 끝냈다 — 다시 하지 마라)
가짜 leaflet을 끼운 채 페이지를 불러오면 **그 직전에** 이 오류가 하나 난다:

```
map.getMaxZoom is not a function
```

이게 앱 최상위 스크립트를 중간에 죽인다. 그래서 그 아래 선언들이 전부 초기화 전 상태로 남는다
(직접 찍어 확인: `MULSYS`·`mulApply`·`isWestSea`·`updateTideChips`·`drawRocks`·`themeApply`·`COLORS` 모두 `undefined`).
`moveend`를 쏘면 그중 하나를 건드리며 TDZ로 터지는 것이다.

부르는 쪽은 `app/src/main/assets/index.html` 2690줄:

```js
function zoomBtns(){const z=map.getZoom(), mx=map.getMaxZoom(), mn=map.getMinZoom();
```

build-117(커밋 `ac540eb`, 확대·축소 단추 M11)에서 들어왔다. **진짜 leaflet에는 있는 함수다** —
실제 크롬에서 앱을 그냥 켜면 스크립트 오류 0개다. 모자란 건 가짜 쪽이다.

## 고칠 구역
`test/leaflet_stub.js` 7줄 근처. 지금 지도 객체에 있는 것:

```js
getZoom(){return this._z},getCenter(){return this._c},getZoomScale(a,b){return Math.pow(2,a-b)},project:proj,unproject:unproj,
```

`getMaxZoom`·`getMinZoom`을 더해라. 진짜 leaflet 기본값과 같게 **최대 18, 최소 0**으로 두되,
타일 레이어의 `maxZoom` 옵션이 들어오면 그걸 따르는 게 맞다면 그렇게 해라 — 판단은 네가 해라.
다만 `index.html` 2690줄의 `zoomBtns()`가 **단추를 켜고 끄는 판단을 올바르게** 할 수 있어야 한다
(지금 배율이 최대면 ➕ 흐려지고, 최소면 ➖ 흐려진다).

## 건드리지 말 것
- **`app/` 아래 전부.** 앱은 정상이다. 2690줄을 `getMaxZoom?.()`처럼 방어적으로 바꾸는 건 **답이 아니다** —
  가짜 쪽 구멍을 앱에 숨기는 짓이다.
- 다른 시험의 판정 기준·KNOWN 목록.
- stub의 기존 함수 동작(`getZoom`·`getCenter`·`project`·`unproject`·`fire`…).

## 합격 기준
1. 가짜 leaflet으로 앱을 불러올 때 스크립트 오류 **0개**.
2. `moveend`를 쏘면 TDZ 없이 돈다.
3. 배율 최대/최소에서 `zoomBtns()`가 단추를 흐리게 하는 판단이 맞는다.

## 답 형식
`<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` 블록으로만. SEARCH는 파일에서 **딱 한 곳**에 맞아야 한다.
파일 경로를 SEARCH 줄 뒤에 적어라.
