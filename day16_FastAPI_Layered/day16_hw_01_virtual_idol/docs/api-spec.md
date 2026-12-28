# 버추얼 아이돌 챗봇 최종 API 명세

검토를 마친 [HTML 명세](api-spec.html)를 기준으로 README 01절의 기능 11개를 정리했다.

## 공통 규칙

- 경로의 `{idol_number}`와 `{memory_number}`는 1 이상의 정수다. 일정 목록의 쿼리 값은 각각 생략할 수 있다.
- JSON 본문을 보낼 때 `Content-Type: application/json`을 쓴다. 아래 표에서 Bearer 토큰이 필요한 요청은 `Authorization: Bearer <access_token>` 헤더를 보낸다.
- 목록 응답은 `{"items": [...]}` 형태다. 항목이 없으면 `{"items": []}`를 돌려준다. `204`의 응답 본문은 비어 있다.
- 사진 주소는 API 서버를 기준으로 한 경로다. 예를 들어 `/profiles/my_idol.png`는 로컬 서버에서 `http://127.0.0.1:8000/profiles/my_idol.png`로 연다.
- 오류 응답은 `{"detail": "아이돌을 찾을 수 없습니다."}`처럼 짧은 한국어 문자열 하나를 담는다. `401`에는 `WWW-Authenticate: Bearer` 헤더를 함께 보낸다.
- 아이디, 닉네임, 일정 제목·종류, 메시지는 양끝 공백을 정리한다. 필수 문자열이 없거나, 비어 있거나, 공백만 있거나, 타입이 틀리면 `422`를 돌려준다. 로그인에서 입력한 비밀번호는 변경 없이 검증한다.

## 아이돌

`app/api/idols.py` · 접두 경로 `/idols`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/idols` | 아이돌 선택 목록을 아이돌 번호순으로 조회 | 누구나 | 입력 값 없음 | `items`의 각 항목에 `idol_number`, `name`, `image_url` | `200` 조회 성공 |
| GET | `/idols/{idol_number}` | 아이돌 한 명의 상세 프로필과 사진 주소 조회 | 누구나 | 경로에 `idol_number` | `idol_number`, `name`, `age`, `personality`, `speaking_style`, `world`, `look`, `likes`(문자열 배열), `catchphrase`, `image_url` | `200` 조회 성공, `404` 해당 아이돌 없음, `422` 번호 형식 오류 |

## 일정

`app/api/schedules.py` · 접두 경로 `/schedules`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/schedules` | 공개 일정을 시작 시각순으로 조회. 필터가 둘 다 있으면 두 조건을 모두 적용 | 누구나 | 선택 쿼리 `idol_number`(1 이상의 정수), `month`(실제 달을 나타내는 `YYYY-MM`) | `items`의 각 항목에 `schedule_number`, `idol_number`, `title`, `kind`, `starts_at`(한국 시각 `YYYY-MM-DDTHH:MM`) | `200` 조회 성공. 일치하는 일정이 없거나 필터의 아이돌이 없으면 빈 목록. `422` 번호 또는 달 형식 오류 |

## 회원

`app/api/auth.py` · 접두 경로 `/auth`

서버가 시작될 때 실습용 매니저 계정을 만든다. 팬과 매니저는 같은 주소로 로그인한다. 로그인 토큰은 60분 동안 유효하다.

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/auth/register` | 팬 계정 만들기 | 누구나 | JSON 본문에 필수 문자열 `username`, `password`, `nickname` | `nickname`, `role`(`fan`) | `201` 가입 성공, `409` 아이디 중복, `422` 필수 문자열 누락·빈 값·형식 오류 |
| POST | `/auth/login` | 로그인하고 토큰 받기 | 누구나 | JSON 본문에 필수 문자열 `username`, `password` | `access_token`, `token_type`(`bearer`) | `200` 로그인 성공, `401` 아이디 또는 비밀번호 불일치, `422` 필수 문자열 누락·빈 값·형식 오류 |
| GET | `/auth/me` | 토큰 주인의 닉네임과 역할 조회 | 로그인한 회원 | Bearer 토큰 | `nickname`, `role`(`fan` 또는 `manager`) | `200` 조회 성공, `401` 토큰 누락·오류·만료 |

## 대화

`app/api/chats.py` · 접두 경로 `/chats`

대화는 토큰의 회원과 선택한 아이돌 단위로 나눈다. 사진을 받지 못한 대화의 `image_url`은 `null`이다.

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/chats/{idol_number}/messages` | 선택한 아이돌에게 말을 보내고 답을 받아 대화 기록에 남김 | 로그인한 회원 | Bearer 토큰, 경로의 `idol_number`, JSON 본문의 필수 문자열 `message` | `reply`(문자열), `image_url`(사진 주소 또는 `null`) | `200` 대화 성공, `401` 토큰 누락·오류·만료, `404` 해당 아이돌 없음, `422` 번호 형식 오류 또는 메시지 누락·빈 값·형식 오류 |
| GET | `/chats/{idol_number}/messages` | 내 계정과 선택한 아이돌의 대화 및 받은 사진을 오래된 것부터 조회 | 로그인한 회원 | Bearer 토큰, 경로의 `idol_number` | `items`의 각 항목에 `message`, `reply`, `image_url`(사진 주소 또는 `null`) | `200` 조회 성공, `401` 토큰 누락·오류·만료, `404` 해당 아이돌 없음, `422` 번호 형식 오류 |

## 메모

`app/api/memories.py` · 접두 경로 `/memories`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| GET | `/memories` | 모든 아이돌이 내 계정에 남긴 메모 조회 | 로그인한 회원 | Bearer 토큰 | `items`의 각 항목에 `memory_number`, `idol_number`, `content` | `200` 조회 성공, `401` 토큰 누락·오류·만료 |
| DELETE | `/memories/{memory_number}` | 번호와 토큰의 주인이 일치하는 메모 삭제 | 로그인한 회원 | Bearer 토큰, 경로의 `memory_number` | 본문 없음 | `204` 삭제 성공, `401` 토큰 누락·오류·만료, `404` 메모가 없거나 다른 회원의 메모, `422` 번호 형식 오류 |

## 매니저

`app/api/manager.py` · 접두 경로 `/manager`

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/manager/schedules` | 아이돌 일정을 등록해 공개 일정 목록에 표시 | 로그인한 매니저 | Bearer 토큰, JSON 본문에 필수 `idol_number`(1 이상의 정수), `title`과 `kind`(문자열), `starts_at`(실제 한국 날짜·시각을 담은 `YYYY-MM-DDTHH:MM` 문자열) | `schedule_number`, `idol_number`, `title`, `kind`, `starts_at` | `201` 등록 성공, `401` 토큰 누락·오류·만료, `403` 매니저 권한 없음, `404` 해당 아이돌 없음, `409` 같은 아이돌·같은 시작 시각의 일정 중복, `422` 필수 값 누락·빈 값·타입 또는 날짜·시각 형식 오류 |

## 구현 시 지킬 사항

- 공통 인증 의존성에서 토큰으로 회원을 확인한다. 매니저 권한 검사는 매니저 라우터 전체에 적용한다. 대화와 메모의 소유자는 토큰으로 확인한다.
- 비밀번호는 해시로 저장한다. 응답에는 비밀번호, 비밀번호 해시, 잘못된 요청의 원문을 담지 않는다. 입력 검증 오류도 공통 `detail` 형식에 맞춘다.
- SQLite 연결은 요청마다 열고 닫는다. 모델과 에이전트는 서버 시작 시 준비한다. 아이디와 일정 중복은 동시에 등록 요청이 들어와도 한 건만 성공하도록 DB 제약으로 확인한다.
- 대화 요청은 로그인, 메시지 형식, 아이돌 존재 여부를 확인한 뒤 에이전트를 호출한다. 일정 답변은 DB의 일정을 근거로 하고, 실제로 저장한 사진의 주소만 돌려준다.
