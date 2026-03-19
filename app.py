import streamlit as st
import requests
import google.generativeai as genai

# --- [수정된 보안 코드] ---
# 이제 코드에 직접 키를 적지 않습니다. 
# 나중에 Streamlit Cloud 설정(Secrets)에 입력할 이름들입니다.
NOTION_TOKEN = st.secrets["NOTION_TOKEN"]
DATABASE_ID = st.secrets["DATABASE_ID"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
# ------------------------

# Gemini 설정
genai.configure(api_key=GEMINI_API_KEY)

# 2. 데이터 수집 함수 (성공했던 로직)
def fetch_all_notion_data():
    all_results = []
    next_cursor = None
    while True:
        url = f"https://api.notion.com/v1/databases/{DATABASE_ID}/query"
        headers = {"Authorization": f"Bearer {NOTION_TOKEN}", "Notion-Version": "2022-06-28", "Content-Type": "application/json"}
        payload = {"start_cursor": next_cursor} if next_cursor else {}
        res = requests.post(url, headers=headers, json=payload).json()
        all_results.extend(res.get("results", []))
        next_cursor = res.get("next_cursor")
        if not next_cursor: break
    
    archive_text = ""
    for page in all_results:
        p = page["properties"]
        # 안전하게 데이터를 가져오는 헬퍼 함수
        def get_val(prop):
            if not prop: return ""
            t = prop.get("type")
            if t == "title": return prop["title"][0]["plain_text"] if prop["title"] else ""
            elif t == "select": return prop["select"]["name"] if prop["select"] else ""
            elif t == "multi_select": return ", ".join([k["name"] for k in prop["multi_select"]])
            return ""
        
        title = get_val(p.get("제목"))
        agency = get_val(p.get("기관"))
        keywords = get_val(p.get("키워드"))
        archive_text += f"- 사례: {title} | 기관: {agency} | 키워드: {keywords}\n"
    return archive_text

# 3. 메인 화면 구성
st.title("📂 B-Zip 트렌드 아카이브 인사이트 봇")
st.markdown("유브레인커뮤니케이션즈 아카이브 데이터를 기반으로 맞춤형 캠페인 인사이트를 도출합니다.")

user_query = st.text_area("기획 중인 캠페인의 조건이나 타겟을 입력하세요.", 
                         placeholder="예: 2030 세대 타겟의 환경 캠페인, 디지털 기술 활용, 재미 요소 포함",
                         height=150)

if st.button("🚀 인사이트 도출 시작"):
    if user_query:
        with st.spinner("B-Zip 아카이브 274개를 분석하여 최적의 조합을 찾는 중입니다..."):
            try:
                # 1. 데이터 수집
                context = fetch_all_notion_data()
                
                # 2. 모델 설정 및 생성
                model = genai.GenerativeModel('gemini-2.5-flash')
                prompt = f"""
                당신은 PR 전략 컨설팅 전문가입니다. 
                제공된 [B-Zip 아카이브] 사례를 바탕으로 사용자의 [기획 요청]에 맞는 아이디어를 제안하세요.
                
                [B-Zip 아카이브]:
                {context}
                
                [기획 요청]:
                {user_query}
                
                [출력 가이드]:
                1. 캠페인 컨셉명
                2. 활용된 B-Zip 레퍼런스: 아카이브 내 구체적인 사례 제목을 언급하고 벤치마킹 포인트를 설명하세요.
                3. 구체적인 실행 방안
                4. 기대 효과
                """
                
                response = model.generate_content(prompt)
                
                st.divider()
                st.subheader("💡 도출된 인사이트")
                st.markdown(response.text)
                
            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")
    else:
        st.warning("기획 조건을 입력해 주세요!")