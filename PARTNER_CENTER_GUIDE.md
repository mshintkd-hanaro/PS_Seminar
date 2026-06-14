# Partner Center — IAP 상품 등록 가이드

## Store 정보 (확정)
- Store ID: `9PJGQV55377D`
- PFN: `HANARO.HANAROJUDGEDOJANG_nwb0r6bnzmnae`
- URL: https://apps.microsoft.com/detail/9PJGQV55377D

---

## IAP 상품 2개 등록

Partner Center → HANARO JUDGE DOJANG → **Add-ons** → **Create add-on**

### 상품 1 — Professional

| 항목 | 값 |
|---|---|
| Product type | **Subscription** |
| Product ID | `hanaro_professional_1yr` |
| Display name | HANARO JUDGE — Professional |
| Price | $149.00 |
| Subscription period | **1 year** |
| Free trial | 없음 (또는 7일 선택 가능) |
| Description | Up to 15 judges on the same Wi-Fi network. |

### 상품 2 — Premium

| 항목 | 값 |
|---|---|
| Product type | **Subscription** |
| Product ID | `hanaro_premium_1yr` |
| Display name | HANARO JUDGE — Premium |
| Price | $299.00 |
| Subscription period | **1 year** |
| Free trial | 없음 |
| Description | Up to 100 judges on the same Wi-Fi network. |

---

## 등록 순서

1. Partner Center → 앱 선택
2. 왼쪽 메뉴 **Add-ons** 클릭
3. **Create add-on** → Product type: **Subscription** 선택
4. Product ID 입력 (위 정확한 값 사용 — 코드와 일치해야 함)
5. 가격/기간 설정
6. **Submit to the Store**

> ⚠️ Product ID는 한 번 설정하면 변경 불가. 코드의 값과 정확히 일치해야 함:
> - `hanaro_professional_1yr`
> - `hanaro_premium_1yr`

---

## 앱 제출 시 필요한 스크린샷

Microsoft Store 심사용 (1280×800 또는 1920×1080):

1. **Setup 화면** — Session Type 선택 + 선수 입력
2. **Operator 화면** — 경기 진행 중
3. **Display 화면** — 채점 + Lineup
4. **Ceremony 화면** — 시상대 + 불꽃놀이
5. **Judge 앱 화면** — 모바일에서 점수 입력

---

## 앱 설명문 (Store listing)

### 영문 (en-US)
```
HANARO JUDGE DOJANG — Professional Taekwondo Poomsae Scoring System

Run a complete poomsae judging system entirely on your local Wi-Fi network.
No internet connection required during competition.

HOW IT WORKS:
• Start the app on a Windows PC
• Judges connect from any phone or tablet via QR code
• Operator manages the competition flow
• Live display screen shows scores and rankings

PLANS:
• Free — 2 judges (no time limit)
• Professional — 15 judges ($149/year)
• Premium — 100 judges ($299/year)

FEATURES:
• Blind scoring (scores hidden until finalized)
• Live rankings sidebar
• Award ceremony with podium and fireworks
• Printable QR cards for judges
• Division save/load
• Excel & CSV score reports
• Deep Training and Judge Seminar modes
• Fully offline — no cloud, no subscription servers
```

### 한국어 (ko-KR)
```
HANARO JUDGE DOJANG — 태권도 풍새 심판 채점 시스템

로컬 Wi-Fi 네트워크에서 완전한 풍새 심판 채점 시스템을 운영하세요.
대회 중 인터넷 연결이 필요 없습니다.

사용 방법:
• Windows PC에서 앱 시작
• 심판은 QR 코드로 스마트폰/태블릿에서 연결
• 오퍼레이터가 경기 진행 관리
• 디스플레이 화면에 실시간 점수와 순위 표시

플랜:
• 무료 — 심판 2명 (기간 제한 없음)
• Professional — 심판 15명 ($149/년)
• Premium — 심판 100명 ($299/년)
```

---

## 심사 주의사항

Microsoft Store 심사에서 자주 거부되는 항목:

1. **Port 80 사용** → `Package.appxmanifest`에 `runFullTrust` 권한 포함됨 ✓
2. **네트워크 서버 실행** → `privateNetworkClientServer` 권한 포함됨 ✓
3. **스크린샷 누락** → 최소 1장 필요 (4장 권장)
4. **Privacy Policy** → 필요시 작성 (개인정보 수집 없으면 간단하게 가능)

### Privacy Policy (간단 버전)
```
HANARO JUDGE DOJANG does not collect, store, or transmit any personal data.
All data remains on the local network and the host computer.
No internet connection is required or used during normal operation.
```
