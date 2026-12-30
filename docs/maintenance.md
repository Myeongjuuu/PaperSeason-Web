# Maintainer guide

배포·수집기·출처 관리와 검증을 위한 문서입니다.

# Paper Season

연구자를 위한 학회 탐색, 투고 과정, 일정 비교 서비스입니다. GitHub Pages에서 동작하는 정적 페이지이며 공개 공식 페이지를 확인하는 Python 수집기를 포함합니다.

## 공개 페이지

[Paper Season 열기](https://openprojectarchive.github.io/PaperSeason-Web/)

## 현재 구현

- ML / CV / NLP·LLM / 음성·오디오 / 로보틱스 / 인공지능 / 의공학 / 의생명 영상 / BCI / 신경과학 / 계산신경과학의 학회와 별도 워크숍을 수록합니다. 확인된 새 회차는 별도로 추가합니다.
- 가까운 일정 보드, 학회 찾기, 월간 달력, 월·날짜별로 묶은 90일 타임라인(7/30/90일 선택). 한국어·영어 전환을 지원합니다. 학회 개최는 주 경계에서만 나뉘는 연속 기간 막대.
- 유형 / 분야 / 검색 / 관심 학회 / 지난 일정 / 상태 필터와 목록 정렬.
- 정확한 날짜와 시간, KST / UTC / 공식 시간 전환. 시각 미공개 일정은 날짜로만 표시.
- `.ics` 캘린더 저장. 날짜만 공개된 일정은 종일 일정으로 저장.
- CFP부터 논문집 출판까지 단계별 관리. 기본 화면은 해당 학회가 공개한 저자용 단계와 명시된 TBA만 표시하며, 심사위원 일정은 선택해서 볼 수 있습니다.
- 확인된 추가 자료, 리뷰, 토론, 채택 발표, 최종본 등도 달력에 표시.
- 공식 출처 링크, 수집 결과 및 마지막 실행 상태 공개.

학회 순위나 자동 적합도 추천을 제공하지 않습니다. 분야와 공식 일정을 비교해 투고 후보를 살펴보는 현재 버전입니다. COLT는 요청에 따라 제외했습니다.

## 내 연구와 투고 사이클

- 상단 `내 연구` 또는 `관심 학회·투고 관리`에서 학회·연도별 관심 항목을 설정합니다. 일정 보드의 관심 필터와 같은 저장값을 사용합니다.
- 논문 작업명과 목표 학회·연도를 선택해 투고 사이클을 만듭니다. 같은 학회에 제출하는 논문도 각각 관리할 수 있습니다.
- 준비 / 제출 / 리뷰·답변 / 채택·미채택 / 철회 / 발표·출판 상태는 직접 기록합니다. 마감이 지났다는 이유로 자동 완료하지 않습니다.
- 해당 에디션의 확인된 공식 날짜만 완료 체크 목록으로 표시합니다. 모든 학회의 모든 심사 단계가 수록된 것은 아니며, 다른 트랙·ARR 회차는 출처에서 확인해야 합니다.
- 개인 준비 목록, 연구 메모, 보관·보관 해제를 지원합니다.
- 개인 기록은 `localStorage`에만 저장하며 저장소나 서버로 전송하지 않습니다. 기기·브라우저·도메인 사이에는 자동 동기화하지 않습니다.
- JSON 백업 저장과 복원을 지원합니다. 복원은 기존 기록을 유지하며 동일 ID는 중복 추가하지 않습니다. 최대 200개 사이클, 사이클당 100개 개인 작업을 지원합니다.
- 공식 일정과 개인 상태를 분리해, 공식 마감이 변경돼도 메모와 체크 기록을 덮어쓰지 않습니다.

개인 기록 검증: `node --test scripts/test_personal.cjs` (5개), 날짜 수집 검증 15개와 함께 배포 시 실행합니다.

## 디자인

PRML 일정 대시보드의 정보 위계를 참고해 단계 배지, 공식 날짜, 큰 D-day를 한 행에 배치했습니다. 선택한 일정 옆에는 정확한 시각과 학회별 투고 과정이 연결됩니다. 은은한 다색 배경과 반투명 패널을 사용합니다. Korea AI Labs는 분야 분류만 참고했습니다.

## 로컬 미리보기

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

http://127.0.0.1:8765 에서 확인합니다. `index.html` 직접 열기도 가능합니다. Google Fonts 연결이 없으면 시스템 글꼴을 사용합니다.

## GitHub Pages 배포와 자동 갱신 활성화

1. 이 폴더 안의 파일을 GitHub 저장소 최상위에 업로드합니다. 숨김 폴더 `.github`도 포함합니다.
2. 기본 브랜치를 `main`으로 설정합니다.
3. **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다.
4. **Actions → Publish Paper Season → Run workflow**를 실행합니다.
5. **Settings → Actions → General → Workflow permissions**에서 저장소 데이터 커밋을 위한 쓰기 권한이 허용되어야 합니다. 조직 정책 / 브랜치 보호로 직접 push가 차단되면 워크플로가 실패하므로 저장소 정책에 맞는 PR 흐름으로 수정해야 합니다.

배포 후 `https://사용자명.github.io/저장소명/`에서 동작합니다. 이 저장소는 GitHub Actions로 배포합니다. 공개 주소: https://openprojectarchive.github.io/PaperSeason-Web/

워크플로는 **6시간 간격 (UTC 00:17 / 06:17 / 12:17 / 18:17)**, 수동 실행, `main` push 시 실행됩니다. GitHub 스케줄은 정시 실행을 보장하지 않으며 비활성 저장소에서는 중단될 수 있습니다. 화면의 마지막 실행 시각으로 동작 상태를 확인할 수 있습니다.

동작 순서: 공식 사이트 수집 → 검증 → 변경 데이터 커밋 → 같은 워크플로에서 Pages 배포. 봇의 push가 다른 워크플로를 다시 트리거할 필요가 없습니다. 비공개 키나 유료 API는 사용하지 않습니다.

## 자동화 범위

등록된 모든 본 학회는 메인 일정과 연결된 공식 CFP·저자 안내 페이지를 함께 확인합니다. 공식적으로 날짜가 확인된 단계만 저장하며, 공개된 단계와 명시된 TBA만 사용자에게 표시합니다. 심사·메타리뷰 작성 마감(리뷰어·AC)과 저자가 확인할 리뷰·메타리뷰 공개일을 구분합니다. 저자·기여자 등록, 체크리스트, 답변, 커밋, 결과, 최종본, 출판 동의, 저자 등록, 포스터·슬라이드·영상까지 단계별 수집 규칙을 적용합니다.

### 공식 날짜 수집과 범위

- 기존 ICML / ICLR / NeurIPS / CVPR / AISTATS 메인 표와 음성·로보틱스·의료영상 전용 수집기를 유지합니다. ICCV / ECCV 및 새 연도의 같은 형식에도 메인 표 규칙을 적용합니다.
- 나머지 본 학회도 표·목록의 명시된 단계와 날짜를 추출하고, 같은 공식 호스트의 CFP·저자 안내·투고 안내를 회차별로 최대 8페이지 확인합니다. 산업·데모·워크숍·특별 트랙의 일정을 본 학회에 섞지 않습니다.
- AAAI 메인 저자 일정, COSYNE 발표자 등록, SfN 정규/late-breaking 초록, CCN의 8쪽 논문과 2쪽 초록 트랙을 별도로 다룹니다.
- 모든 학회의 모든 공지를 이해하는 수집기는 아닙니다. 미지원 레이아웃, 날짜 미발표, 접속 실패, 연도 불일치, 출처 충돌을 숨기지 않고 출처 상태와 미확인 단계에 표시합니다. `synced`는 확인한 페이지의 지원 항목을 수집했다는 뜻이며 모든 단계가 완전하다는 뜻이 아닙니다.
- PDF, 로그인 뒤 공지, 외부 호스트 안내는 자동 해석하지 않습니다. 출처가 이동하면 공식 링크 또는 수집 규칙을 갱신해야 합니다.

### ARR 회차 연결

`https://aclrollingreview.org/dates`의 학회별 최종 ARR 제출일로 정확한 심사 회차를 연결합니다. 학회 개최 연도로 ARR 회차를 추정하지 않습니다. 기여자 등록, 리뷰 작성 마감, 답변 기간, 메타리뷰 공개, 회차 종료, 학회 커밋을 각각 저장합니다. 리뷰 작성 마감을 리뷰 공개일로 바꾸지 않습니다. 체크리스트 48시간·공저자 프로필 1주 규칙은 공식 문구가 있을 때에만 날짜로 계산하고 근거를 보존합니다.

공식 출처끼리 날짜가 다르면 양쪽 날짜·출처와 `needs_review`를 저장합니다. ARR 심사 회차의 일정은 ARR 공식 회차표의 값을 표시하면서 학회 CFP와의 차이도 함께 보여줍니다. 다른 종류의 날짜 충돌은 기존 확인값을 유지하며 재확인 대상으로 표시합니다. 한 페이지의 날짜만 확인되었다고 다른 페이지 오류를 정상으로 덮지 않습니다.

### 연도 전환

`lifecycle.discover`가 등록된 학회의 최신 등록 회차 이후의 다음 해(현재 기준 최대 2년 뒤)를 확인합니다. 공식 페이지에 연결된 새 회차 링크, 등록 출처의 연도별 URL 패턴, 연도 없는 공식 홈페이지를 조사합니다. 응답이 성공했다는 이유만으로 추가하지 않고 페이지 제목/주요 제목 또는 환영 배너에서 학회명과 새 연도를 확인해야 합니다. 다른 연도로 리다이렉트되거나 확인되지 않은 회차는 추가하지 않습니다.

새 회차는 별도 ID로 추가하며 이전 회차의 날짜·개최지·개인 관심 설정을 복사하지 않습니다. 발견 기록과 미확인 이유는 `data/discovery-status.json`에 남기고 UI에 마지막 확인 상태를 표시합니다. 기존 회차를 보존합니다. 새로운 도메인이 기존 공식 페이지에 연결되지 않았다면 수동 출처 등록이 필요합니다. 워크숍의 새 회차는 아래 ‘매년 바뀌는 워크숍 자동 수집’이 담당합니다.

### 날짜 변경

확인된 신규 날짜와 연장·앞당김은 `data/changes.json`에 출처·근거·감지 시각과 함께 기록합니다. 시각 없는 같은 날짜를 재수집해 이미 검증된 시각을 지우지 않습니다. 수집 실패나 단계 소실 시 기존 값을 유지하고 재확인 표시를 남깁니다.

### 저널 통합

현재 저널 기록은 없습니다. 수시 투고 저널은 투고처 정보로, 공식 고정 마감이 있는 특집호·공모는 회차별 일정으로 추가하는 정책입니다. 수시 투고에는 임의의 마감을 생성하지 않습니다.

### 오류 처리

- TBA, 연도 없는 날짜, 모호한 기간은 추측해서 채우지 않습니다.
- 정확한 시각이 없는 발표 날짜를 자정 또는 AoE 마감으로 바꾸지 않습니다.
- 기존 자동 필드가 사라지면 `needs_review`를 기록하고 이전 값을 유지합니다.
- 네트워크 오류 / 구조 변경 시 해당 출처의 기존 값을 보존하고, 실패 원인은 유지보수용 진단에 기록합니다.
- 스크립트와 nonce를 제외한 공개 텍스트를 비교해 무의미한 페이지 변경 감지를 줄입니다.
- 모든 일정과 변경 감지가 완전히 자동으로 해결되는 버전은 아닙니다. 어댑터 지원 범위 밖의 일정에는 추가 확인이 필요합니다.

## 워크숍

워크숍은 `kind: workshop`, `parent: NeurIPS`를 가진 독립적인 연도별 투고처입니다. 본 학회의 권장 제출일을 복사하지 않습니다. 각 워크숍의 자체 CFP에서 초록·논문·결과·최종본·개최일을 읽으며, 동일한 6시간 GitHub Actions 실행에서 갱신하고 연장 이력을 남깁니다. 본 학회/워크숍 필터, 관심 저장, 달력, 개인 사이클에 함께 연결됩니다.

수록 및 자동 추출 출처:

- Brain & Body FM: https://brainbodyfm-workshop.github.io/call-for-papers.html
- Robot Learning: https://www.robot-learning.ml/2026/submissions/
- OPT: https://opt-ml.org/index.html
- AI4Mat: https://sites.google.com/view/ai4mat/submissions 및 /schedule
- Climate Change AI: https://www.climatechange.ai/events/neurips2026

NeurIPS 공식 채택 목록: https://blog.neurips.cc/2026/08/10/announcing-the-neurips-2026-workshops/

위 5곳은 전용 규칙(`workshop_adapters.py`)으로 2026년 회차만 읽습니다. 루트 사이트가 2027년으로 바뀌면 2026년 날짜를 덮어쓰지 않고 수집 확인 상태를 남깁니다. 그 밖의 모든 워크숍과 다음 회차는 아래 자동 수집이 담당합니다.

### 매년 바뀌는 워크숍 자동 수집

`scripts/sync_catalog.py`가 6시간마다 네 단계를 실행합니다. 워크숍별 등록은 필요하지 않습니다.

1. **목록 발견** — 수록된 모든 본 학회에 대해 올해와 내년의 공식 채택 목록을 찾습니다(위성 행사 포함). NeurIPS·ICLR·ICML은 공식 블로그 검색에서 해당 연도의 발표 글을, 나머지는 `list`의 알려진 공식 주소를 확인하고, 없으면 `home`의 공식 홈페이지에서 워크숍 목록 링크를 찾습니다. 페이지가 학회명과 연도를 밝히지 않거나, 새 주소에 지난해 목록이 그대로 있으면 등록하지 않습니다. 새 학회는 `FAMILIES`에 한 줄로 추가합니다. 빠뜨리면 테스트가 실패합니다. 목록 형식별 읽기 규칙은 `scripts/workshop_lists.py`에 있습니다. 목록이 갑자기 절반 미만으로 줄면 오류로 보고 이전 목록을 유지합니다. OHBM·SfN·BCI Meeting·Winter BCI처럼 목록 주소가 알려지지 않은 학회는 홈페이지에 링크가 생기는지만 확인하며, 그때까지 ‘목록 발표를 기다리는 학회’로 표시합니다.
2. **공통 일정** — 목록 발표 전에는 학회의 Dates 페이지에서 워크숍 권장 제출일, 채택 통보 기한, 개최일을 읽어 `guidance`에 저장합니다. 개별 워크숍 마감으로 복사하지 않으며 화면에 ‘공통’으로 표시합니다.
3. **개별 날짜** — 각 워크숍 사이트와 같은 사이트의 CFP 페이지(최대 2개)를 `scripts/workshop_dates.py`의 공통 규칙으로 읽습니다.
4. **병합** — 워크숍의 주소나 제목이 바뀌어도 같은 회차 안에서 하나로 특정되면 기존 ID를 유지해 관심 표시와 변경 기록이 이어집니다. 바뀐 날짜는 `previous`와 `change_kind`로 남기고, 접속 실패나 단계 소실 시 마지막 확인값을 유지합니다. 끝난 회차는 다시 수집하지 않습니다.

날짜는 틀리게 보여주는 것보다 비워 두는 쪽을 택합니다. 다음은 수록하지 않습니다: 연도가 없는 날짜, 회차 범위를 벗어난 날짜(지난해 내용이 남은 사이트), 챌린지·공유 과제·데모·제안서 마감, 같은 이름으로 서로 다른 날짜가 적힌 경우, 결과 발표가 제출 마감보다 빠른 경우, 미확정(TBD) 개최일. JavaScript로만 그려지는 사이트와 이미지 속 날짜도 읽지 못합니다. 이때 화면에는 ‘마감일 확인 필요’와 공식 링크가 표시됩니다.

마감일이 없는 워크숍은 이유를 `missing`에 기록합니다: `no_site`(사이트 공개 전), `not_stated`(마감일을 찾지 못함), `conflict`(날짜가 서로 다름), `unreadable`(자동으로 읽을 수 없는 페이지), `unreachable`(접속 실패). 화면은 이유별로 한 번만 설명합니다. 연도가 없는 날짜는 페이지 제목이 해당 회차를 명시하고 개최일 기준으로 가능한 연도가 하나뿐일 때만 연도를 채웁니다.

### 제출 링크와 제출물

`scripts/submission.py`가 워크숍 사이트와 본 학회의 공식 페이지에서 제출 시스템 링크, 제출물 종류별 분량, 익명 심사 방식, 논문 양식을 읽어 `submission`에 저장합니다. 본 학회는 아직 남은 제출 단계가 있을 때만 `sync_dates.py`가 수집합니다.

- 링크는 `SYSTEMS`에 등록한 제출 시스템(OpenReview, CMT, Softconf, EasyChair, HotCRP, EDAS, PaperCept, 제출용 Google Forms)만 인정합니다. 주소에 다른 연도나 다른 학회가 적혀 있으면 버리고, 심사자 모집·공유 과제 링크는 제외합니다. 새 시스템은 `SYSTEMS`에 한 줄을 추가합니다.
- 같은 종류의 분량이 서로 다르게 적혀 있으면 표시하지 않습니다. 최종본에만 허용되는 추가 쪽수는 제출 분량으로 쓰지 않습니다.
- 확인된 제출 링크가 없으면 화면은 공식 안내 페이지로 연결합니다. 제출할 단계가 남지 않은 항목에는 제출 안내를 표시하지 않습니다. 화면 규칙은 `submission-ui.js`에 있습니다.

### 워크숍 화면

화면은 제출할 수 있는 워크숍만 펼쳐 보여주고 나머지는 접어 둡니다. 긴 제목은 `workshop-venues.js`의 `brief`가 주최 측 약칭이나 핵심 주제로 줄이며, 전체 제목은 둘째 줄에 표시합니다.

워크숍 분야는 제목의 단어로 정하고, 해당 단어가 없으면 상위 학회의 분야를 사용합니다. 탐색용 분류이며 공식 분류가 아닙니다. 지난 회차의 마감 분포는 참고 문구로만 보여주고 일정으로 만들지 않습니다.

`catalog.js`는 생성 파일입니다. 수집 없이 다시 만들려면 `python scripts/sync_catalog.py --render`를 실행합니다. 원문 근거(`evidence`)와 수집 상태는 `data/workshop-catalog.json`에 있습니다.

## 소스 수정

`data/conferences.json`이 원본입니다. `conferences.js`는 생성 파일입니다.

각 학회: `id`, `name`, `year`, `field`, `location`, `source`, `events`, `milestones`.

`milestones`는 `abstract`, `paper`, `supplement`, `reviews`, `rebuttal_start`, `rebuttal_end`, `discussion_end`, `meta`, `commitment`, `notification`, `camera`, `registration`, `poster`, `conference` 등을 키로 사용합니다. 전체 키는 `data/stages.json`을 참고하세요.

- `at`: 시간대 오프셋이 있는 ISO 시각 (예: `2027-01-22T23:59:00-12:00`)
- `on`: 시각 없는 공식 날짜 (예: `2026-12-16`)
- `date` / `end` / `zone`: 개최일 범위와 IANA 현지 시간대
- `source` / `evidence` / `checked`: 공식 URL, 추출 근거, 확인일
- 값이 없으면 미발표 또는 미확인입니다. 확인되지 않은 단계를 자동으로 ‘해당 없음’으로 취급하지 않습니다.

수동 JSON 변경 후 브라우저용 파일 재생성:

```powershell
python scripts/sync_dates.py --offline
```

온라인 수집 및 검증:

```powershell
python scripts/sync_dates.py
python -m unittest discover -s scripts -p 'test_*.py'
```

특정 출처만 실행:

```powershell
python scripts/sync_dates.py --only iclr27,icml27
```

## 한계 및 자료 기준

자료 최초 확인: 2026-12-03. 마지막 자동 확인은 `data/sync-status.json`에 기록합니다. 각 출처에서 정확한 시간을 공지하지 않은 경우 초 단위 카운트다운을 제공하지 않습니다. D-day는 표시 시간대의 달력 날짜 차이이고 정확한 시간 차이는 타이머를 따릅니다. 개최 기간과 날짜만 공개된 심사 일정은 각 공식 달력 날짜를 표시합니다.

ECCV는 2026년 기록이며 일정 보드의 ‘종료된 일정’에서 볼 수 있습니다. CNS*는 계산신경과학 학회로 Cognitive Neuroscience Society와 별개입니다. ACL 2027 제출일은 추가 공식 확인 대기 상태를 유지합니다. CCN의 8쪽 논문과 2쪽 초록 트랙을 구분합니다. 산업 트랙 / 워크숍 / 참가 지원 등 특수 단계는 현재 일부만 수록되거나 미확인입니다.

관심 학회는 현재 브라우저의 localStorage에 저장됩니다. 계정 동기화와 알림 발송은 포함하지 않습니다. 새 회차 발견에는 위 검증 규칙을 적용합니다.


## Official workshop directories

`sync_catalog.py` discovers each edition's accepted-workshop list and reads the deadlines published on every workshop's own site; see “매년 바뀌는 워크숍 자동 수집” above. No date or user progress is inherited by name similarity. A new entry's id is derived from parent conference, edition, official URL and title; `matched` then keeps the existing id when the same edition's workshop is only renamed or given a new address. A failed refresh retains the previous list and dates and marks its status. `workshop-venues.js` turns dated workshops into board, calendar and saved-venue entries on `workshops.html` and `all.html`.

The optional personal paper tracker is collapsed by default. Saving a venue immediately builds an edition-specific preparation sequence from verified milestones, with paper/decision/camera-ready dates emphasized. Preparation hints are general guidance; they are not venue-specific mandatory rules.


## Conference / workshop page separation

`index.html` uses `data-page="conferences"`; `workshops.html` uses `data-page="workshops"`; `all.html` uses `data-page="all"` and shows both. `all.html` is `index.html` with the workshop scripts added, so change both together (a test compares them). The tabs under the filters link the three pages and carry the filters and scroll position over. App event generation, topic counts, calendar, timeline, process selector and saved-venue plans are built from the current page's scoped venue list. They never combine workshops into the default conference board. The workshop catalog does not load on `index.html`. Personal paper forms were removed from the interface; existing browser-stored paper records are not deleted or read into the UI. The main page retains the original board and shared design.

## GitHub 작업 계정

현재 변경과 이후 데이터 갱신 커밋의 작성자 이름은 `Myeongjuuu`, 이메일은 `155465796+Myeongjuuu@users.noreply.github.com`을 사용합니다. 두 저장소의 워크플로도 이 이름으로 커밋합니다. 스케줄 실행과 push 인증은 저장소의 `GITHUB_TOKEN`을 사용하므로 Actions 실행 주체는 GitHub Actions일 수 있습니다. 사용자 개인 토큰을 저장소에 넣지 않습니다.

검증: `python -m unittest discover -s scripts -p 'test_*.py'`, `node --check app.js`, `node --check personal.js`, `node --test scripts/test_personal.cjs`. 새 회차·트랙 분리·ARR 연결·출처 충돌·부분 실패·이전 날짜 보존의 회귀 테스트를 포함합니다.

## README와 시간 표시

`README.md`는 영어, `README.ko.md`는 한국어이며 각 문서 상단의 링크로 전환합니다. 공식 시간대와 시각을 먼저 보여주고 한국어에서는 KST를 추가합니다. 달력 기준 시간대를 바꿔도 원래 공개 시각을 함께 확인할 수 있습니다. 공개된 시각은 수집 시 보존하며, 시각만 있고 시간대가 없는 값은 `local_time`으로 보존하고 정확한 타임스탬프를 만들지 않습니다. AAAI·IJCAI의 분야는 `AI`(인공지능 / Artificial Intelligence)입니다.

## 분야 정책

`scripts/venue_fields.py`에서 학회별 주 분야를 관리하고 수집 때 기존·새 회차에 일관되게 적용합니다. EMBC·BHI는 의공학, ISBI·MICCAI는 의생명 영상, BCI Meeting·Winter BCI는 BCI, SfN·OHBM은 신경과학, COSYNE·CNS*·CCN은 계산신경과학입니다. Brain & Body FM 워크숍도 계산신경과학에 둡니다.

AI for Science는 주제가 명확한 주요 학회의 워크숍·특별 트랙에 사용하며, 일반 의공학·영상 학회를 여기에 넣지 않습니다. 현재 해당 본 학회가 없어 메인 페이지 필터에는 나타나지 않습니다. 카테고리를 채우기 위해 확인되지 않은 학회·회차를 추가하지 않습니다. BHI 2026, BCI Meeting 2027, Winter BCI 2027은 공식 출처를 확인하여 수록했습니다.

## 관심 학회 선택 UI와 기본 보드

관심 학회는 기본 본문에 체크박스 전체를 펼치지 않습니다. `학회 추가`에서 네이티브 dialog를 열고 학회 이름·분야를 검색한 뒤 연도 버튼으로 선택합니다. 선택한 항목만 칩과 준비 계획으로 표시하며, 긴 전체 과정은 기본 접힘입니다. 기존 별표와 localStorage 저장 키를 유지하고 페이지별 학회/워크숍 범위를 유지합니다. 선택창은 키보드·Escape·닫기 버튼으로 조작할 수 있습니다.

일정 보드는 ‘다가오는 일정’과 ‘종료된 일정’을 나눠 보여줍니다. 다가오는 일정에는 미발표 회차가 포함되고 종료된 일정은 섞이지 않습니다. 종료된 일정은 실제 날짜의 연도를 고르면 월별로 묶어 최신순으로 표시하며(`schedule-ui.js`의 `archive`), 최근 3개월을 펼쳐 둡니다. 워크숍 페이지에서는 워크숍마다 한 줄로 표시합니다. ‘지난 일정 포함’은 학회 찾기와 달력에만 나타납니다.

## 공개 상태와 유지보수 진단의 분리

사용자용 공개 상태는 `schedule_states.py`에서 학회·회차의 공식 기록으로 생성합니다. 수집기 진단은 `data/sync-status.json`에 남기고 사용자 화면에서는 노출하지 않습니다. 모든 학회에 공통 레지스트리 전체 단계를 적용하지 않습니다. 명시된 TBA, 공개 날짜, 심사위원 일정, 공식 안내 참조를 구분합니다. 점검 결과는 [일정 상태 점검](schedule-status.md)을 참고하세요. 사용자 README에는 유지보수 진단이나 구현 정책을 넣지 않습니다.

## 포크 자동 동기화

`pages.yml`의 `mirror` 작업은 배포 뒤 `Myeongjuuu/PaperSeason-Web`의 `main`을 원본과 같은 커밋으로 옮깁니다. 병합 커밋을 만들거나 강제로 덮어쓰지 않으므로, 포크에 직접 커밋하면 동기화가 실패합니다. 인증에는 포크에 등록한 쓰기 가능한 Deploy key를 쓰고, 비밀 키는 원본 저장소의 Actions secret `FORK_DEPLOY_KEY`에 둡니다. secret이 없으면 동기화만 건너뜁니다. 수집·배포 작업은 원본 저장소에서만 실행됩니다.
