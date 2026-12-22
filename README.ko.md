<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="leeskills: 흩어진 인터페이스 조각이 검토 프레임을 지나 정돈된 목록이 되는 그림">
</picture>

<h3>화면의 문구와 디자인부터 모션과 실제 조작 결과까지<br>근거를 바탕으로 검토하는 Agent Skills</h3>

<a href="https://github.com/fromiron/leeskills/actions/workflows/validate.yml"><img alt="검증 상태" src="https://github.com/fromiron/leeskills/actions/workflows/validate.yml/badge.svg"></a>
<a href="https://github.com/fromiron/leeskills/releases/tag/v0.11.0"><img alt="버전 0.11.0" src="https://img.shields.io/badge/version-0.11.0-007FA8?style=flat-square"></a>
<img alt="공개 Agent Skills 형식" src="https://img.shields.io/badge/format-Agent_Skills-111111?style=flat-square">
<a href="LICENSE"><img alt="MIT 라이선스" src="https://img.shields.io/badge/license-MIT-F4E9D8?style=flat-square"></a>

[English](README.md) · **한국어** · [日本語](README.ja.md)

[빠르게 시작하기](#빠르게-시작하기) · [실제 결과물](#실제-결과물) · [동작 방식](#동작-방식) · [스킬 목록](#스킬-목록) · [받게 되는 결과](#받게-되는-결과) · [설치 방법](#설치-방법) · [문서](#문서)

</div>

<br>

leeskills는 코딩·디자인 에이전트에 영어, 한국어, 일본어로 쓸 수 있는 검토용
스킬 13개를 더합니다. **`design-workflow`**에 작업을 설명하면 집중 스킬 12개
중 필요한 것만 골라 씁니다. 각 집중 스킬은 단독으로도 쓸 수 있습니다.

> [!NOTE]
> 스킬은 눈앞의 결과물만 판단합니다. 누가 만들었는지, AI를 썼는지는 추측하지
> 않고, 빈 곳을 지어낸 고객명이나 수치, 후기, 성과로 채우지 않습니다.

## 빠르게 시작하기

```bash
npx skills add fromiron/leeskills
```

공개 [`skills` CLI](https://skills.sh/docs/cli)가 이 GitHub 저장소를 가져와
`skills/` 아래의 패키지를 설치합니다. npm 배포는 없습니다. 설치한 뒤에는 평소
말하듯 요청하면 됩니다.

```text
이 랜딩 페이지를 design-workflow로 검토해 줘. 근거 없는 카피와 필요 없는 디자인을
찾되, 제품의 말투와 중요한 기능, 접근성은 그대로 둬. 직접 확인한 내용과
추정한 내용을 구분하고, 꼭 필요한 만큼만 고친 뒤 핵심 흐름을 다시 확인해 줘.
```

확인할 부분이 분명하면 해당 스킬을 바로 호출하세요. 예를 들어
“`review-motion`으로 두 메뉴가 열리는 속도를 맞춰 줘. 미리보기 패널은
더 멀리 움직이니 지금 속도를 유지해 줘.”라고 요청할 수 있습니다.

`--list`로 목록을 확인하거나 `--skill`로 하나만 설치할 수 있습니다.

```bash
npx skills add fromiron/leeskills --list
npx skills add fromiron/leeskills --skill design-workflow
npx skills add fromiron/leeskills --skill review-motion
npx skills add fromiron/leeskills --skill compare-action-outcomes
npx skills add fromiron/leeskills --skill verify-action-recovery
```

전체 카탈로그를 설치하면 `design-workflow`에서 집중 스킬 12개를 모두
활용할 수 있습니다. 필요한 스킬을 직접 호출하거나 같은 상위 폴더에 있는
패키지를 읽습니다. `design-workflow`만 있으면 검토 범위가 제한됩니다.
빠진 스킬과 건너뛴 검사를 알리고, 점수·판정·토큰 페이지는 제공하지 않습니다.

> [!TIP]
> `anti-ai-slop` 같은 이전 이름으로 설치했다면 [이름 전환 안내](docs/skill-name-migration.md)를
> 따르세요. 직접 수정한 내용을 보존하고, 구이름과 새 이름이 함께 등록되지 않게
> 하는 절차입니다.

## 실제 결과물

아래 스크린샷은 모두 [`examples/`](examples/README.md)의 예시 데이터를 번들
스크립트로 실제 렌더링한 페이지입니다. 꾸며 낸 목업은 없습니다.

### 토큰 제안 방식 고르기

디자인 토큰을 제안하기 전에 에이전트가 한 번 묻습니다. 프로젝트를 스스로
분석할지, 몇 가지를 먼저 물어볼지. 질문은 하나의 질문 은행에서 평문으로
나오므로 Claude Code, Codex 등 어떤 클라이언트에서도 똑같이 묻습니다.

```text
1. 디자인 토큰 제안을 어떻게 진행할까요?
   A. AI 자동 제안: 프로젝트를 분석해 바로 제안
   B. 질의 기반 제안: 짧은 질문 4개에 먼저 답하기

나 › B

1. 화면의 주된 색 계열은 무엇이 좋을까요?
   A. 파랑·남색
   B. 초록·청록
   C. 따뜻한 색(빨강·주황)
   D. AI에게 맡기기
   직접 입력: 다른 색 계열, 무채색, 또는 기존 브랜드 색
   (예: #0f766e, rgb(15, 118, 110), oklch(51.1% 0.086 186.4))
… 화면 테마, 글꼴 스타일, 모서리 질문이 이어집니다 …

나 › 1 oklch(52% 0.17 255)  2C  3D  4B
```

### 한 페이지로 검토하는 제안서

<img src=".github/assets/showcase/token-proposal-cover-ko.png" width="100%" alt="토큰 제안서 '병원 예약 서비스 토큰 (예시)'의 표지. 제안서의 파란 브랜드 색 위에 둥근 모서리와 간격 호를 그린 선, 작성일, 제안 방식, 상태가 있음">

<sub>**브랜드 색으로 시작합니다.** 표지는 제안서의 첫 번째 브랜드 색으로 칠합니다. 글자는 제안서의 `primary-foreground`가 4.5:1에 이르면 그 색을, 아니면 흰색이나 먹색을 씁니다. 표지의 선 그림은 제안서의 radius와 간격 토큰으로 그립니다.</sub>

<img src=".github/assets/showcase/token-proposal-themes-ko.png" width="100%" alt="컬러 역할 섹션. 작은 예약 카드를 라이트와 다크 테마로 나란히 그렸고, 'primary' 단계가 보이는 동안 주요 버튼에 윤곽선이 표시되며, 옆에는 그 역할의 라이트·다크 원시 토큰이 있음">

<sub>**모든 역할을 라이트와 다크로.** 컬러 역할을 스크롤하면, 제안서의 역할로만 칠한 작은 화면에서 지금 역할이 쓰이는 곳에 두 테마 모두 윤곽선이 표시됩니다. 모든 텍스트 조합과 포커스 링은 테마마다 대비를 검사합니다.</sub>

<img src=".github/assets/showcase/token-proposal-type-ko.png" width="100%" alt="system-ui 서체 포스터. 프라이머리 라이트, 뉴트럴 라이트, 프라이머리 다크 표면마다 큰 'Aa', 글리프, 제목과 본문 견본, 굵기, 제공 방식, 라이선스, 컬러 램프를 따라 12px에서 48px까지 이어지는 타입 스케일이 있음">

<sub>**포스터 시리즈로 보는 서체.** 서체마다 제안서의 표면 위에 글리프, 굵기, 제공 방식, 라이선스를 보여 줍니다. 아래의 타입 스케일은 실제 크기를 쓰고 실제 컬러 램프 단계를 따라 칠합니다.</sub>

페이지 끝에는 라이트와 다크를 포함한 토큰이 CSS 사용자 정의 속성과 디자인
토큰 JSON으로 나오고, 각각 복사 버튼이 있습니다. 같은 페이지를 직접
렌더링해 보세요.

```bash
python skills/review-visuals/scripts/render_token_proposal.py examples/token-proposal-showcase.ko.json --output token-proposal.html
```

위 질문의 답변이 어떤 토큰에 반영됐는지 보려면
`skills/review-visuals/assets/token-proposal-guided-example.json`을 렌더링하세요.

### 범위를 아는 검증

버튼 문구 하나를 바꾸면 변경 범위만 검증합니다. 바뀐 부분은 통과할 수
있지만, 그것으로 제품 전체를 릴리스 가능하다고 판정하지는 않습니다. 아래는
번들 검증기가 이 경우에 낸 출력 일부입니다.

```json
{
  "verdict": "targeted-pass",
  "release_ready": false,
  "not_checked": ["deletion", "glance-hierarchy", "growth", "keyboard-focus", "primary-task", "provenance", "reduced-motion", "substitution"]
}
```

### 여정을 지도로 그리고, 무엇이 확인됐는지 보기

`map-flows`는 사용자가 여러 화면을 거쳐 목표에 이르는 과정을 지도 하나로
관리합니다. 지도는 설계한 것과 제품에 대해 아는 것을 따로 기록합니다. 실행
기록이 실제로 수행한 단계만 확인된 것으로 셉니다. 아래 화면은 함께 들어 있는
픽스처 앱을 실제 브라우저에서 포인터와 키보드로 걸어 본 결과입니다.

<img src=".github/assets/showcase/flow-map-overview-ko.png" width="100%" alt="'Log a workout' 플로우 맵 페이지 윗부분. 실행 기록 4건, 전이 19개 중 7개 실행 확인, 검토한 리비전 flow-app-before, 실행으로 확인한 단계, 확인했으나 실행하지 않은 단계, 근거 없는 단계로 나뉜 근거 막대, 그리고 '목표에 도달할 수 없음'과 '복구할 수 없는 실패' 항목">

<sub>**얼마나 아는지 한눈에.** 막대는 실행으로 확인한 단계, 코드에서 보기만 한 단계, 근거가 없는 단계를 나눠 보여 줍니다. 다른 스킬이 판단할 항목에는 그 스킬이 적혀 있습니다.</sub>

<img src=".github/assets/showcase/flow-map-diagram-ko.png" width="100%" alt="상태 카드로 그린 플로우 맵과 옆의 범례. 기본 경로가 먼저 나오고, 번호가 붙은 단계의 선 아래에 옅은 띠가 깔림. 각 줄은 동작이며 도착 상태, 조건, 그리고 '실행 확인', '확인만', '근거 없음', '막힘 · 키보드' 같은 상태 문구가 붙어 있고, 선의 시작점에 있는 ×는 일부 실행 기록이 통과하지 못한 단계를 나타냄">

<sub>**카드는 상태, 줄은 동작입니다.** 기본 경로가 먼저 나오고, 그 단계마다 번호와 옅은 띠가 붙습니다. 오른쪽 선은 아래쪽 카드로, 왼쪽 선은 위쪽 카드로 이어집니다. 상태는 색만이 아니라 문구와 선 모양으로 표시합니다. 이 예에서는 포인터로는 "Add set"에 도달했지만 키보드로는 도달하지 못해, 선의 시작점에 ×가 붙었습니다.</sub>

같은 페이지를 직접 만들거나, 두 리비전을 비교해 보세요.

```bash
python skills/map-flows/scripts/render_flow.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json --language ko --revision flow-app-before --output flow-map.html
python skills/map-flows/scripts/compare_flows.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json evals/fixtures/flow-app/after/ux-flows/log-workout.flow.json
```

비교는 되던 것이 안 되게 된 경우만 회귀로 보고합니다. 운동 기록을 버리기 전에
확인 단계가 생겨 경로가 길어진 것 같은 변화는 직접 판단할 변경으로 따로
적습니다.

## 동작 방식

`design-workflow`는 요청에 맞는 검토부터 시작합니다. 검토 중에 요청 범위 안에서
새로 확인할 문제가 드러날 때만 필요한 단계를 추가합니다. 아래 그림은 선택할 수
있는 스킬을 주제별로 묶은 것입니다.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/workflow-ko-dark.svg">
  <img src=".github/assets/workflow-ko-light.svg" width="100%" alt="design-workflow가 작업에 맞는 스킬을 고르고 요청 범위 안에서 새 의문이 생길 때만 검사를 추가합니다. 위치별로 같은 조작의 결과를 비교할 때는 compare-action-outcomes를, 장애가 난 작업 한 건의 복구를 추적할 때는 verify-action-recovery를 쓸 수 있습니다. 같은 조건에서 유효한 근거는 재사용하고 수정 후에는 영향받은 동작을 다시 확인합니다.">
</picture>

버전과 조건이 같으면 유효한 근거를 재사용합니다. 검토만 요청하면 파일을 바꾸지
않습니다. 요청에 따라 수정한 뒤에는 영향받은 동작을 다시 확인하고 실행하지
못한 검사를 알립니다.

### 화면에는 메모가 하나인데 실제로는 몇 건 저장됐을까요?

[저장 예제](evals/fixtures/actions/paired-save.md)에서는 상단과 사이드 패널에서
같은 양식으로 메모를 저장합니다. 두 경로 모두 화면에 새 메모가 하나 보입니다.

1. [`compare-action-outcomes`](skills/compare-action-outcomes/SKILL.md)로 두 경로를 비교하면 사이드 패널에서만 응답이 끊겨 재시도 버튼이 나타납니다.
2. [`verify-action-recovery`](skills/verify-action-recovery/SKILL.md)로 처리 기록을 보면 첫 요청은 응답이 끊기기 전에 이미 메모를 만들었습니다. 재시도로 한 건이 더 생겼습니다. 이 경우에는 다시 보내기 전에 첫 요청의 처리 결과를 조회해야 합니다.

### 같은 속도로 맞출 애니메이션은 무엇일까요?

[메뉴 예제](evals/fixtures/motion-menus.html)의 두 메뉴는 모두 8px 움직이지만
하나는 `160ms ease-out`, 다른 하나는 `320ms linear`로 열립니다.
[`review-motion`](skills/review-motion/SKILL.md)은 두 메뉴에 공통 토큰을
쓰도록 제안하고, 48px 움직이는 미리보기 패널의 긴 전환은 유지합니다.
수정 후에는 메뉴가 열리는 도중에 닫았다가 다시 엽니다. 일반 모드와 동작 줄이기
모드에서 각각 최종 상태와 키보드 포커스를 확인합니다.

## 스킬 목록

| 스킬 | 결과 |
|---|---|
| **`design-workflow`**<br>작업을 한 번에 요청 | 작업에 필요한 집중 스킬을 골라 하나로 정리한 결과 |
| **`audit-design`**<br>기존 결과물 진단 | 확인한 문제와 정리 순서, 요청하면 위험 점수까지 |
| **`verify-content`**<br>출처가 뒷받침하는 주장 확인 | 출처가 연결된 콘텐츠 목록과 비어 있는 항목 |
| **`plan-structure`**<br>콘텐츠 순서와 탐색 구조 결정 | 사용자 작업 기준의 구조와 제외한 대안 |
| **`map-flows`**<br>여러 화면에 걸친 여정을 지도로 정리 | 설계와 제품 근거를 구분한 플로우 맵, 경로·복구·막다른 상태·회귀 분석, 요청하면 [렌더링한 지도](#실제-결과물) |
| **`review-components`**<br>재사용 UI 규칙 정리 | 구조, 상태, 동작, 접근성, 담당 범위, 디자인과 코드의 차이 |
| **`compare-action-outcomes`**<br>화면별 조작 결과 비교 | 같은 조건에서 같은 조작을 한 결과를 비교합니다. 읽기 전용 모드처럼 명시된 옵션으로 설명되는 차이만 제외합니다. |
| **`verify-action-recovery`**<br>요청 반영과 복구 검증 | 응답 유실이나 취소 경합이 생긴 요청 한 건을 추적합니다. 사용자에게 보인 상태, 서비스 접수, 실제 반영 건수와 안전한 다음 행동을 확인합니다. |
| **`review-visuals`**<br>시각 체계와 토큰 설계 | 시각 규칙, 반응형·타이포그래피·중첩 모서리 반경 검사, 요청하면 AI 분석이나 질문에 대한 답으로 만드는 [토큰 제안 페이지](#실제-결과물) |
| **`edit-copy`**<br>제품 문구 다듬기 | 근거가 있고 제품 말투와 각 언어에 맞는 문구 |
| **`review-motion`**<br>모션 타이밍과 연출 조율 | 역할별 속도·이징·등장 순서를 조율하고, 전환 중 입력과 동작 줄이기 설정을 따로 확인합니다. |
| **`check-accessibility`**<br>접근성 기준별 점검 | 문서 구조, 키보드, 포커스, 리플로, 대비, 상태 검사와 확인하지 못한 항목 |
| **`verify-changes`**<br>수정한 결과 확인 | 좁은 변경에는 변경 범위 검사, 릴리스 판단에는 삭제·확장·리플로·출처·핵심 작업 전체 검사 |

`verify-content`는 무엇을 말해도 되는지, `edit-copy`는 어떻게 말할지를
정합니다. 카드나 그라디언트, 모션이 작업에 도움이 되거나 제품의 개성을
드러내면서 접근성과 조작을 해치지 않으면 그대로 둡니다.

<details>
<summary><b>어떤 스킬이 요청에 맞을까요?</b></summary>

<br>

| 요청 예시 | 처음 쓸 스킬 | 추가 확인이 필요한 경우 |
|---|---|---|
| 이 자료로 새 랜딩 페이지의 구성을 잡아 줘. | `plan-structure` | 주장에 출처가 필요하면 `verify-content` |
| 이 화면에서 집중을 방해하는 요소를 찾아 줘. | `audit-design` | 애니메이션이 작업을 방해하면 `review-motion` |
| 화면마다 같은 메뉴가 열리는 속도를 맞춰 줘. | `review-motion` | 수정 후 `verify-changes`로 기본 모드와 동작 줄이기 모드에서 각각 확인합니다. |
| 가입 과정에서 어디가 막히는지 찾아 줘. | `map-flows` | 키보드로 진행할 수 없으면 `check-accessibility` |
| 공통 대화상자의 상태를 정의해 줘. | `review-components` | 새 상태에 색상 토큰이 필요하면 `review-visuals` |
| 상단과 사이드바의 이름 변경 결과를 비교해 줘. | `compare-action-outcomes` | 읽기 전용 옵션의 범위가 모호하면 `review-components` |
| 응답이 끊겨 다시 보냈는데 두 건이 생겼는지 확인해 줘. | `verify-action-recovery` | 근거가 충분하면 여기서 마칩니다. 반영 건수를 확인할 수 없으면 미확인으로 남깁니다. |
| 이 버튼 문구를 줄여 줘. | `edit-copy` | 수정 후 `verify-changes`로 해당 화면에서 바뀐 문구를 확인합니다. |

</details>

## 받게 되는 결과

| 요청 | 결과 |
|---|---|
| **검토** | 문제마다 위치, 근거, 최소 수정안, 확인 방법. 결과물 파일은 바꾸지 않습니다. |
| **수정** | 실제 변경 후 최종 확인, 실행한 검사, 확인하지 못한 항목, 되돌리는 방법 |
| **작은 초안 훑어보기** | `audit-design`의 quick pass. 점수나 출시 판정 없이 5개 이하로 추린 지적과 건너뛴 검사 목록 |

검토 결과는 다음과 같은 형식입니다. 아래 내용은 형식을 보여 주기 위한 예시이며,
실제 제품을 검토한 결과가 아닙니다.

```text
Observed · 히어로 제목 · src/pages/index.html:14
  근거    "업무 효율을 극대화하세요"에 대응하는 사실이 콘텐츠 목록에 없습니다.
  수정    지원하는 내보내기 형식처럼 제공된 사실로 바꿉니다.
  확인    verify-content를 다시 실행해 제목이 출처와 연결되는지 확인합니다.
```

중요한 지적에는 다음 근거 표시 중 하나를 붙입니다.

| 표시 | 뜻 |
|---|---|
| ![Observed](https://img.shields.io/badge/Observed-2E7D32?style=flat-square) | 제공된 문구, 화면, 마크업, 코드, 디자인 파일, 토큰에서 바로 확인한 내용 |
| ![Measured](https://img.shields.io/badge/Measured-007FA8?style=flat-square) | 결정적인 테스트나 계산으로 나온 값 |
| ![Inferred](https://img.shields.io/badge/Inferred-B26A00?style=flat-square) | 근거로 뒷받침되지만 직접 확인하지는 못한 내용 |
| ![Unknown](https://img.shields.io/badge/Unknown-6E7781?style=flat-square) | 제공된 자료만으로는 알 수 없는 내용 |

확인할 수 없는 내용은 확인할 수 없다고 적습니다. 다른 요청 예시와 데이터 예시는
[`examples/`](examples/README.md)에 있습니다.

## 설치 방법

### Codex와 Claude Code에 전역 설치하거나 갱신하기

모든 프로젝트에서 13개 스킬을 쓰려면 아래 명령을 실행하세요. 한 클라이언트만
쓴다면 `--agent` 뒤에 해당 이름만 남기세요. 기존 설치본을 갱신할 때도 같은
명령을 씁니다. 직접 수정한 파일은 먼저 [백업](docs/skill-name-migration.md)하세요.

```bash
npx skills add fromiron/leeskills --global --agent codex claude-code --skill '*'
npx skills list --global
```

<details>
<summary><b>클라이언트별 어댑터</b></summary>

<br>

클라이언트별 안내는 [Codex](adapters/codex/README.md),
[Claude Code](adapters/claude-code/README.md),
[범용](adapters/generic/README.md) 어댑터 문서에 있습니다. 스킬 자동 탐색이 없는
클라이언트는 [수동 통합 예시](examples/manual-agent-integration.md)를 참고하세요.

</details>

<details>
<summary><b>복제한 저장소에서 설치</b></summary>

<br>

복제한 저장소에서 설치하거나 원하는 폴더에 설치할 때는 저장소에 포함된 설치기를
씁니다. 실제로 파일을 쓰려면 `--dry-run`을 빼세요. `--force`를 붙이지 않으면
기존 스킬을 덮어쓰지 않습니다.

```bash
python scripts/install.py --client codex --scope repo --mode copy --dry-run
python scripts/install.py --client claude-code --scope repo --mode copy --dry-run
python scripts/install.py --client generic --target /path/to/skills --mode copy --dry-run
```

</details>

## 패키지 구조

<details>
<summary><b>스킬 하나의 구성</b></summary>

<br>

```text
skill-name/
├── SKILL.md      # 스킬 지침
├── references/   # 필요할 때 읽는 자료
├── assets/       # 스키마와 템플릿
├── scripts/      # 선택형 반복 검사
└── evals/        # 트리거·출력 평가 항목
```

- `SKILL.md`는 공개 Agent Skills의 frontmatter 필드만 사용합니다.
- 판단 기준은 Markdown에 있습니다. 필수 필드나 파일 구조처럼 반복해서 확인할
  수 있는 항목은 선택형 Python 3.9+ 스크립트가 검사합니다. 표준 라이브러리만
  쓰고, 비대화형으로 실행되며, 네트워크에 연결하지 않습니다.
- 트리거 평가 항목은 영어·한국어·일본어 예시와, 비슷해 보여도 호출되면 안 되는
  예시를 함께 담습니다. [evals/](evals/README.md)에는 전체 카탈로그 라우팅 사례와
  실행 기록 형식이 있습니다. 평가 항목이 다루는 범위를 확인할 뿐, 실제 클라이언트의
  호출률을 측정하지는 않으며 아직 기록된 실행은 없습니다.

</details>

## 개발

```bash
make check
```

`python scripts/validate_repo.py`와 `python -m unittest discover -s tests -v`를
실행합니다. `make`가 없으면 두 명령을 직접 실행하세요. 사용하는 Python 3.9+
실행기에 따라 `python3`이나 `py -3`을 써도 됩니다. CI는 Ubuntu와 Windows에서
Python 3.9와 3.12로 같은 검사를 실행합니다. 스킬을 추가하기 전에
[CONTRIBUTING.md](CONTRIBUTING.md)를 확인하세요.

## 문서

| 문서 | 내용 |
|---|---|
| [아키텍처](docs/architecture.md) | 구성, 데이터 계약, 이식 범위 |
| [통합](docs/integration.md) | 클라이언트 설정과 호출 방식 |
| [이름 전환](docs/skill-name-migration.md) | 구이름·새 이름 대응표와 기존 설치본 전환 |
| [평가](docs/evaluation.md) | 호출 측정, 결과 비교, 릴리스 기준 |
| [디자인 기초](docs/design-foundations.md) | 스킬이 따르는 제품·디자인 원칙 |
| [출처 노트](docs/source-notes.md) | 출처와 외부 지침을 다루는 방식 |
| [변경 기록](CHANGELOG.md) | 릴리스 이력 |

## 라이선스

[MIT](LICENSE)
