# iRacing AI Assistant KR

iRacing 데이터를 직접 볼 수 있는 **AI 비서**. 말이나 글로 아무거나 물어보면 AI가 필요한 데이터를 꺼내 보고 대답해요.

> **English**: an AI assistant that reads your iRacing data. Ask anything by voice or text. Pick English on first start or in Settings.

제작: 서민수 (TRL Racing / TorqueLINE Racing) · Discord @chiyokokutsuki · iRacing Minsoo Seo

## 어떻게 동작하나
1. 질문: 글로 쓰거나, 🎤 버튼 · 단축키(F5) · 휠 버튼을 누르고 말하기
2. AI가 도구로 iRacing 데이터를 직접 읽음 (지금 상태, 순위표, 앞뒤 차, 내 랩 기록, 특정 차, 세션 정보, 텔레메트리 변수 아무거나)
3. 그 숫자로 계산해서 대답 (글 + 음성)

iRacing 데이터는 iRacing이 공식으로 제공하는 **텔레메트리 공유 메모리(iRacing SDK)** 로 읽어요. 게임 메모리를 직접 건드리지 않아요.

## 시작하기
1. [Releases](../../releases/latest)에서 zip을 받아 아무 폴더에 풀기
2. `iRacing_AI_Assistant.exe` 실행 → 언어 고르기
3. ⚙ 설정 → AI 키에 **Groq 무료 키** 넣기 (console.groq.com/keys, 카드 없이 가입)
4. iRacing을 켜고 물어보기

API 키는 비밀번호와 같아요. config.json을 다른 사람에게 보내지 마세요.

## 라이선스
개인 비상업적 사용만 가능, 무단 재배포 금지. 자세한 내용은 LICENSE.txt.
iRacing은 iRacing.com Motorsport Simulations, LLC의 상표이며, 이 프로그램은 iRacing과 관련이 없어요.
