import streamlit as st
import anthropic
import base64
import json

# 페이지 설정
st.set_page_config(
    page_title="데이터바우처 문서 자동 생성기",
    page_icon="📊",
    layout="wide"
)

SYSTEM_PROMPT = """당신은 2026년 데이터바우처 지원사업의 공급기업 담당자입니다.
수요기업의 사업수행계획서(PDF)를 분석하여 아래 두 문서에 필요한 정보를 정확하게 추출·생성해주세요.

반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 절대 포함하지 마세요.

{
  "과제협의서": {
    "과제명": "사업계획서에 기재된 과제명 그대로",
    "주요협의내용": "1. 사업 목표 및 범위\\n- 불렛1\\n- 불렛2\\n- 불렛3\\n- 불렛4\\n- 불렛5\\n\\n2. 정형·비정형 데이터 통합 처리 역량\\n- 불렛1~5\\n\\n3. 온톨로지 기반 데이터 구조화 및 분석 역량\\n- 불렛1~5\\n\\n4. 멀티모달 데이터 가공 및 라벨링 역량\\n- 불렛1~5\\n\\n5. 데이터 품질 관리 및 검증 체계\\n- 불렛1~5",
    "매칭적정성": "1. 공급기업 역량과 사업 요구사항의 부합성\\n- 불렛1~5\\n\\n2. 정형·비정형 데이터 통합 처리 역량\\n- 불렛1~5\\n\\n3. 온톨로지 기반 데이터 구조화 및 분석 역량\\n- 불렛1~5\\n\\n4. 멀티모달 데이터 가공 및 라벨링 역량\\n- 불렛1~5\\n\\n5. 데이터 품질 관리 및 검증 체계\\n- 불렛1~5",
    "원천데이터제공주체": "공급기업 / 수요기업 / 기타(상세내용) 중 선택",
    "요구사항및인수기준": [
      {"요구사항": "정량화 가능한 요구사항", "검사방법": "검사방법", "판정기준": "판정기준", "비고": "정량적 정보"}
    ],
    "데이터납품형태": "File(Dataset) / API / 기타(상세) 중 선택",
    "데이터납품주기및횟수": "사업계획서 기반 판단, 불명확하면 '2개월 단위로 총 3회'"
  },
  "활용서비스견적서": {
    "활용서비스명": "~을 위한 데이터 가공 및 분석 형태로 작성",
    "가공서비스원천데이터": "수요기업 보유 / 공급기업 보유 또는 수집 / AI허브 데이터셋 / 기타 공공데이터 / 제3자 데이터셋 / 혼합 중 하나",
    "데이터셋라이선스보유여부": "보유 / 미보유",
    "데이터종류": "정형,반정형 / 비정형 / 혼합(정형,반정형+비정형) 중 하나",
    "데이터유형": "통계 / 문자 / 텍스트 / 음성 / 이미지 / 동영상 / GIS / 기타(상세) 중 하나",
    "데이터형식": "XLS / CSV / XML / JSON / TXT / MP3 / MP4 / JPG / 기타(상세) 중 하나",
    "데이터레코드건수": "숫자만 기재",
    "데이터레코드건수단위": "건/장/row 등",
    "데이터사이즈": "숫자만 기재",
    "데이터사이즈단위": "GB/MB/분 등"
  }
}

규칙:
- 주요협의내용과 매칭적정성의 각 항목은 반드시 5개 불렛포인트, 명사형(~함, ~임, ~확보 등)으로 종결
- 요구사항 및 인수기준은 3~5개 작성
- 공급기업은 (주)인핸스임을 참고
- 모든 내용은 사업계획서 내용 기반으로 작성"""


def analyze_pdf(pdf_bytes, api_key):
    client = anthropic.Anthropic(api_key=api_key)
    b64 = base64.standard_b64encode(pdf_bytes).decode("utf-8")

    message = client.beta.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": b64
                    }
                },
                {
                    "type": "text",
                    "text": "위 사업수행계획서를 분석하여 과제협의서와 활용서비스 견적서에 필요한 내용을 JSON 형식으로 추출해주세요."
                }
            ]
        }],
        betas=["pdfs-2024-09-25"]
    )

    text = message.content[0].text
    clean = text.replace("```json", "").replace("```", "").strip()
    return json.loads(clean)


def copy_button(label, text, key):
    st.code(text, language=None)


def render_field(label, value):
    st.markdown(f"**{label}**")
    st.code(value, language=None)
    st.markdown("")


def render_table(rows):
    st.markdown("**요구사항 및 인수 기준**")
    if rows:
        import pandas as pd
        df = pd.DataFrame(rows)
        df.columns = ["요구사항", "검사방법", "판정기준", "비고"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        # 전체 복사용 텍스트
        tsv = "\n".join([f"{r['요구사항']}\t{r['검사방법']}\t{r['판정기준']}\t{r['비고']}" for r in rows])
        st.code(tsv, language=None)


# ── UI ──────────────────────────────────────────────

st.markdown("""
<div style='background:#1e40af;padding:20px 32px;border-radius:10px;margin-bottom:24px'>
  <h1 style='color:white;margin:0;font-size:22px'>📊 데이터바우처 문서 자동 생성기</h1>
  <p style='color:rgba(255,255,255,0.8);margin:4px 0 0;font-size:14px'>사업수행계획서 PDF → 과제협의서 + 활용서비스 견적서 자동 추출</p>
</div>
""", unsafe_allow_html=True)

# API 키 입력
with st.sidebar:
    st.markdown("### ⚙️ 설정")
    api_key = st.text_input("Anthropic API Key", type="password", placeholder="sk-ant-...")
    st.markdown("---")
    st.markdown("**사용 방법**")
    st.markdown("1. API 키 입력")
    st.markdown("2. PDF 업로드")
    st.markdown("3. 분석 시작 클릭")
    st.markdown("4. 각 항목 복사해서 붙여넣기")
    st.markdown("---")
    st.markdown("[API 키 발급받기](https://console.anthropic.com)")

# 파일 업로드
uploaded_file = st.file_uploader(
    "사업수행계획서 PDF를 업로드하세요",
    type=["pdf"],
    help="2026년 데이터바우처 사업수행계획서 PDF"
)

if uploaded_file and not api_key:
    st.warning("⚠️ 왼쪽 사이드바에서 Anthropic API Key를 입력해주세요.")

if uploaded_file and api_key:
    if st.button("🚀 분석 시작", type="primary", use_container_width=True):
        with st.spinner("📄 사업계획서를 분석 중입니다... (30초~1분 소요)"):
            try:
                pdf_bytes = uploaded_file.read()
                result = analyze_pdf(pdf_bytes, api_key)
                st.session_state["result"] = result
                st.success("✅ 분석 완료! 아래 내용을 복사해서 사용하세요.")
            except Exception as e:
                st.error(f"❌ 오류가 발생했습니다: {str(e)}")

# 결과 출력
if "result" in st.session_state:
    result = st.session_state["result"]
    c = result.get("과제협의서", {})
    v = result.get("활용서비스견적서", {})

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div style='background:#1e40af;color:white;padding:10px 16px;border-radius:8px 8px 0 0;font-weight:700'>
        📋 과제협의서
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            render_field("과제명", c.get("과제명", ""))
            render_field("주요 협의내용 (상세) — 4000자 이내", c.get("주요협의내용", ""))
            render_field("매칭 적정성 (상세) — 4000자 이내", c.get("매칭적정성", ""))
            render_field("원천데이터 제공주체", c.get("원천데이터제공주체", ""))
            render_table(c.get("요구사항및인수기준", []))
            render_field("데이터 납품 형태", c.get("데이터납품형태", ""))
            render_field("데이터 납품 주기 및 횟수", c.get("데이터납품주기및횟수", ""))

    with col2:
        st.markdown("""
        <div style='background:#15803d;color:white;padding:10px 16px;border-radius:8px 8px 0 0;font-weight:700'>
        💰 활용서비스 견적서
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            render_field("활용 서비스명", v.get("활용서비스명", ""))
            render_field("가공서비스 원천데이터", v.get("가공서비스원천데이터", ""))
            render_field("데이터셋 라이선스 보유 여부", v.get("데이터셋라이선스보유여부", ""))
            render_field("데이터 종류", v.get("데이터종류", ""))
            render_field("데이터 유형", v.get("데이터유형", ""))
            render_field("데이터 형식", v.get("데이터형식", ""))

            sub1, sub2 = st.columns(2)
            with sub1:
                render_field("데이터 레코드 건수", v.get("데이터레코드건수", ""))
                render_field("데이터 사이즈", v.get("데이터사이즈", ""))
            with sub2:
                render_field("레코드 건수 단위", v.get("데이터레코드건수단위", ""))
                render_field("사이즈 단위", v.get("데이터사이즈단위", ""))
