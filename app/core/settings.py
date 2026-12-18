from typing import Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PaperGraph Agent API"
    app_env: str = "local"
    app_port: int = 8000

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = Field(
        default="neo4j",
        validation_alias=AliasChoices("NEO4J_USER", "NEO4J_USERNAME"),
    )
    neo4j_password: str = "password1234"

    chroma_host: str = "localhost"
    chroma_port: int = 8001

    scienceon_base_url: str = "https://apigateway.kisti.re.kr/openapicall.do"
    scienceon_client_id: str = ""
    scienceon_token: str = ""
    scienceon_version: str = "1.0"

    semantic_scholar_base_url: str = "https://api.semanticscholar.org/graph/v1"
    semantic_scholar_api_key: str = ""

    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/edgeitzo"

    kakao_client_id: str = ""
    kakao_client_secret: str = ""
    kakao_redirect_uri: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""

    jwt_secret_key: str = ""
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    frontend_url: str = "http://localhost:3000"

    @property
    def cors_allowed_origins(self) -> list[str]:
        return [
            self.frontend_url,
            "http://localhost:5173",
            "http://localhost:5173/",
            "https://edgeitzo-frontend-git-dev-minju3212s-projects.vercel.app",
        ]

    # Celery — Redis DB 1(broker), DB 2(result) 사용. DB 0은 auth 캐시용으로 예약.
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # 토큰 블랙리스트 전용 Redis DB
    redis_blacklist_db: int = 3

    # 데모(심사·투표) 기간 게스트 체험 — false면 게스트 발급·게스트/비로그인 호출 제한이
    # 전부 꺼지고 기존 동작과 완전히 같아진다.
    demo_mode: bool = False
    # 서버 시작 직후 검색 모델·색인·연결을 미리 올린다(app.core.warmup). 끄면 기존처럼 첫 요청에서 올린다.
    warmup_enabled: bool = True
    # 예열 뒤 이 간격(초)마다 가벼운 임베딩·연결 확인을 돌려 모델이 스왑으로 밀려나지 않게 한다. 0이면 끈다.
    warmup_keepalive_seconds: int = 300
    # 게스트 refresh 토큰(및 쿠키) 만료. access 토큰은 회원과 같은 jwt_access_expire_minutes.
    guest_token_expire_days: int = 30
    # rate limit 카운터 전용 Redis DB
    redis_rate_limit_db: int = 4
    # POST /auth/guest — IP당 발급 횟수. 투표장·학교 와이파이처럼 한 IP(NAT) 뒤에
    # 여러 명이 있을 수 있어 넉넉하게 잡는다.
    guest_issue_limit_per_ip: int = 20
    guest_issue_window_seconds: int = 3600
    # 검색/LLM 호출 API — 게스트는 user_id 기준, 토큰 없는 요청은 IP 기준. 회원은 제한 없음.
    guest_llm_rate_limit: int = 60
    # AI 자연어 검색(채팅) 인당 이용 한도 — 공모전 투표 기간 비용 관리용. 회원·게스트 모두 적용,
    # 토큰이 없으면 IP 기준. 한도는 사용자별 카운터 기준이며 ai_usage_window_seconds 동안 유지된다.
    #   새 채팅  : session_id 없이(또는 만료된 session_id로) 시작하는 검색
    #   턴       : 기존 채팅에서 메시지·칩으로 좁히기/확장하는 요청 (정렬만 바꾸는 요청은 제외)
    ai_usage_limit_enabled: bool = False
    ai_new_chat_limit: int = 2
    ai_turns_per_chat_limit: int = 3
    ai_usage_window_seconds: int = 86400 * 90
    # 위 한도를 적용하지 않을 회원 이메일(쉼표 구분) — 팀 테스트 계정용. 게스트는 넣어도 적용되지 않는다.
    ai_usage_unlimited_emails: str = ""
    anon_llm_rate_limit_per_ip: int = 60
    llm_rate_window_seconds: int = 3600
    # X-Forwarded-For에서 오른쪽부터 몇 번째 값을 클라이언트 IP로 볼지 = 앞단 신뢰 프록시 수.
    # 맨 왼쪽 값은 클라이언트가 임의로 넣을 수 있으므로 쓰지 않는다. Nginx 한 단이면 1.
    trusted_proxy_hops: int = 1

    # KCI
    kci_api_key: str = ""
    kci_base_url: str = "https://open.kci.go.kr/po/openapi/openApiSearch.kci"
    # 공공데이터포털 "한국연구재단_KCI 논문정보서비스" 키. 저자 번호(CRT…)는 이쪽에서만 받을 수 있다.
    # 개발 계정 하루 5,000건 (scripts/collect_kci_author_ids.py)
    kci_data_go_kr_key: str = ""

    # LLM
    anthropic_api_key: str = ""
    # 모델은 이름이 아니라 용도(등급)로 고른다 — "haiku"/"sonnet"으로 변수를 지으면
    # 모델을 교체하는 순간 변수명이 거짓말을 한다. 새 모델로 갈아탈 때 여기 두 줄만 고치면
    # 해당 등급을 쓰는 기능이 전부 따라 옮겨간다.
    #
    # fast    : 결과가 코드로 다시 가공되는 내부 처리 — 분류, 추출, 키워드
    # quality : 사용자에게 문장 그대로 노출되는 글 — 선정 사유, 키워드 정의, AI 요약
    #           비용 때문에 fast로 내리지 말 것. 작은 모델은 "검색어와 접점이 약할 때
    #           억지 연결을 하지 않는" 판단에 자주 실패하고, 그 실패가 '없는 연결을
    #           지어내는' 형태로 나타나 이 기능들의 목적을 정면으로 훼손한다.
    #
    # 주의: 날짜 꼬리가 붙은 ID(claude-haiku-4-5-20251001)를 쓰지 말 것. 동작은 하지만
    # llm/client.py의 단가표·파라미터 예외 목록이 접두 매칭으로 흡수해야 하는 부담이 된다.
    llm_model_fast: str = "claude-haiku-4-5"
    llm_model_quality: str = "claude-sonnet-5"
    # LLM 비용 상한 — **한 달치**다. 예전에는 평생 누적 총액이었는데, 실제 과금은 달마다
    # 다시 계산되는 구조라 코드가 현실과 어긋나 있었다. 누적 카운터는 리셋 API를 사람이
    # 부르기 전까지 줄지 않으므로, 이번 달 예산이 멀쩡히 남아 있어도 지난 몇 달 누적이
    # 상한을 넘은 순간부터 모든 LLM 호출이 영구히 차단됐다.
    #
    # 이 값은 청구서 사본이 아니라 우리 앱의 지출 가드다. 실제 결제일과 맞출 필요가 없고
    # (그건 매달 달라진다고 한다), 달력 월 기준으로 1일에 자동 회복된다.
    #
    # 이름은 바뀌었지만 기존 LLM_BUDGET_TOTAL_USD도 그대로 받는다 — .env.example과
    # 배포 환경에 그 이름으로 들어가 있어서, 갈아끼우면 조용히 기본값으로 돌아간다.
    llm_budget_monthly_usd: float = Field(
        default=40.0,
        validation_alias=AliasChoices("LLM_BUDGET_MONTHLY_USD", "LLM_BUDGET_TOTAL_USD"),
    )
    # 충전(선불) 예산 — 설정하면 월 예산 대신 이것으로 막는다. **리셋되지 않는다.**
    # 월 예산은 달력 1일에 0부터 다시 세서, 선불로 충전한 만큼만 써야 할 때(공모전처럼 달을
    # 넘겨 진행) 1일에 상한이 통째로 다시 열린다. 이 값은 "이 기능을 켠 뒤로 쓸 수 있는 총액"이고
    # 카운터(llm:cost:prepaid)는 켠 시점부터 쌓인다. 다시 충전하면 충전액만큼 이 값을 올린다.
    # 비용 리셋 API(POST /health/llm-cost/reset)는 이 카운터를 건드리지 않는다.
    llm_budget_prepaid_usd: Optional[float] = None
    llm_timeout_seconds: int = 120
    # SDK가 429·5xx·연결 오류를 자체 백오프로 재시도하는 횟수. SDK 기본값과 같은 2지만,
    # 기본값에 기대면 버전이 바뀔 때 조용히 달라진다 — 명시해서 고정한다.
    #
    # 올리지 말 것. 선정 사유에는 이 위로 간격을 둔 재시도가 한 겹 더 있어서
    # (selection_reason_max_attempts), 둘이 곱해진다 — 지금도 장애 시 논문 1건당 최대
    # 12회다. 여기를 키우면 429가 난 서버를 우리가 더 두들기는 꼴이 된다.
    llm_max_retries: int = 2
    graph_timeout_seconds: int = 300

    # CrossRef polite mode
    crossref_contact_email: str = "yuri12120771@gmail.com"

    # SSE 스트리밍
    sse_chunk_size: int = 2
    # SSE로 먼저 흘려보낼 선정 사유 건수. 화면 첫 화면에 보이는 만큼만 만들고,
    # 스크롤·정렬·필터로 새로 보이는 것은 프런트가 POST /search/selection-reasons로 받는다.
    search_selection_reason_initial_count: int = 10
    # 선정 사유를 몇 번 뽑아 그중 가장 좋은 것을 고를지 (Best-of-N). 1이면 단발 호출.
    # N개를 병렬로 던지므로 지연은 1회 호출과 거의 같고, 비용만 N배에 가까워진다.
    # 실측(23건): 순차 재시도 적중 26%·14초·$0.0111 vs Best-of-2 적중 43%·8초·$0.0123.
    selection_reason_best_of: int = 2
    # 초록이 있는데도 사유가 안 나오는 것은 이 기능의 실패다. Best-of-N은 N개를 **동시에**
    # 던지므로 429·과부하·타임아웃처럼 순간적인 장애에는 N개가 함께 죽는다 — 병렬 N은
    # 품질을 고르는 장치지 장애를 막는 장치가 아니다. 그래서 "한 번도 못 건졌다"일 때만
    # 간격을 두고 순차로 다시 시도한다(첫 시도 포함 횟수).
    #
    # 재시도는 뽑기를 1회만 한다. 이 단계의 목적은 "가장 좋은 것을 고르기"가 아니라
    # "무엇이든 건지기"이고, 429가 나는 중에 N개를 또 던지면 상황을 악화시킨다.
    selection_reason_max_attempts: int = 3
    # 재시도 간격의 기준값. 시도마다 2배로 늘어나고 지터가 붙는다(0.5 → 1 → 2초).
    # SDK의 즉시 백오프와 달리 여기는 초 단위로 띄워야 의미가 있다 — 같은 순간에 몰린
    # 동시 호출 10~20개가 흩어질 시간을 주는 게 목적이다.
    selection_reason_retry_base_seconds: float = 0.5
    # 선정 사유 길이 정책 — 명세가 무엇을 요구하느냐에 맞춰 고른다.
    #   "center"    : 목표 구간 한가운데(175자)를 겨냥. 명세가 "150~200자"처럼 범위일 때.
    #                 실측 20건: 준수 90%, 중앙값 176자, 실제 135~195자.
    #                 (옛 명세 170~180 기준으로는 같은 표본에서 준수 30%였다 — 11자짜리
    #                  창은 LLM이 자기 글자수를 못 세는 이상 구조적으로 못 맞춘다)
    #   "under_max" : 상한 이하 중 최장을 채택. 명세가 "200자 이내"처럼 상한만 있을 때.
    #                 상한 180이던 시절 준수 100%였으나 상한 200으로는 재측정 안 됨.
    selection_reason_length_policy: str = "center"
    # 선정 사유 동시 생성 수. 초기 노출 건수(10)와 맞춰 한 라운드에 끝나게 한다 —
    # 5로 두면 10건이 2라운드가 되어 소요가 그대로 두 배(8초 → 16초)가 된다.
    selection_reason_concurrency: int = 10
    sse_chunk_delay_seconds: float = 0.04
    sse_heartbeat_seconds: float = 15.0

    # 좁히기 칩 — 분포 편차 계산
    chip_bin_count: int = 3
    chip_evenness_threshold: float = 0.7

    # 자유입력 광범위 질문 판정 — 결과 10건 이상이면 광범위한 검색으로 판정
    search_broad_result_threshold: Optional[int] = 10

    # 관련도 하한선 — 1위 논문의 similarity_score 대비 이 비율 미만인 후보는 제외.
    # 절대 점수는 코퍼스/질의마다 분포가 달라 고정 임계값으로 못 쓰므로(실측 확인됨),
    # "1등 대비 상대적으로 얼마나 안 맞는지"를 기준으로 삼는다. 테스트하며 조정 예정.
    search_relevance_ratio: float = 0.7

    # 키워드맵 — 빈도/동시출현 기반 그래프 생성 튜닝값
    keyword_map_candidate_pool_size: int = 40
    keyword_map_max_nodes: int = 25
    keyword_map_child_l1_max: int = 6
    keyword_map_expand_max: int = 3
    keyword_map_hub_cross_link_threshold: int = 3
    keyword_map_cache_ttl_seconds: int = 300
    keyword_map_definition_llm_max_abstracts: int = 5

    # 논문 인용관계(참고문헌/피인용) 그래프 — 자체 코퍼스 내부 CITES 관계 기반
    paper_citation_max_nodes: int = 100
    paper_citation_summary_limit: int = 12
    paper_citation_expand_max: int = 6
    paper_citation_cache_ttl_seconds: int = 300
    # 요약 그래프(07-01) 클러스터링 — 1단계 in-service 자식끼리 이 개수 이상 키워드를 공유하면 같은 그룹으로 묶음
    paper_citation_cluster_min_shared_keywords: int = 2

    # 코퍼스 밖(in_service=false) 노드 상세 — 클릭 시 KCI/OpenAlex에서 그때그때 받아와 채운다.
    # 적재하지 않고 조회 시점에 붙이므로 캐시 TTL을 길게 잡는다(서지정보는 거의 안 바뀜).
    paper_citation_external_detail_cache_ttl_seconds: int = 86400
    paper_citation_external_fetch_timeout_seconds: float = 8.0

    # --- 해외 논문 → 코퍼스 연관 논문 (조회 시점 임베딩, 적재 없음) ---
    # 표본 120건 실측(2026-09-24). 정답 기준은 그 참고문헌을 인용한 코퍼스 논문의 키워드 겹침.
    #
    #   규칙                          반환   정밀도   평균건수  최대
    #   절대 0.52 + 상한 5            157건   46.5%    1.31      5
    #   절대 0.52, 상한 없음          233건   37.3%    1.94     20
    #   절대 0.52 + 1위대비 +0.03      96건   55.2%    0.80      5
    #   절대 0.52 + 1위대비 +0.05     154건   43.5%    1.28     18
    #   위 + 안전상한 10건            145건   44.1%    1.21     10
    #
    # 절대 임계값만으로는 부족하다. 같은 거리라도 1위가 0.40인 질의는 진짜 관련 논문이
    # 있는 경우라 2·3위도 쓸 만하지만, 1위가 0.54인 질의는 간신히 걸린 것이라 2위부터는
    # 대체로 무관하다. 그래서 1위와의 **상대 거리**로 한 번 더 자른다.
    #
    # 임계값을 넘는 게 없으면 빈 배열을 돌려준다. 코퍼스가 1,000편뿐이라 애초에 관련
    # 논문이 없는 해외 문헌이 절반이고(실측 52.5%), 그 상당수는 정부 연차보고서·교육과정
    # 문서·법령 조항이라 논문 자체가 아니다. 억지로 채우면 5건 중 2건이 무관해진다.
    #
    # 절대 임계값은 0.52에서 0.55로 올렸다. 0.52는 집계상으로는 좋아 보였지만
    # **경계에 실제 정답이 몰려 있었다**:
    #
    #   "Shelter location allocation model for flood evacuation planning"
    #     0.5207  민방위대피소 수용 능력 분석 및 최적 위치 선정   ← 0.52면 0.0007 차이로 잘린다
    #     0.5207  민방위 대피시설 위치 선정                      ← 같은 이유로 잘린다
    #
    # 0.52~0.55 구간의 정밀도는 약 44%로 확실한 구간(84%)보다 낮지만, 이런 정답이
    # 여기 있다. 반대로 보고서·법령류는 최고 거리가 0.62 이상이라 0.55로도 확실히 걸러진다.
    # 상대 밴드가 2차 필터로 남아 있어 1위가 0.55인 질의는 어차피 몇 건 안 붙는다.
    # distance를 응답에 내려주니 프런트에서 확신도를 달리 표기할 수도 있다.
    paper_citation_related_max_distance: float = 0.55
    paper_citation_related_relative_band: float = 0.05
    # 화면·페이로드 보호용 안전상한. 10건을 넘는 질의는 3.3%뿐이라 대부분 영향이 없다.
    paper_citation_related_limit: int = 10
    paper_citation_related_cache_ttl_seconds: int = 86400

    # OpenAlex polite pool용 연락처. 비어 있으면 익명 요청(속도 제한이 더 빡빡함)
    openalex_mailto: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
