# app.py
import streamlit as st
import requests
from PIL import Image
from io import BytesIO
import wikipedia
from data import HISTORY_DB

wikipedia.set_lang("vi")

st.set_page_config(
    page_title="Bách Khoa Lịch Sử & Văn Hóa Thế Giới",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main-title {
        font-size: 2.5rem;
        font-weight: 800;
        color: #E0A96D;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #B0B0B0;
        text-align: center;
        margin-bottom: 1.8rem;
    }
    .quote-box {
        background-color: rgba(224, 169, 109, 0.12);
        border-left: 4px solid #E0A96D;
        padding: 12px 18px;
        margin: 12px 0;
        font-style: italic;
        border-radius: 0 8px 8px 0;
    }
    .source-caption {
        font-size: 0.82rem;
        color: #9E9E9E;
        margin-top: -6px;
        margin-bottom: 12px;
    }
    </style>
""", unsafe_allow_html=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; HistoryEduApp/2.0; +https://streamlit.io)"
}

# --- HÀM TẢI ẢNH THÔNG MINH (CHỐNG VỠ ẢNH 100%) ---
@st.cache_data(show_spinner=False, ttl=86400)
def get_smart_image(primary_url, wiki_fallback_title=None):
    # Bước 1: Thử tải từ URL chính (Special:FilePath)
    if primary_url:
        try:
            resp = requests.get(primary_url, headers=HEADERS, timeout=10, allow_redirects=True)
            if resp.status_code == 200 and "image" in resp.headers.get("Content-Type", ""):
                return Image.open(BytesIO(resp.content))
        except Exception:
            pass

    # Bước 2: Nếu URL chính lỗi, tự động gọi Wikipedia REST API lấy ảnh đại diện bài viết
    if wiki_fallback_title:
        for lang in ["vi", "en"]:
            try:
                api_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(wiki_fallback_title)}"
                r = requests.get(api_url, headers=HEADERS, timeout=8)
                if r.status_code == 200:
                    data = r.json()
                    thumb_url = data.get("originalimage", {}).get("source") or data.get("thumbnail", {}).get("source")
                    if thumb_url:
                        img_resp = requests.get(thumb_url, headers=HEADERS, timeout=10)
                        if img_resp.status_code == 200:
                            return Image.open(BytesIO(img_resp.content))
            except Exception:
                continue
    return None

# --- HÀM TRA CỨU WIKIPEDIA TRỰC TIẾP ---
@st.cache_data(show_spinner=False, ttl=3600)
def fetch_wikipedia_info(query):
    try:
        search_results = wikipedia.search(query, results=1)
        if not search_results:
            return None
        title = search_results[0]
        summary = wikipedia.summary(title, sentences=5, auto_suggest=False)
        
        # Lấy ảnh qua REST API của Wikipedia
        api_url = f"https://vi.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(title)}"
        r = requests.get(api_url, headers=HEADERS, timeout=8)
        img_obj = None
        page_url = f"https://vi.wikipedia.org/wiki/{requests.utils.quote(title.replace(' ', '_'))}"
        
        if r.status_code == 200:
            data = r.json()
            page_url = data.get("content_urls", {}).get("desktop", {}).get("page", page_url)
            thumb_url = data.get("thumbnail", {}).get("source")
            if thumb_url:
                img_resp = requests.get(thumb_url, headers=HEADERS, timeout=8)
                if img_resp.status_code == 200:
                    img_obj = Image.open(BytesIO(img_resp.content))
                    
        return {
            "title": title,
            "summary": summary,
            "url": page_url,
            "image": img_obj
        }
    except Exception:
        return None

# --- GIAO DIỆN CHÍNH ---
st.markdown('<div class="main-title">🏛️ BÁCH KHOA LỊCH SỬ & VĂN HÓA NHÂN LOẠI</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Tư liệu & Hình ảnh từ Wikipedia / Wikimedia Commons: Giai đoạn • Quốc gia • Chiến tranh • Vĩ nhân • Chiến binh & Vũ khí • Nghệ thuật</div>', unsafe_allow_html=True)

col_search, col_wiki_toggle = st.columns([3.2, 1])
with col_search:
    search_query = st.text_input(
        "🔍 Tìm kiếm lịch sử (nhập tên giai đoạn, quốc gia, cuộc chiến, vĩ nhân, chiến binh, vũ khí, tác phẩm...):",
        placeholder="Ví dụ: Samurai, Katana, Điện Biên Phủ, Phục Hưng, Van Gogh, Spartan, Thế chiến..."
    ).strip()

with col_wiki_toggle:
    st.write("")
    st.write("")
    enable_live_wiki = st.checkbox("🌐 Tra cứu mở rộng Wikipedia", value=True)

st.sidebar.title("📚 Danh Mục Lịch Sử")
categories = ["Tất cả danh mục"] + list(HISTORY_DB.keys())
selected_category = st.sidebar.radio("Chọn chuyên đề:", categories)

def display_entry(category, item):
    with st.container(border=True):
        st.markdown(f"**Chuyên mục:** `{category}` | **Niên đại:** `{item['period']}`")
        st.header(item["title"])
        
        if item.get("quote"):
            st.markdown(f'<div class="quote-box">{item["quote"]}</div>', unsafe_allow_html=True)
            
        st.write(item["summary"])
        
        if "war_details" in item:
            st.markdown("#### ⚔️ Phân tích toàn diện cuộc chiến:")
            with st.container(border=True):
                w_cols = st.columns(2)
                for idx, (k, v) in enumerate(item["war_details"].items()):
                    with w_cols[idx % 2]:
                        st.markdown(f"**🔹 {k}:** {v}")
            
        for sec in item.get("sections", []):
            st.markdown("---")
            col_text, col_img = st.columns([1.45, 1], gap="large")
            
            with col_text:
                st.subheader(f"📌 {sec['heading']}")
                st.write(sec["content"])
                
            with col_img:
                img = get_smart_image(sec.get("image_url"), sec.get("wiki_fallback"))
                if img is not None:
                    st.image(img, use_container_width=True)
                else:
                    st.info("🖼️ Đang cập nhật hình ảnh từ kho lưu trữ...")
                st.caption(f"🖼️ {sec['caption']}")
                st.markdown(f"<div class='source-caption'>🔗 Nguồn: {sec['source']}</div>", unsafe_allow_html=True)

        with st.expander(f"📖 Đọc thêm trích lược từ Wikipedia về '{item['title']}'"):
            wiki_data = fetch_wikipedia_info(item.get("wiki_query", item["title"]))
            if wiki_data:
                st.write(wiki_data["summary"])
                st.markdown(f"👉 [Xem toàn văn bài viết gốc trên Wikipedia]({wiki_data['url']})")
            else:
                st.info("Không thể kết nối tới Wikipedia lúc này.")

matched_count = 0
query_lower = search_query.lower()

for cat_name, items in HISTORY_DB.items():
    if selected_category != "Tất cả danh mục" and cat_name != selected_category:
        continue
        
    filtered_items = []
    for item in items:
        if not query_lower:
            filtered_items.append(item)
        else:
            full_text = f"{cat_name} {item['title']} {item['period']} {item['summary']} {item.get('quote', '')} "
            if "war_details" in item:
                full_text += " ".join([f"{k} {v}" for k, v in item["war_details"].items()]) + " "
            for sec in item.get("sections", []):
                full_text += f"{sec['heading']} {sec['content']} {sec['caption']} "
                
            if query_lower in full_text.lower():
                filtered_items.append(item)
                
    if filtered_items:
        st.markdown(f"## 📂 {cat_name}")
        for entry in filtered_items:
            display_entry(cat_name, entry)
            matched_count += 1

if query_lower and enable_live_wiki:
    st.markdown("---")
    st.subheader(f"🌐 Kết quả tra cứu trực tiếp từ Wikipedia cho: '{search_query}'")
    with st.spinner("Đang tìm kiếm dữ liệu & hình ảnh từ Wikipedia..."):
        live_wiki = fetch_wikipedia_info(search_query)
        if live_wiki:
            with st.container(border=True):
                c1, c2 = st.columns([1.6, 1], gap="large")
                with c1:
                    st.markdown(f"### {live_wiki['title']}")
                    st.write(live_wiki["summary"])
                    st.markdown(f"🔗 **Nguồn trích dẫn:** [Wikipedia Tiếng Việt - {live_wiki['title']}]({live_wiki['url']})")
                with c2:
                    if live_wiki["image"] is not None:
                        st.image(live_wiki["image"], use_container_width=True)
                        st.caption(f"Hình minh họa từ Wikipedia: {live_wiki['title']}")
        elif matched_count == 0:
            st.warning(f"Không tìm thấy dữ liệu nào khớp với từ khóa **'{search_query}'**.")
