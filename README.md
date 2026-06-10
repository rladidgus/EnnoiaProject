# 베프

베프는 관광 약자와 동행자를 위한 배리어프리 장소 추천 서비스입니다.

사용자가 기준 장소와 조건을 선택하면 Kakao Map으로 기준 좌표를 확인하고, Ennoia 에이전트와 백엔드 Tool API가 한국관광공사 무장애/반려동물 데이터를 조회합니다. 이후 장소별 접근성 점수, 방문 적합도, 엘리베이터/장애인 화장실/경사로/유모차/반려동물 상태, 방문 전 확인사항을 카드 형태로 제공합니다.

현재 서비스는 A 지점에서 B 지점까지의 이동 경로 판정이 아니라, 기준 장소 주변에서 조건에 맞는 방문 가능 장소를 추천하는 구조입니다.

## 프로젝트 구조

```text
EnnoiaProject/
├─ backend/
│  ├─ app/
│  │  ├─ api/routes/       # FastAPI Tool API 라우터
│  │  ├─ core/             # 환경설정
│  │  ├─ schemas/          # 요청/응답 스키마
│  │  ├─ services/         # 정규화, 점수 계산 로직
│  │  └─ tools/            # 외부 API 클라이언트
│  ├─ tests/               # 백엔드 테스트
│  └─ pyproject.toml
├─ frontend/
│  └─ barrier-free/
│     ├─ src/
│     │  ├─ app/           # Next.js App Router
│     │  ├─ components/    # 대시보드/챗봇 UI
│     │  ├─ lib/           # 프론트 타입/유틸
│     │  └─ types/         # 대시보드 응답 타입
│     ├─ public/
│     └─ package.json
├─ docs/                   # 정책/테스트 문서
└─ scripts/
```

## 실행 방법

### 1. 백엔드 실행

```bash
cd /Users/gim-yanghyeon/Documents/EnnoiaProject/backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

백엔드 기본 주소:

```text
http://127.0.0.1:8000
```

상태 확인:

```text
http://127.0.0.1:8000/health
```

### 2. 백엔드 가상 배포 주소 실행

Ennoia API 커넥터에서 로컬 백엔드를 호출하려면 tunnelmole을 실행합니다.

```bash
cd /Users/gim-yanghyeon/Documents/EnnoiaProject
npx tunnelmole 8000
```

출력된 HTTPS 주소를 Ennoia API 커넥터 5개에 반영합니다.

```text
https://현재주소.tunnelmole.net/tools/location/resolve
https://현재주소.tunnelmole.net/tools/barrier-free/search
https://현재주소.tunnelmole.net/tools/barrier-free/detail
https://현재주소.tunnelmole.net/tools/pet-tour/detail
https://현재주소.tunnelmole.net/tools/accessibility/score
```

### 3. 프론트엔드 실행

```bash
cd /Users/gim-yanghyeon/Documents/EnnoiaProject/frontend/barrier-free
npm run dev
```

프론트 기본 주소:

```text
http://localhost:3000
```

## 주요 기능

- Kakao Map/Places 기반 기준 장소 좌표 획득
- 기준 장소 주변 배리어프리 장소 검색
- 장애인 화장실, 엘리베이터, 경사로, 유모차 대여, 반려동물 동반 조건 판정
- 접근성 점수와 방문 적합도 표시
- 점수 높은 순으로 추천 카드 정렬
- 정보가 부족한 항목은 `확인 필요`로 표시

