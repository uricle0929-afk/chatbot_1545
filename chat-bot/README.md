# 뉴스 요약 챗봇

키워드로 구글 뉴스 검색 + **Gemini AI 요약·대화** + 키워드·뉴스 저장.

## 기능

1. **키워드로 구글 뉴스 검색** (한국어 기준, 최대 10건)
2. **Gemini로 뉴스 요약** — 가져온 뉴스를 AI가 2~3문단으로 요약
3. **수집한 뉴스와 대화** — "이 뉴스에서 가장 중요한 내용은?" 등 질문에 Gemini가 답변
4. **키워드·뉴스 저장** — 검색 키워드와 수집한 뉴스·요약을 서버에 저장하고 목록에서 관리

---

## ⭐ Python 없이 실행 (권장)

**설치 없이** 브라우저만 있으면 됩니다.

1. **`index.html`** 파일을 더블클릭하여 브라우저에서 엽니다.
2. 검색창에 키워드를 입력하고 **검색** 버튼을 누릅니다.

- 뉴스 데이터는 CORS 프록시를 통해 구글 뉴스 RSS에서 가져옵니다.
- **파일을 직접 열었을 때** 일부 브라우저는 보안상 네트워크 요청을 막을 수 있습니다. 그럴 경우 아래 방법을 사용하세요.

### 🌐 서버 주소 받기 (start-server.bat 없이 접속)

**배포**하면 어디서든 접속 가능한 웹 주소를 받을 수 있습니다. 로컬 서버를 켤 필요 없이 브라우저에서 그 주소만 열면 됩니다.

| 방법 | 받는 주소 예시 | 설명 |
|------|----------------|------|
| **Netlify** | `https://이름-123.netlify.app` | [app.netlify.com](https://app.netlify.com) → Deploy manually → 프로젝트 폴더 드래그 |
| **GitHub Pages** | `https://아이디.github.io/저장소이름/` | 저장소에 올린 뒤 Settings → Pages → Branch에서 배포 |
| **Vercel** | `https://프로젝트.vercel.app` | [vercel.com](https://vercel.com) → 폴더 또는 저장소 연결 |

자세한 단계는 **`DEPLOY.md`** 를 참고하세요.

### 웹서버로 실행 (로컬 주소)

**`start-server.bat`** 을 더블클릭하면 로컬 웹서버가 켜지고 브라우저가 자동으로 열립니다.

- **웹서버 주소**: `http://localhost:8080`
- Python 또는 Node.js가 있으면 자동으로 서버를 띄우고, 위 주소를 브라우저에서 엽니다.
- 서버를 끄려면 해당 창에서 **Ctrl+C** 를 누르세요.

---

## Python으로 서버 실행 (요약·대화·저장 사용)

**Gemini 요약·대화·저장** 기능을 쓰려면 Flask 서버를 띄우고 **Gemini API 키**를 설정해야 합니다.

### 1. API 키 설정 (로컬)

1. [Google AI Studio](https://aistudio.google.com/apikey)에서 API 키 발급
2. 프로젝트 폴더에 **`.env`** 파일을 만들고 다음 한 줄 추가:
   ```env
   GEMINI_API_KEY=여기에_발급받은_키_입력
   ```
3. `.env.example`을 복사해 `.env`로 이름 바꾼 뒤 `GEMINI_API_KEY` 값만 넣어도 됩니다.
4. **`.env` 파일은 절대 Git/Vercel에 올리지 마세요.** (이미 `.gitignore`·`.vercelignore`에 포함됨)

### 1-1. Vercel 웹 배포 시 API 키 (환경 변수)

- Vercel 대시보드 → 프로젝트 → **Settings** → **Environment Variables**
- 이름: `GEMINI_API_KEY`, 값: (발급받은 키)
- **코드·프론트엔드에는 API 키를 넣지 않습니다.** 서버(백엔드)에서만 환경 변수로 읽습니다.

### 2. 실행

```bash
pip install -r requirements.txt
python app.py
```

브라우저에서 **http://localhost:5000** 접속.  
(또는 `run.bat` 더블클릭)

- **API**: `POST /api/news` (검색+요약), `POST /api/chat` (뉴스 대화), `GET·POST /api/saved` (저장 목록·저장)

## 기술 스택

- **Python 없이**: 단일 HTML + JavaScript, CORS 프록시로 뉴스만 조회 (요약·대화·저장 불가)
- **Python 사용 시**: Flask, feedparser, **google-generativeai (Gemini)**, 저장은 `data/saved.json`
