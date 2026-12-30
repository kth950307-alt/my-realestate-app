# 🎬 네이버 클립·릴스 공개 직링크 (`clips/`)

네이버 클립(버드/네비)이 직접 받을 수 있도록 영상 원본과 커버 이미지를 GitHub Pages 공개 직링크로 올려 두는 곳입니다.
AI 사무실(`woori-ai-office.html`)의 **🎬 네이버 클립** 탭이 이 폴더의 `index.json`을 읽어 카드를 그리고, 카드의 `네비 클립 지시문 복사` 버튼이 공개 직링크가 들어간 지시문을 만들어 줍니다.

## 폴더 구조

```
clips/
  index.json                     편별 메타데이터 배열 (최신 편이 위)
  2026-12-28-dingtian-reel/
    final.mp4                    영상 원본 (1080×1920 세로, 28.8초, 18,648,652 bytes)
    cover.jpg                    커버 이미지 (1080×1920, 354,418 bytes)
    naver_clip.txt               네이버 클립 원고 원문 (제목·설명·태그)
    insta_caption.txt            인스타 캡션 원문
  2026-12-22-mirinae9/
    final.mp4                    영상 원본 (1080×1920 세로, 35.8초, 27,237,917 bytes)
    cover.jpg                    커버 이미지 (1080×1920, 630,034 bytes)
```

공개 주소는 저장소 루트 기준 상대 경로를 붙이면 됩니다.
예: `https://kth950307-alt.github.io/my-realestate-app/clips/2026-12-22-mirinae9/final.mp4`

## index.json 필드

| 필드 | 내용 |
| --- | --- |
| `slug` | 편 식별자이자 폴더 이름 (`YYYY-MM-DD-이름`) |
| `title` | 클립 제목 |
| `created_at` | 제작일 (`YYYY-MM-DD`) |
| `duration_sec` | 영상 길이(초) |
| `size_bytes` | 클립 폴더(영상·커버·원고) 전체 용량(byte) — 10건 상한 배지 계산용 (없으면 25MB로 추정) |
| `video_url` | 영상 직링크 경로 (`clips/<slug>/final.mp4`) |
| `cover_url` | 커버 직링크 경로 (`clips/<slug>/cover.jpg`) |
| `blog_url` | 연결된 네이버 블로그 발행 글 주소 |
| `description` | 클립 설명 (문단은 빈 줄로 구분) |
| `hashtags` | 해시태그 배열 (`#` 포함) |
| `status` | `ready`(공개 준비 완료) · `draft`(준비 중) · `done`(발행 완료) |
| `naver_clip` | `naver_clip.txt` 원문 (제목·설명·태그 전체, `📋 클립 원고 복사` 버튼이 복사) |
| `insta_caption` | `insta_caption.txt` 원문 (`📋 인스타 캡션 복사` 버튼이 복사) |
| `naver_clip_url` | `naver_clip.txt` 직링크 경로 (`clips/<slug>/naver_clip.txt`) |
| `insta_caption_url` | `insta_caption.txt` 직링크 경로 (`clips/<slug>/insta_caption.txt`) |
| `drive_folder_id` | 원본 드라이브 폴더 ID |
| `drive_url` | 원본 드라이브 폴더 주소 (`https://drive.google.com/drive/folders/<ID>`, `↗ 드라이브 원본` 버튼) |

새 편을 올릴 때는 폴더를 만들고 `final.mp4`·`cover.jpg`·`naver_clip.txt`·`insta_caption.txt`를 넣은 뒤, `index.json` 배열 맨 위에 항목을 하나 추가하고 커밋·푸시합니다.

## AI 사무실 🎬 네이버 클립 탭 (2026-12-28 개편)

- 탭 상단 접이식 **PC 업로드 가이드** (`<details>`): [클립 크리에이터 웹 열기](https://clipcreators.naver.com/web) · 4단계 · 설정 4가지 · PC 예약/초안 주의.
- 카드마다 **⬇ 영상 받기** (`<a download="<slug>.mp4">`) · **⬇ 커버 받기** (`<slug>-cover.jpg`) · **📋 클립 원고 복사** · **📋 인스타 캡션 복사** · **↗ 드라이브 원본** 버튼.
- **✅ 발행완료** 토글(localStorage `woori_clip_published_v1`)을 누르면 카드가 미발행 아래로 정렬되고 흐리게(0.5) 표시됩니다. 한 번 더 누르면 복구. 탭 상단 **미발행만 / 전체** 필터로 나눠 볼 수 있습니다.

## 10건 상한 · 정리 도우미 (2026-12-30 추가)

- 탭 상단 **상한 배지**가 `현재 건수 / 10건 · 약 164MB`와 상한 도달(10건)·임박(8건 이상) 경고를 띄웁니다. 용량은 `size_bytes` 합산입니다.
- 접이식 **🧹 클립함 정리 도우미**에서 오래된 클립을 체크하면 폴더별 드라이브 원본 링크(`drive_url`, 없으면 "미등록" 안내)를 확인하고, **📋 정리 명령·요청문 복사**로 로컬·깃허브 정리 절차 텍스트를 복사할 수 있습니다.
- 이 화면은 **실제 파일을 지우지 않습니다**. 삭제 후보 목록만 정리합니다.

## 운영 규칙 (저장소 용량 관리)

- GitHub Pages 저장소 용량을 아끼기 위해 **최근 5~10편만 유지**합니다.
- 오래된 편의 `final.mp4`는 네이버 클립에 발행이 끝났거나 보관 기간이 지나면 폴더째 삭제하고, 같은 편의 `index.json` 항목도 함께 내립니다. (커버 `cover.jpg`는 용량이 작으니 필요하면 남겨 둬도 됩니다.)
- 영상 한 편이 25~30MB 정도이므로 10편을 넘기지 않는 것이 기준입니다.
- GitHub 단일 파일 100MB 제한이 있으므로 그보다 큰 원본은 올리지 않습니다.
