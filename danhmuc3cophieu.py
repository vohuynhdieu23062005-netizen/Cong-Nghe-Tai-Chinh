import streamlit as st
import mysql.connector
import pandas as pd

# -------------------------------------------------------------
# 1. HÀM KẾT NỐI DATABASE MYSQL
# -------------------------------------------------------------
def is_mysql_configured():
    """Kiểm tra MySQL đã được cấu hình chưa."""
    try:
        _ = st.secrets["mysql"]
        return True
    except (KeyError, FileNotFoundError):
        # Kiểm tra localhost có sẵn không
        try:
            conn = mysql.connector.connect(
                host="localhost", port=3306,
                user="root", password="123456",
                database="danhmuc3cophieu",
                connection_timeout=3
            )
            conn.close()
            return True
        except Exception:
            return False

def get_db_connection():
    """Kết nối MySQL. Ưu tiên st.secrets, fallback localhost."""
    try:
        db_config = st.secrets["mysql"]
        return mysql.connector.connect(
            host=db_config["host"],
            port=int(db_config.get("port", 3306)),
            user=db_config["user"],
            password=db_config["password"],
            database=db_config["database"]
        )
    except (KeyError, FileNotFoundError):
        return mysql.connector.connect(
            host="localhost",
            port=3306,
            user="root",
            password="123456",
            database="danhmuc3cophieu"
        )

# -------------------------------------------------------------
# 2. HÀM LƯU LỊCH SỬ VÀO DATABASE
# -------------------------------------------------------------
def save_search_history(cp1, w1, cp2, w2, cp3, w3):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            INSERT INTO lich_su_danh_muc (ma_cp1, ty_trong1, ma_cp2, ty_trong2, ma_cp3, ty_trong3)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        # Ép kiểu rõ ràng để tránh lỗi kiểu dữ liệu
        params = (str(cp1), float(w1), str(cp2), float(w2), str(cp3), float(w3))
        cursor.execute(query, params)
        
        # Bắt buộc commit để lưu vào DB
        conn.commit()
        
        return True
    except Exception as e:
        st.error(f"❌ Lỗi khi lưu vào MySQL: {e}")
        import traceback
        st.code(traceback.format_exc())
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# -------------------------------------------------------------
# 3. HÀM ĐỌC LỊCH SỬ TỪ DATABASE
# -------------------------------------------------------------
def get_history():
    try:
        conn = get_db_connection()
        query = "SELECT * FROM lich_su_danh_muc ORDER BY thoi_gian DESC LIMIT 10;"
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Lỗi khi tải lịch sử: {e}")
        return pd.DataFrame()

# -------------------------------------------------------------
# 4. GIAO DIỆN STREAMLIT & XỬ LÝ LƯU
# -------------------------------------------------------------
st.title("📊 Phân Tích Danh Mục Đầu Tư 3 Cổ Phiếu")

# Lấy thông số từ Sidebar
st.sidebar.header("⚙️ Cấu hình Tham số")
cp1 = st.sidebar.text_input("Mã CP 1", "VIC.VN")
w1 = st.sidebar.number_input("Tỷ trọng CP 1 (%)", value=40)

cp2 = st.sidebar.text_input("Mã CP 2", "MWG.VN")
w2 = st.sidebar.number_input("Tỷ trọng CP 2 (%)", value=30)

cp3 = st.sidebar.text_input("Mã CP 3", "TCB.VN")
w3 = st.sidebar.number_input("Tỷ trọng CP 3 (%)", value=30)

# Kiểm tra MySQL có sẵn không (cache để không check mỗi lần rerun)
MYSQL_AVAILABLE = is_mysql_configured()

# Nút thực hiện Phân tích & Lưu Lịch sử
if st.sidebar.button("🚀 Phân Tích & Lưu"):
    if w1 + w2 + w3 != 100:
        st.error("⚠️ Tổng tỷ trọng 3 cổ phiếu phải bằng 100%!")
    elif not MYSQL_AVAILABLE:
        st.warning("⚠️ Chưa cấu hình MySQL. Vào Settings → Secrets trên Streamlit Cloud để thêm thông tin kết nối MySQL.")
    else:
        if save_search_history(cp1, w1, cp2, w2, cp3, w3):
            st.success("✅ Đã lưu lịch sử tra cứu vào CSDL!")
            st.rerun()
        else:
            st.warning("⚠️ Không thể lưu lịch sử. Xem lỗi phía trên.")

# -------------------------------------------------------------
# 5. HIỂN THỊ CÁC TAB KẾT QUẢ & TAB LỊCH SỬ
# -------------------------------------------------------------
tab1, tab2, tab3, tab4, tab_history = st.tabs([
    "📊 Tổng quan & Chỉ số", 
    "📈 Diễn biến Giá", 
    "⚖️ So sánh Tăng trưởng", 
    "📖 Công thức", 
    "📜 Lịch sử tra cứu"
])

with tab1:
    st.write("Nội dung phân tích tổng quan...")

with tab_history:
    st.subheader("📜 Lịch Sử Tra Cứu (10 lần mới nhất)")
    if not MYSQL_AVAILABLE:
        st.warning("⚠️ Chưa kết nối được MySQL. Để sử dụng tính năng lưu lịch sử, hãy cấu hình MySQL trong Settings → Secrets trên Streamlit Cloud.")
    else:
        history_df = get_history()
        if not history_df.empty:
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("Chưa có lịch sử tra cứu nào.")
