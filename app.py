# app.py
import streamlit as st
import requests
from PIL import Image
from io import BytesIO
import wikipedia
from data import HISTORY_DB

# Cấu hình ngôn ngữ Wikipedia tiếng Việt
wikipedia.set_lang("vi")

# Cấu hình trang web
st.set_page_config(
    page_title="Bách Khoa Lịch Sử & Văn Hóa Thế Giới",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS tùy chỉnh giao diện cổ điển, dễ đọc
st.markdown("""
    <style>
    .main-title {
        font-size: 2.6rem;
        font-weight: 800;
        color: #7A3E1D;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.1rem;
        color: #5C5346;
        text-align: center;
        margin-bottom: 1.8rem;
    }
    .quote-box {
        background-color: #F7F1E5;
        border-left: 5px solid #8B4513;
        padding: 12px 18px;
        margin: 12px 0;
        font-style: italic;
        color: #3E2723;
        border-radius: 0 8px 8px 0;
    }
    .war-box {
        background-color: #FAF6F0;
        border: 1px solid #DFD3C3;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 15px;
    }
    .source-caption {
        font-size: 0.82rem;
        color: #6E6E6E;
        margin-top: -8px;
        margin-bottom: 12px;
    }
    </style>
""", unsafe_allow_html=True)

# --- HÀM TẢI ẢNH TỪ INTERNET CÓ USER-AGENT (CHỐNG LỖI HIỂN THỊ WIKIMEDIA) ---
@st.cache_data(show_spinner=False, ttl=3600)
def load_image_from_url(url):
    try:
        headers = {
            "User-Agent": "HistoryEncyclopediaApp/1.0 (https://streamlit.io; contact@example.com)"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        img = Image.open(BytesIO(response.content))
        return img
    except Exception:
        return None

# --- HÀM TRA CỨU TÓM TẮT & ẢNH TỪ WIKIPEDIA API ---
@st.cache_data(show_spinner=False, ttl=3600)
def fetch_wikipedia_info(query):
    try:
        search_results = wikipedia.search(query, results=1)
        if not search_results:
            return None
        page = wikipedia.page(search_results[0], auto_suggest=False)
        # Lọc lấy ảnh hợp lệ (jpg/png) từ bài viết Wikipedia
        valid_images = [
            img for img in page.images 
            if img.lower().endswith(('.jpg', '.jpeg', '.png')) and 'icon' not in img.lower() and 'logo' not in img.lower()
        ]
        return {
            "title": page.title,
            "summary": wikipedia.summary(search_results[0], sentences=5, auto_suggest=False),
            "url": page.url,
            "image": valid_images[0] if valid_images else None
        }
    except Exception:
        return None

# --- HEADER ---
st.markdown('<div class="main-title">🏛️ BÁCH KHOA LỊCH SỬ & VĂN HÓA NHÂN LOẠI</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Tư liệu tổng hợp từ Wikipedia & Lưu trữ lịch sử: Giai đoạn • Quốc gia • Chiến tranh • Vĩ nhân • Chiến binh & Vũ khí • Nghệ thuật</div>', unsafe_allow_html=True)

# --- THANH TÌM KIẾM ---
col_search, col_wiki_toggle = st.columns([3.2, 1])
with col_search:
    search_query = st.text_input(
        "🔍 Tìm kiếm lịch sử (nhập tên giai đoạn, quốc gia, cuộc chiến, vĩ nhân, chiến binh, vũ khí, tác phẩm...):",
        placeholder="Ví dụ: Samurai, Katana, Điện Biên Phủ, Phục Hưng, Van Gogh, Spartan, Thế chiến..."
    ).strip()

with col_wiki_toggle:
    st.write("")
    st.write("")
    enable_live_wiki = st.checkbox("🌐 Mở rộng tìm kiếm trực tiếp trên Wikipedia", value=True)

# --- SIDEBAR DANH MỤC ---
st.sidebar.title("📚 Danh Mục Lịch Sử")
categories = ["Tất cả danh mục"] + list(HISTORY_DB.keys())
selected_category = st.sidebar.radio("Chọn chuyên đề:", categories)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Nguồn dữ liệu & Hình ảnh:**\n"
    "- Wikimedia Commons (Public Domain / CC BY-SA)\n"
    "- Wikipedia Tiếng Việt API\n"
    "- Google Arts & Culture"
)

# --- HÀM HIỂN THỊ TỪNG CHỦ ĐỀ ---
def display_entry(category, item):
    with st.container(border=True):
        st.markdown(f"**Chuyên mục:** `{category}` | **Niên đại:** `{item['period']}`")
        st.header(item["title"])
        
        # Trích dẫn lịch sử
        if item.get("quote"):
            st.markdown(f'<div class="quote-box">{item["quote"]}</div>', unsafe_allow_html=True)
            
        st.write(item["summary"])
        
        # Nếu là mục Chiến tranh: Hiển thị bảng phân tích 6 yếu tố
        if "war_details" in item:
            st.markdown("#### ⚔️ Phân tích toàn diện cuộc chiến:")
            st.markdown('<div class="war-box">', unsafe_allow_html=True)
            w_cols = st.columns(2)
            details_list = list(item["war_details"].items())
            for idx, (k, v) in enumerate(details_list):
                with w_cols[idx % 2]:
                    st.markdown(f"**🔹 {k}:** {v}")
            st.markdown('</div>', unsafe_allow_html=True)
            
        # Hiển thị từng đoạn nội dung kèm hình ảnh minh họa riêng
        for sec in item.get("sections", []):
            st.markdown("---")
            col_text, col_img = st.columns([1.4, 1], gap="large")
            
            with col_text:
                st.subheader(f"📌 {sec['heading']}")
                st.write(sec["content"])
                
            with col_img:
                img = load_image_from_url(sec["image_url"])
                if img:
                    st.image(img, use_container_width=True)
                else:
                    # Fallback hiển thị trực tiếp bằng URL nếu PIL không đọc được định dạng đặc biệt
                    st.image(sec["image_url"], use_container_width=True)
                st.caption(f"🖼️ {sec['caption']}")
                st.markdown(f"<div class='source-caption'>🔗 Nguồn: {sec['source']}</div>", unsafe_allow_html=True)

        # Nút bấm tải thêm trích lược trực tiếp từ Wikipedia cho mục này
        with st.expander(f"📖 Đọc thêm trích lược từ Wikipedia về '{item['title']}'"):
            wiki_data = fetch_wikipedia_info(item.get("wiki_query", item["title"]))
            if wiki_data:
                st.write(wiki_data["summary"])
                st.markdown(f"👉 [Xem toàn văn bài viết gốc trên Wikipedia]({wiki_data['url']})")
            else:
                st.info("Không thể kết nối tới Wikipedia lúc này.")

# --- LỌC & HIỂN THỊ DỮ LIỆU ---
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
            # Gom toàn bộ nội dung chữ để tìm kiếm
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

# --- KẾT QUẢ TÌM KIẾM MỞ RỘNG TRỰC TIẾP TỪ WIKIPEDIA (KHI NGƯỜI DÙNG NHẬP TỪ KHÓA) ---
if query_lower and enable_live_wiki:
    st.markdown("---")
    st.subheader(f"🌐 Kết quả tra cứu trực tiếp từ Wikipedia cho từ khóa: '{search_query}'")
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
                    if live_wiki["image"]:
                        w_img = load_image_from_url(live_wiki["image"])
                        if w_img:
                            st.image(w_img, use_container_width=True)
                        else:
                            st.image(live_wiki["image"], use_container_width=True)
                        st.caption(f"Hình minh họa từ Wikipedia: {live_wiki['title']}")
        elif matched_count == 0:
            st.warning(f"Không tìm thấy dữ liệu nào khớp với từ khóa **'{search_query}'**.")
