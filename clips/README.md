# 🎬 네이버 클립·릴스 공개 직링크 (`clips/`)

네이버 클립(버드/네비)이 직접 받을 수 있도록 영상 원본과 커버 이미지를 GitHub Pages 공개 직링크로 올려 두는 곳입니다.
AI 사무실(`woori-ai-office.html`)의 **🎬 네이버 클립** 탭이 이 폴더의 `index.json`을 읽어 카드를 그리고, 카드의 `네비 클립 지시문 복사` 버튼이 공개 직링크가 들어간 지시문을 만들어 줍니다.

## 폴더 구조

```
clips/
  index.json                     편별 메타데이터 배열 (최신 편이 위)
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
| `video_url` | 영상 직링크 경로 (`clips/<slug>/final.mp4`) |
| `cover_url` | 커버 직링크 경로 (`clips/<slug>/cover.jpg`) |
| `blog_url` | 연결된 네이버 블로그 발행 글 주소 |
| `description` | 클립 설명 (문단은 빈 줄로 구분) |
| `hashtags` | 해시태그 배열 (`#` 포함) |
| `status` | `ready`(공개 준비 완료) · `draft`(준비 중) · `done`(발행 완료) |

새 편을 올릴 때는 폴더를 만들고 `final.mp4`·`cover.jpg`를 넣은 뒤, `index.json` 배열 맨 위에 항목을 하나 추가하고 커밋·푸시합니다.

## 운영 규칙 (저장소 용량 관리)

- GitHub Pages 저장소 용량을 아끼기 위해 **최근 5~10편만 유지**합니다.
- 오래된 편의 `final.mp4`는 네이버 클립에 발행이 끝났거나 보관 기간이 지나면 폴더째 삭제하고, 같은 편의 `index.json` 항목도 함께 내립니다. (커버 `cover.jpg`는 용량이 작으니 필요하면 남겨 둬도 됩니다.)
- 영상 한 편이 25~30MB 정도이므로 10편을 넘기지 않는 것이 기준입니다.
- GitHub 단일 파일 100MB 제한이 있으므로 그보다 큰 원본은 올리지 않습니다.
