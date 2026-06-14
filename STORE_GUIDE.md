# HANARO JUDGE DOJANG — Microsoft Store 등록 가이드

## 전체 흐름

```
[1] 개발 PC에서 빌드
        ↓
[2] 코드 서명 인증서 취득
        ↓
[3] MSIX 패키지 생성 + 서명
        ↓
[4] Partner Center 등록
        ↓
[5] Store 심사 → 출시
```

---

## [1] 빌드 환경 준비

### 필요한 것
- Windows 10/11 (64-bit)
- Python 3.10+ — https://python.org
- MSIX Packaging Tool — Microsoft Store에서 무료 설치
- Windows SDK (makecert, signtool 포함) — Visual Studio 설치 시 자동 포함

### 빌드 실행
```bat
cd msix_package
build.bat
```

출력: `build\msix_layout\` 폴더

---

## [2] 코드 서명 인증서

Microsoft Store 앱은 **코드 서명 인증서**가 필요합니다.

### 옵션 A — 테스트용 자체 서명 (개발/테스트만)
```powershell
# PowerShell (관리자)
New-SelfSignedCertificate -Type Custom -Subject "CN=TigersBB" `
  -KeyUsage DigitalSignature -FriendlyName "HanaroJudge" `
  -CertStoreLocation "Cert:\LocalMachine\My" `
  -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
```

### 옵션 B — 상용 인증서 (Store 제출 필수)
신뢰할 수 있는 CA 구매:
- **DigiCert** — $474/년 (가장 빠른 심사)
- **Sectigo** — $199/년
- **GlobalSign** — $249/년

> ⚠️ Store에 제출할 때는 반드시 CA 발급 인증서 필요

---

## [3] MSIX 패키지 서명

```bat
:: signtool은 Windows SDK에 포함
"C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe" ^
  sign /fd SHA256 /a /f "your_cert.pfx" /p "cert_password" ^
  "build\HANARO_JUDGE_DOJANG.msix"
```

### MSIX Packaging Tool 사용 (GUI 방법)
1. Microsoft Store에서 **MSIX Packaging Tool** 설치
2. 실행 → "Create package from this computer"
3. Package info 입력:
   - Package name: `TigersBB.HanaroJudgeDojang`
   - Package version: `1.0.0.0`
   - Publisher: `CN=TigersBB` (인증서와 일치해야 함)
4. `build\msix_layout\` 폴더 지정
5. 서명 → `.msix` 파일 생성

---

## [4] Partner Center 등록

### 계정 준비
1. https://partner.microsoft.com 접속
2. Microsoft 계정으로 로그인
3. 개발자 등록비: **$19 (일회성)**

### 앱 등록
1. **앱 이름 예약**: "HANARO JUDGE DOJANG"
2. **가격 설정**:
   - 앱 자체: Free (기본 Free 플랜 포함)
   - Professional / Premium: 추후 In-App Purchase 추가
3. **스토어 등록 정보**:

```
앱 이름:      HANARO JUDGE DOJANG
설명 (영문):  Professional Taekwondo Poomsae judge scoring system.
              Runs a local Wi-Fi server — judges score from any device
              on the same network. No internet required.
              Free plan: 2 judges. Professional: 15 judges. Premium: 100 judges.

카테고리:     Sports > Other
연령 등급:    Everyone
가격:         Free
```

4. **스크린샷** 필요 (최소 1장, 권장 4장):
   - Setup 화면
   - Operator 화면
   - Display 화면 (시상식)
   - Judge 앱 화면

5. **키워드**: taekwondo, poomsae, judge, scoring, martial arts, 태권도, 풍새

---

## [5] Port 80 문제

Windows Store 앱은 포트 80 바인딩에 제한이 있을 수 있습니다.

### 해결 방법
`server.py`에서 포트를 **8080**으로 변경하거나,
런처에서 관리자 권한 요청:

```xml
<!-- Package.appxmanifest에 추가 -->
<rescap:Capability Name="runFullTrust" />
```

이미 `Package.appxmanifest`에 포함되어 있습니다.

---

## [6] 파일 구조 최종 확인

```
msix_package/
├── build.bat                  ← 빌드 실행
├── launcher.py                ← GUI 런처
├── hanaro.spec                ← PyInstaller 스펙
├── version_info.txt           ← EXE 파일 속성
├── Package.appxmanifest       ← MSIX 메타데이터
├── generate_icons.py          ← 아이콘 생성
└── assets/
    ├── source_icon.png        ← 여기에 로고 넣기 (1024×1024)
    ├── icon.ico               ← 자동 생성
    ├── icon_44.png            ← 자동 생성
    ├── icon_150.png           ← 자동 생성
    ├── icon_310.png           ← 자동 생성
    ├── icon_310x150.png       ← 자동 생성
    ├── icon_StoreLogo.png     ← 자동 생성
    └── splashscreen.png       ← 자동 생성
```

---

## 체크리스트

- [ ] `assets/source_icon.png` 로고 이미지 준비 (1024×1024 PNG)
- [ ] `generate_icons.py` 실행 → 아이콘 생성
- [ ] `build.bat` 실행 → EXE + MSIX 레이아웃 생성
- [ ] 코드 서명 인증서 취득
- [ ] MSIX Packaging Tool로 패키지 + 서명
- [ ] Partner Center 개발자 계정 ($19)
- [ ] 스크린샷 4장 준비
- [ ] Partner Center에 업로드 → 심사 제출

---

## 예상 일정

| 단계 | 소요 시간 |
|---|---|
| 빌드 + 패키징 | 1–2시간 |
| 코드 서명 인증서 취득 | 1–5 영업일 |
| Partner Center 등록 | 30분 |
| Microsoft 심사 | 3–7 영업일 |

---

문의: tigersbb.com/hanaro · 253-900-1004
