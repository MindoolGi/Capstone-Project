# 개발 로그 (devlog)

## 2026-10-09 — 메인화면 좌측 메뉴: 호버 시 청록색 카드 + 하위 항목 펼침 애니메이션

### 목표
메인화면 좌측 MENU(내 정보 / 취업 로드맵 / TO-DO LIST / 채용공고 DB)를 좀 더 세련되게 바꾼다.
- "내 정보", "취업 로드맵"의 하위 항목은 평소엔 숨겨둔다.
- 마우스를 올리면 그 메뉴 그룹에 청록색 배경이 깔리고, 하위 항목이 애니메이션으로 자연스럽게 나온다.

### 이전 상태
- 하위 항목이 항상 펼쳐져 있었고, 기본 글머리 기호(`disc` / `circle`)와 호버 시 밑줄만 있는 단순한 목록이었다.

### 수정한 파일

| 파일 | 내용 |
|---|---|
| `frontend/src/pages/Dashboard.jsx` | 메뉴 마크업에 클래스 부여, 하위 `<ul>`을 `.menu-sub`로 감쌈, 꺾쇠 아이콘 추가 |
| `frontend/src/pages/Dashboard.css` | 기존 `.menu` 스타일 전체 교체 (호버 카드 + 펼침 애니메이션) |
| `frontend/src/index.css` | 청록색 색상 토큰 추가 (라이트/다크 모드 각각) |

### 구현 방법

#### 1. 마크업 (`Dashboard.jsx`)
```jsx
<li className={group.items.length > 0 ? 'menu-group has-sub' : 'menu-group'}>
  <button className={view === group.view ? 'menu-group-title active' : 'menu-group-title'}>
    <span>{group.label}</span>
    {group.items.length > 0 && <span className="menu-chevron" aria-hidden="true" />}
  </button>
  {group.items.length > 0 && (
    <div className="menu-sub">   {/* ← 높이 애니메이션용 래퍼 */}
      <ul>…하위 항목…</ul>
    </div>
  )}
</li>
```
- 하위 `<ul>`을 `div.menu-sub`로 한 번 감싼 이유: 아래 2번의 grid 트릭을 쓰려면 "grid 컨테이너 + 그 안의 자식 하나" 구조가 필요해서.
- 클릭 동작(화면 전환, 이력서 목록 열기 등) 로직은 그대로 유지.

#### 2. 높이 애니메이션 — `grid-template-rows: 0fr → 1fr` 트릭
CSS의 `height: auto`는 transition이 안 된다(내용 높이를 모르면 애니메이션 불가). 흔히 쓰는
`max-height: 500px` 같은 방식은 실제 높이와 차이가 나서 속도가 어색해진다. 대신:

```css
.menu-sub { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 0.35s; }
.menu-group:hover .menu-sub { grid-template-rows: 1fr; }
.menu-sub > ul { min-height: 0; overflow: hidden; }
```
- 행 높이를 `0fr`(0)에서 `1fr`(내용 높이만큼)로 바꾸면 브라우저가 실제 내용 높이까지 부드럽게 보간해준다.
- 자식(`ul`)에 `min-height: 0` + `overflow: hidden`이 있어야 접힌 상태에서 내용이 삐져나오지 않는다.
- 주의: 접힌 상태에서도 `ul`의 padding은 높이를 차지하므로, 위아래 여백은 padding이 아니라
  마지막 `li`의 `margin-bottom`으로 줬다(`overflow: hidden`이라 margin이 밖으로 새지 않음).

#### 3. 청록색 배경 페이드 — 가상요소(`::before`) + opacity
배경을 그라데이션(`linear-gradient(135deg, #14b8a6, #0d9488)`)으로 했는데, **그라데이션 `background`는
transition이 안 된다**(뚝 끊기며 바뀜). 그래서 배경을 `::before` 가상요소에 깔아두고 `opacity` 0 → 1로
페이드시켰다.
```css
.menu-group { position: relative; isolation: isolate; }
.menu-group::before { content: ''; position: absolute; inset: 0; z-index: -1;
                      background: var(--menu-hover-bg); opacity: 0; transition: opacity 0.3s; }
.menu-group:hover::before { opacity: 1; }
```
- `isolation: isolate`: `z-index: -1`인 가상요소가 패널 배경 뒤로 숨어버리지 않고 메뉴 그룹 안에서만 뒤에 깔리게 함.
- 호버 시 그림자(`box-shadow`)와 `translateX(2px)`도 같이 줘서 카드가 살짝 떠오르는 느낌을 냄.

#### 4. 하위 항목이 순서대로 나타나는 효과 (stagger)
각 `li`를 `opacity: 0; translateY(-6px)`로 두었다가 호버 시 원래 자리로 오게 하고,
`nth-child(2)`, `nth-child(3)`에 `transition-delay`를 0.05s씩 줘서 위에서부터 한 칸씩 나타나게 했다.
딜레이는 **펼칠 때(호버 셀렉터 쪽)에만** 걸어서, 접힐 때는 한꺼번에 빠르게 사라진다.

#### 5. 꺾쇠 아이콘
이미지 없이 `border-right` + `border-bottom`을 45° 회전시켜 ⌄ 모양을 만들고, 호버 시 225°로 돌려 ⌃로 바꿈.

#### 6. 키보드 접근성 — `:focus-within` 대신 `:has(:focus-visible)`
처음엔 키보드(Tab) 사용자도 메뉴를 펼칠 수 있게 `:focus-within`을 같이 걸었는데, 이러면 **마우스로
하위 항목을 클릭한 뒤 포커스가 남아서 커서를 치워도 메뉴가 펼쳐진 채로 고정**되는 문제가 생긴다.
`:has(:focus-visible)`로 바꿔서 키보드로 이동할 때만 포커스로 펼쳐지고, 마우스 클릭 후에는 커서가
벗어나면 정상적으로 접히게 했다.

#### 7. 색상 토큰 (`index.css`)
기존 프로젝트가 색을 전부 CSS 변수로 관리하고 다크모드(`:root[data-theme='dark']`)를 지원하므로
같은 방식으로 추가했다.

| 토큰 | 라이트 | 다크 |
|---|---|---|
| `--menu-hover-bg` | `#14b8a6 → #0d9488` 그라데이션 | `#0f9488 → #0b7268` 그라데이션 |
| `--menu-hover-text` | `#fff` | `#f2fffd` |
| `--menu-hover-shadow` | 청록빛 그림자 | 검은 그림자 |
| `--menu-active-text` | `#0d9488` | `#2dd4bf` |

`--menu-active-text`는 현재 보고 있는 화면의 메뉴 이름(호버 안 했을 때)을 청록색 글씨로 표시하는 용도.

### 그 외 결정사항
- "TO-DO LIST", "채용공고 DB"는 하위 항목이 없어 펼쳐지진 않지만, 통일감을 위해 청록색 호버 배경은 똑같이 적용.
- 기본 글머리 기호(`disc`/`circle`)는 제거하고, 하위 항목 앞에 작은 점(`::before`)으로 대체.
- 모바일(터치)에는 진짜 호버가 없다. 대부분의 모바일 브라우저가 탭할 때 `:hover`를 흉내내 주긴 하지만
  별도 처리는 안 했고 실제 기기에서 확인도 안 함.

### 검증
- `npx vite build` 에러 없이 통과.
- 브라우저에서 직접 호버해보는 확인은 아직 안 함 — `npm run dev`로 육안 확인 필요.

### 조절 포인트
- 색: `index.css`의 `--menu-hover-*` 토큰
- 속도: `Dashboard.css`의 `0.3s`(배경/색), `0.35s`(펼침 높이), `0.05s`/`0.1s`(순차 딜레이)
