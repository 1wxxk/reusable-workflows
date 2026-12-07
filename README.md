# Reusable Workflows

> [!IMPORTANT]
> 이 저장소는 보관(아카이브)되었습니다. 공통 워크플로는 [1wxxk/github-workflows](https://github.com/1wxxk/github-workflows)에서 관리합니다. 기존 커밋 SHA로 고정한 `uses:` 참조는 계속 동작하지만 갱신되지 않으므로 새 저장소의 검증된 SHA로 옮겨 주세요.

**GitHub 저장소마다 반복하던 CI/CD, 코드 품질 검사, 보안 검사, 릴리스 설정을 한곳에서 관리합니다.**

프로젝트에 필요한 워크플로만 호출하면 동일한 검증 절차를 재사용할 수 있습니다. 개인 프로젝트부터 팀 프로젝트, 실제 운영 서비스까지 규모에 맞게 조합하는 것을 목표로 합니다.

[릴리스](https://github.com/1wxxk/reusable-workflows/releases) · [실행 기록](https://github.com/1wxxk/reusable-workflows/actions) · [워크플로 소스](.github/workflows)

## 목차

- [전체 구조](#전체-구조)
- [빠른 시작](#빠른-시작)
- [지원 기술 스택](#지원-기술-스택)
- [워크플로 목록](#워크플로-목록)
- [프로젝트별 구성 예시](#프로젝트별-구성-예시)
- [릴리스 및 배포](#릴리스-및-배포)
- [이슈와 PR 관리](#이슈와-pr-관리)
- [보안 및 운영 정책](#보안-및-운영-정책)

## 전체 구조

```mermaid
flowchart TD
    A["개별 프로젝트"] --> B["Push / Pull Request"]
    B --> C["공통 워크플로 호출"]
    subgraph Checks["필요한 검사를 병렬 실행"]
        D["빌드 · 테스트 · 커버리지"]
        E["코드 품질 · 워크플로 검사"]
        F["비밀정보 · 의존성 · 취약점 검사"]
    end
    C --> D
    C --> E
    C --> F
    D --> G["필수 검사 확인"]
    E --> G
    F --> G
    G --> H["PR 병합"]
    H --> I["릴리스 · 이미지 발행 · 배포"]
    J["정기 감사"] --> K["Scorecard · OSV · Trivy"]
```

위 그림은 권장 구성입니다. 실제 검사와 병합 차단 여부는 각 프로젝트의 호출 워크플로 및 Ruleset 설정에 따라 달라집니다. 릴리스와 배포는 별도로 활성화해야 합니다.

## 빠른 시작

별도의 자동화 서버를 설치할 필요가 없습니다. GitHub Actions를 사용하는 저장소에서 `workflow_call`을 지원하는 파일을 호출하면 됩니다.

예를 들어 Spring Boot 프로젝트의 `.github/workflows/ci.yml`에 다음 내용을 추가합니다.

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  ci:
    uses: 1wxxk/reusable-workflows/.github/workflows/ci.yml@05b6cf45015dfe50374b80e2a64bd594d031699e
    with:
      stack: gradle
      java-version: '21'

  security:
    uses: 1wxxk/reusable-workflows/.github/workflows/security.yml@05b6cf45015dfe50374b80e2a64bd594d031699e
```

1. 프로젝트에 맞게 `stack`과 언어 버전을 지정합니다.
2. PR을 생성하고 Actions에서 빌드·테스트 및 보안 검사 결과를 확인합니다.
3. 기본 브랜치에서도 검사가 정상적으로 보고되는지 확인한 후 GitHub Ruleset에 필요한 검사 이름을 등록합니다.

예제는 확인된 커밋 SHA를 고정해서 사용합니다. 업데이트할 때는 [릴리스](https://github.com/1wxxk/reusable-workflows/releases)와 변경 내용을 확인한 후 새 SHA로 교체하세요. 기존 호출 프로젝트의 버전은 자동으로 변경되지 않습니다.

## 지원 기술 스택

| 기술 스택 | `stack` | 기본 실행 환경 | 빌드 및 테스트 |
| --- | --- | --- | --- |
| Node.js | `node` | Node 24 | `npm ci`, 선택적 lint, test, build |
| Java / Gradle | `gradle` | Temurin 21 | `./gradlew build`, 선택적 integrationTest |
| Java / Maven | `maven` | Temurin 21 | Maven Wrapper 또는 `mvn verify` |
| Rust | `rust` | Runner의 Rust toolchain | fmt, clippy, test, build |
| Python | `python` | Python 3.12 | 의존성 설치 및 pytest |

루트 디렉터리에 위치한 프로젝트를 기준으로 설계했습니다. 모노레포, 데스크톱 GUI 빌드, 별도 시스템 의존성이 필요한 프로젝트는 전용 워크플로를 구성하세요.

<details>
<summary><strong>CI 옵션 및 커버리지 설정</strong></summary>

| 입력값 | 기본값 | 설명 |
| --- | --- | --- |
| `stack` | 필수 | 위 표의 기술 스택 |
| `node-version` | `24` | Node.js 버전 |
| `java-version` | `21` | Java 버전 |
| `python-version` | `3.12` | Python 버전 |
| `gradle-integration` | `false` | 별도 Gradle `integrationTest` 실행 |
| `coverage-min` | `0` | 최소 라인 커버리지(0~100 정수, 0은 비활성화) |

실서비스에서 Gradle 통합 테스트와 커버리지 기준을 적용하는 예시:

```yaml
jobs:
  ci:
    uses: 1wxxk/reusable-workflows/.github/workflows/ci.yml@05b6cf45015dfe50374b80e2a64bd594d031699e
    with:
      stack: gradle
      gradle-integration: true
      coverage-min: 70
```

`integrationTest`와 JaCoCo XML 리포트는 프로젝트에서 먼저 설정해야 합니다. 다른 기술 스택도 아래 경로의 리포트를 생성할 수 있어야 합니다.

| 스택 | 커버리지 리포트 | 준비 사항 |
| --- | --- | --- |
| Node.js | `coverage/lcov.info` | `npm run test:coverage` 스크립트 |
| Gradle | `build/reports/jacoco/test/jacocoTestReport.xml` | JaCoCo 및 XML 출력 활성화 |
| Maven | `target/site/jacoco/jacoco.xml` | verify 단계의 JaCoCo 리포트 |
| Rust | `coverage.lcov` | cargo-llvm-cov 사용 |
| Python | `coverage.xml` | pytest-cov 사용 |

리포트가 없거나 비어 있거나 기준에 미달하면 CI가 실패합니다.

</details>

## 워크플로 목록

### 빌드 · 코드 품질

| 워크플로 | 역할 |
| --- | --- |
| [ci.yml](.github/workflows/ci.yml) | 언어별 빌드, 테스트, 커버리지 |
| [sonar.yml](.github/workflows/sonar.yml) | SonarQube 코드 품질 분석 |
| [workflow-quality.yml](.github/workflows/workflow-quality.yml) | actionlint 문법 검사 및 zizmor 고위험 보안 검사 |
| [pr-title.yml](.github/workflows/pr-title.yml) | Conventional Commits 형식의 PR 제목 검사 |

### 보안 · 공급망

| 워크플로 | 역할 |
| --- | --- |
| [security.yml](.github/workflows/security.yml) | Gitleaks로 Git 이력 내 비밀정보 검사 |
| [dependencies.yml](.github/workflows/dependencies.yml) | OSV-Scanner로 의존성 취약점 검사 |
| [dependency-review.yml](.github/workflows/dependency-review.yml) | 공개 PR에서 새로 추가된 HIGH/CRITICAL 취약 의존성 차단, 선택적 라이선스 제한 |
| [source-analysis.yml](.github/workflows/source-analysis.yml) | Semgrep 소스 분석, Trivy 파일시스템·IaC 검사 |
| [license-audit.yml](.github/workflows/license-audit.yml) | Trivy 의존성·파일 라이선스 목록 생성 |
| [sbom.yml](.github/workflows/sbom.yml) | CycloneDX 형식의 소프트웨어 구성 요소 목록 생성 |

OSV 검사에는 지원되는 의존성 파일이 필요합니다. npm은 package-lock.json, Gradle은 의존성 잠금 파일, Maven은 pom.xml, Rust는 Cargo.lock, Python은 지원되는 requirements 또는 lock 파일을 준비하세요. SBOM의 구성 요소가 비어 있으면 실패합니다.

### 릴리스 · 배포

| 워크플로 | 역할 |
| --- | --- |
| [release.yml](.github/workflows/release.yml) | 버전 태그 및 GitHub Release 생성 |
| [release-please.yml](.github/workflows/release-please.yml) | 커밋을 기반으로 릴리스 PR 관리 |
| [publish-image.yml](.github/workflows/publish-image.yml) | GHCR 컨테이너 이미지 발행 및 BuildKit SBOM·Provenance |
| [publish-image-attested.yml](.github/workflows/publish-image-attested.yml) | 공개 저장소의 이미지 발행 및 GitHub 서명 빌드 증명 |
| [deploy-pages.yml](.github/workflows/deploy-pages.yml) | Cloudflare Pages Direct Upload |

### 협업 · 메타데이터

| 워크플로 | 역할 |
| --- | --- |
| [metadata.yml](.github/workflows/metadata.yml) | 한·영 라벨 전환, 이슈·PR 자동 분류, 선택적 담당자 지정 |
| [classify-issues.yml](.github/workflows/classify-issues.yml) | 한국어 작업 유형 및 도메인별 라벨, Issue Type 분류 |

### 중앙 저장소 자체 운영

아래 파일은 이 저장소 자체에서 실행되는 워크플로입니다. `workflow_call`을 직접 제공하지 않으므로 다른 저장소에서는 자체 트리거와 호출 구성을 작성해야 합니다.

| 워크플로 | 실행 조건 |
| --- | --- |
| [validate-workflows.yml](.github/workflows/validate-workflows.yml) | main Push, PR, 수동 실행 — 워크플로·비밀정보·의존성·라이선스 검사 |
| [scorecard.yml](.github/workflows/scorecard.yml) | main Push, 매주 월요일, 수동 실행 — OpenSSF Scorecard 정기 감사 |
| [scheduled-security.yml](.github/workflows/scheduled-security.yml) | 매주 수요일, 수동 실행 — Trivy 및 라이선스 검사 |

## 프로젝트별 구성 예시

워크플로를 필요한 만큼 조합하는 방식입니다. 아래 프로필은 권장 구성으로, 이 저장소를 호출한다고 자동 적용되는 GitHub 정책은 아닙니다.

| 검사 | Lite (학습) | Standard (개인) | Production (실서비스) | Team (협업) |
| --- | :---: | :---: | :---: | :---: |
| CI · Gitleaks | 기본 | 기본 | 기본 | 기본 |
| OSV · actionlint · zizmor | 선택 | 기본 | 기본 | 기본 |
| 커버리지 기준 | 선택 | 선택 | 권장 70% 이상 | 선택 |
| Gradle 통합 테스트 | 선택 | 선택 | 해당 시 권장 | 선택 |
| SonarQube | 선택 | 권장 | 권장 | 권장 |
| PR 제목 검사 | 선택 | 선택 | 권장 | 권장 |
| Semgrep · Trivy | 선택 | 선택 | 권장 | 선택 |
| SBOM | 선택 | 선택 | 권장 | 선택 |
| Scorecard · Dependency Review | 선택 | 공개 레포 권장 | 공개 레포 권장 | 공개 레포 권장 |

GitHub 네이티브 기능인 CodeQL, Dependabot, Secret Scanning, Push Protection, Immutable Releases, Ruleset은 각 프로젝트에서 별도로 설정합니다. 비공개 저장소는 기능별 사용 가능 여부 및 요금제를 확인해야 합니다.

## 릴리스 및 배포

배포 권한이 필요한 작업은 PR 검증과 분리하고, 검사가 성공한 경우에만 실행하도록 호출 워크플로에서 `needs`를 설정하세요.

| 기능 | 필수 입력 또는 인증 | 주의사항 |
| --- | --- | --- |
| GitHub Release | `tag`, contents: write | 수동 실행, 현재 기본 브랜치, 중복 태그 금지 |
| Release Please | `RELEASE_PLEASE_TOKEN`, 선택적 `release-type` | 범위를 제한한 전용 토큰, 봇 PR 검사 실행 확인 |
| GHCR 이미지 | contents: read, packages: write | 커밋 SHA 태그, 기본 브랜치에서 수동 실행 |
| GitHub 빌드 증명 | GHCR 권한 + id-token: write, attestations: write | 공개 저장소 대상 |
| Cloudflare Pages | `project-name`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | main 수동 실행, 기존 Direct Upload 프로젝트 필요 |

Cloudflare Pages는 npm 기반 프로젝트의 `dist`, `out`, `build` 중 하나를 업로드합니다. 빌드와 배포 작업은 분리되며 빌드에는 배포용 인증정보를 전달하지 않습니다. 기본 아티팩트 업로드 설정상 숨김 파일이 제외될 수 있습니다.

> **주의:** 이미지 발행은 서버 배포와 다릅니다. 실제 호스트 배포, 롤백, 환경별 승인 정책은 프로젝트에 맞게 구성해야 합니다. `production` 환경 이름만으로 승인이 강제되는 것은 아닙니다.

## 이슈와 PR 관리

`metadata.yml`은 미리 생성한 관리 라벨의 고유 식별자(`[meta:key]`)를 기준으로 분류합니다. 표시 이름을 한국어와 영어 사이에서 바꾸더라도 라벨 ID와 기존 연결을 유지하도록 설계했습니다.

| 기능 | 적용 방식 |
| --- | --- |
| 작업 유형 | 제목의 `feat:`, `fix:`, `docs:`, `[bug]` 등 |
| 개발 영역 | PR 변경 파일의 경로와 확장자 |
| 우선순위 | 이슈 양식의 명시적인 P0~P3 값 |
| 담당자 | 옵션을 활성화한 경우 소유자가 작성한 미배정 이슈 |
| 언어 전환 | 기본 브랜치에서 소유자가 수동 실행 |

호출 프로젝트에서 관리 라벨을 먼저 초기화하고, `issues`, `pull_request`, `workflow_dispatch` 트리거와 필요한 쓰기 권한을 설정해야 합니다. 외부 fork PR과 Dependabot PR은 메타데이터 자동 분류 대상에서 제외됩니다. 프로젝트 보드의 언어 전환은 별도 관리 기능이며 이 워크플로가 자동으로 변경하지 않습니다.

`classify-issues.yml`은 별도의 한국어 도메인 분류 규칙을 사용합니다. 청약 공고, 자격 분석 등 특정 프로젝트용 라벨을 포함하므로 범용 라벨 자동화와 중복 적용하지 말고 대상 프로젝트의 라벨 및 Issue Type 설정에 맞게 선택하세요. `backfill`은 기존 이슈까지 변경할 수 있으므로 실행 전 범위를 확인해야 합니다.

## 보안 및 운영 정책

- 외부 GitHub Actions는 커밋 SHA로 고정하고, 다운로드하는 주요 검사 바이너리는 버전 및 SHA-256을 검증합니다.
- 기본 토큰 권한은 최소화하고 릴리스·이미지 발행·메타데이터 수정에 필요한 작업만 쓰기 권한을 부여합니다.
- 공개 저장소의 지원 작업에는 Harden-Runner를 감사 모드로 실행합니다. 비공개 호출에서는 건너뛰며, 감사 모드는 네트워크 차단이 아닙니다.
- Dependabot은 GitHub Actions 업데이트를 매주 확인하고 일반 버전 업데이트에는 7일 대기 기간을 둡니다. 보안 업데이트는 지연시키지 않습니다.
- SonarQube는 `SONAR_TOKEN`과 프로젝트 설정이 필요합니다. 빌드 결과 및 커버리지 연동은 프로젝트별로 추가 구성하고, 실제 Quality Gate가 실패 시 검사 실패를 보고하는지 확인한 후 필수 검사로 등록합니다.
- Scorecard는 점수 기반 감사이며 병합 조건이 아닙니다. 외부 결과 공개는 비활성화되어 있습니다.
- 라이선스 검사는 목록과 위험 신호를 제공할 뿐 법적 호환성을 보장하지 않습니다. 명시적으로 선택한 경우에만 라이선스 차단 정책을 적용합니다.

중앙 저장소는 PR 및 필수 검사에 기반한 변경 절차로 보호합니다. 새 기능이나 버전 업데이트는 검증 후 발행하며, 기존 프로젝트의 CI/CD와 인증정보를 임의로 변경하지 않습니다.

보안 검사 성공은 모든 취약점이 없다는 의미가 아닙니다. 각 프로젝트의 실제 기술 스택, 권한, 배포 환경에 맞게 검사를 보완하세요.

---

워크플로 변경 이력은 [Releases](https://github.com/1wxxk/reusable-workflows/releases)에서, 실제 실행 결과는 [Actions](https://github.com/1wxxk/reusable-workflows/actions)에서 확인할 수 있습니다.

## CI vNext (review candidate)

- The five stack fixtures in `fixtures` exercise the real reusable CI on PR and main. The regression gate requires all matrix jobs to succeed, including the Python coverage gate and Gradle integrationTest.
- `working-directory` defaults to the repository root. Node and Java dependency caches use the selected project directory. Existing artifact names are unchanged.
- `project-quality.yml` is opt-in: provide `ci/performance.sh` (k6), `ci/api-contract.sh` (OpenAPI/Schemathesis or equivalent), or `ci/accessibility.sh` (Playwright/axe-core). Select at least one check; missing or failing scripts fail CI. Use locked project-owned dependencies, local test services, and thresholds; never run load tests against production by default. The workflow orchestrates tests, not tool installation or test generation.
- `publish-image.yml` and `publish-image-attested.yml` accept optional `scan-image: true` (default false). The candidate uses an OCI layout, checksum-pinned Trivy, and skopeo to copy the same manifest with preserved digests. HIGH/CRITICAL findings or digest mismatch fail. Enable only after testing with a disposable registry; no publication is performed by the regression workflow. ARM64 requires a separately verified build strategy.
- Group minor/patch Actions version updates; keep major upgrades separate. Dependabot updates SHA-pinned reusable references when versioned releases are available; review the PR rather than enabling auto-merge.
- For a managed caller, keep required jobs unconditional; add an always-running aggregate gate that requires every selected job to report success. Update existing rulesets only after verifying the new gate on the default branch.
- Gradle fixture wrapper was checked against the official 9.8.2 wrapper SHA-256; distribution checksum is also configured. These tiny fixtures are not application production templates.


### Documentation-only CI

The regression workflow always runs its classifier and final gate; the five-stack build matrix is skipped only for ordinary root documentation or allowlisted non-executable docs/*.md changes. Unknown diffs, code, configuration, agent instructions and workflow changes run the full build. Security, workflow-quality, dependency review and license checks remain enabled. Reusable CI callers can set skip-docs-only: true; deployment callers and documentation-driven products must leave it false. Require the always-running verify check and aggregate gate, not the conditional build job. The same rule applies to the regression matrix: a documentation-only run must still pass the Reusable CI regression gate. The classifier compares complete Git diffs (including deletions and renames); when a comparison cannot be proven, CI runs normally. Manual workflow dispatch always runs the full tests.

When upgrading the security workflow pin, grant its calling job contents: read and pull-requests: read so Gitleaks can read private PR commits. No write permissions are needed.


## Dependabot PR 한국어화

`.github/workflows/dependabot-ko.yml`을 SHA로 고정하여 호출합니다. `pull_request_target`의 opened/reopened/synchronize, 수동 실행 및 일일 보정 작업에서 동일 저장소의 공식 Dependabot PR만 대상으로 합니다. PR 코드를 체크아웃하거나 실행하지 않으며, PR 메타데이터 수정 권한만 사용합니다. 원문과 릴리스 노트를 접힌 영역에 보존하고 이미 변환된 PR은 건너뜁니다. 커밋에는 한국어 접두사를 적용하되 Dependabot의 나머지 커밋 본문은 영문으로 남습니다. 보안 업데이트 표시는 명시된 보안 라벨 또는 제목에 근거하며, 버전 유형은 확인 가능한 버전에서만 표시합니다. 기존 CI 및 병합 조건은 변경하지 않습니다.
