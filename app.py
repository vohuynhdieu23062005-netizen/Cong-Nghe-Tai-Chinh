import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import date, timedelta

# ==========================================
# CẤU HÌNH TRANG (PAGE CONFIG)
# ==========================================
st.set_page_config(
    page_title="Phân tích Danh mục 3 Cổ phiếu",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM CSS (PREMIUM STYLE)
# ==========================================
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        /* Toàn bộ ứng dụng sử dụng font chữ hiện đại */
        html, body, [class*="css"], .stApp {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        
        /* Hiệu ứng tiêu đề chính với Gradient nổi bật */
        .main-title {
            font-size: 2.8rem;
            font-weight: 800;
            background: linear-gradient(135deg, #00B4DB, #0083B0, #10B981);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 5px;
            padding-bottom: 5px;
        }
        
        .sub-title {
            font-size: 1.1rem;
            color: var(--text-color);
            opacity: 0.8;
            margin-bottom: 25px;
            font-weight: 400;
        }
        
        /* CSS cho Custom Card Chỉ số (Glassmorphism) */
        .metric-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-bottom: 25px;
        }
        
        .custom-card {
            background-color: var(--secondary-background-color);
            border: 1px solid rgba(128, 128, 128, 0.15);
            border-radius: 16px;
            padding: 24px;
            text-align: center;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }
        
        .custom-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.12);
            border-color: #00B4DB;
        }
        
        .custom-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: linear-gradient(90deg, #00B4DB, #10B981);
        }
        
        .card-label {
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: var(--text-color);
            opacity: 0.7;
            font-weight: 600;
            margin-bottom: 8px;
        }
        
        .card-value {
            font-size: 2.2rem;
            font-weight: 800;
            color: var(--text-color);
            margin: 10px 0;
            line-height: 1;
        }
        
        .card-desc {
            font-size: 0.78rem;
            color: var(--text-color);
            opacity: 0.6;
            line-height: 1.4;
        }
        
        /* Sidebar styling */
        .css-1542moe, .stSidebar {
            background-color: var(--secondary-background-color);
        }
        
        /* Style cho bảng */
        .stTable {
            border-radius: 12px;
            overflow: hidden;
        }
    </style>
""", unsafe_allow_html=True)

# Tên công ty mặc định (fallback)
COMPANY_NAMES = {
    "FPT.VN": "Công ty Cổ phần FPT",
    "VCB.VN": "Ngân hàng TMCP Ngoại thương Việt Nam (Vietcombank)",
    "HPG.VN": "Tập đoàn Hòa Phát",
    "^VNINDEX.VN": "Chỉ số VN-Index",
    "0P0000HY8X.VN": "Chỉ số VN-Index"
}

def get_company_name(symbol):
    if symbol in COMPANY_NAMES:
        return COMPANY_NAMES[symbol]
    try:
        ticker = yf.Ticker(symbol)
        # Lấy tên ngắn hoặc dài
        name = ticker.info.get("longName", ticker.info.get("shortName", symbol))
        return name
    except Exception:
        return symbol

# ==========================================
# SIDEBAR - THÔNG TIN ĐẦU VÀO
# ==========================================
st.sidebar.markdown("### ⚙️ Cấu hình Tham số")

st.sidebar.markdown("#### **Cổ phiếu & Tỷ trọng**")
ticker1 = st.sidebar.text_input("Mã cổ phiếu 1", "FPT.VN").upper().strip()
w1 = st.sidebar.number_input("Tỷ trọng CP 1 (%)", min_value=0.0, max_value=100.0, value=40.0, step=5.0)

ticker2 = st.sidebar.text_input("Mã cổ phiếu 2", "VCB.VN").upper().strip()
w2 = st.sidebar.number_input("Tỷ trọng CP 2 (%)", min_value=0.0, max_value=100.0, value=30.0, step=5.0)

ticker3 = st.sidebar.text_input("Mã cổ phiếu 3", "HPG.VN").upper().strip()
w3 = st.sidebar.number_input("Tỷ trọng CP 3 (%)", min_value=0.0, max_value=100.0, value=30.0, step=5.0)

st.sidebar.markdown("---")
st.sidebar.markdown("#### **Tham số Thị trường**")
benchmark = st.sidebar.text_input("Mã chỉ số thị trường (Benchmark)", "^VNINDEX.VN").upper().strip()
risk_free_rate = st.sidebar.number_input("Lãi suất phi rủi ro (%/năm)", min_value=0.0, max_value=20.0, value=4.5, step=0.1) / 100

st.sidebar.markdown("---")
st.sidebar.markdown("#### **Khoảng thời gian**")
start_date = st.sidebar.date_input("Ngày bắt đầu", date(2023, 1, 1))

# Xử lý nếu ngày bắt đầu rơi vào cuối tuần (Thứ 7 hoặc Chủ nhật)
# → Tự động tiến tới ngày Thứ 2 (ngày giao dịch đầu tiên của tuần kế tiếp)
original_start_date = start_date
if start_date.weekday() == 5:  # Thứ 7
    start_date = start_date + timedelta(days=2)
elif start_date.weekday() == 6:  # Chủ nhật
    start_date = start_date + timedelta(days=1)

if start_date != original_start_date:
    st.sidebar.info(f"📅 Ngày bắt đầu ({original_start_date.strftime('%d/%m/%Y')}) rơi vào cuối tuần. Tự động điều chỉnh về **{start_date.strftime('%d/%m/%Y')}** (Thứ 2 - ngày giao dịch đầu tuần).")

end_date = st.sidebar.date_input("Ngày kết thúc", date.today())

# Xử lý nếu ngày kết thúc rơi vào cuối tuần (Thứ 7 hoặc Chủ nhật)
# → Tự động lùi về ngày Thứ 6 (ngày giao dịch cuối cùng trong tuần)
original_end_date = end_date
if end_date.weekday() == 5:  # Thứ 7
    end_date = end_date - timedelta(days=1)
elif end_date.weekday() == 6:  # Chủ nhật
    end_date = end_date - timedelta(days=2)

if end_date != original_end_date:
    st.sidebar.info(f"📅 Ngày kết thúc ({original_end_date.strftime('%d/%m/%Y')}) rơi vào cuối tuần. Tự động điều chỉnh về **{end_date.strftime('%d/%m/%Y')}** (Thứ 6 - ngày giao dịch cuối tuần).")

tickers = [ticker1, ticker2, ticker3]
weights = np.array([w1, w2, w3]) / 100

# ==========================================
# KIỂM TRA ĐẦU VÀO HỢP LỆ
# ==========================================
if abs(weights.sum() - 1.0) > 0.0001:
    st.error("⚠️ **Tổng tỷ trọng của 3 cổ phiếu phải bằng 100%.** Vui lòng kiểm tra lại tỷ trọng trong Sidebar.")
    st.stop()

if start_date >= end_date:
    st.error("⚠️ **Ngày bắt đầu phải nhỏ hơn ngày kết thúc.** Vui lòng cấu hình lại khoảng thời gian.")
    st.stop()

# ==========================================
# HÀM TẢI DỮ LIỆU
# ==========================================
@st.cache_data(show_spinner="Đang tải dữ liệu từ Yahoo Finance...")
def download_close_price(symbol, start, end):
    try:
        data = yf.download(
            symbol,
            start=start,
            end=end,
            auto_adjust=True,
            progress=False
        )
        if data.empty:
            return pd.Series(dtype=float, name=symbol)
        
        # Xử lý MultiIndex nếu có
        if isinstance(data.columns, pd.MultiIndex):
            if "Close" in data.columns.levels[0]:
                close = data.xs("Close", axis=1, level=0)
            else:
                close = data.xs("Close", axis=1, level=1)
        else:
            close = data["Close"]
            
        # Nếu vẫn là DataFrame, lấy cột đầu tiên đại diện cho mã đó
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
            
        close.name = symbol
        return close
    except Exception as e:
        st.warning(f"Không thể tải dữ liệu cho mã {symbol}: {e}")
        return pd.Series(dtype=float, name=symbol)

# ==========================================
# TẢI DỮ LIỆU CHÍNH
# ==========================================
price_list = []
actual_benchmark = benchmark

with st.spinner("Đang kết nối Yahoo Finance và tải dữ liệu lịch sử..."):
    for ticker in tickers:
        p = download_close_price(ticker, start_date, end_date)
        if not p.empty:
            price_list.append(p)
            
    # Xử lý tự động fallback cho VNINDEX
    if benchmark in ["^VNINDEX.VN", "^VNINDEX"]:
        market_price = download_close_price(benchmark, start_date, end_date)
        if market_price.empty:
            st.info("💡 Mã Benchmark '^VNINDEX.VN' không có dữ liệu trực tiếp trên Yahoo Finance. Tự động sử dụng mã thay thế hoạt động: '0P0000HY8X.VN' (Vietnam VN Index).")
            actual_benchmark = "0P0000HY8X.VN"
            market_price = download_close_price(actual_benchmark, start_date, end_date)
    else:
        market_price = download_close_price(benchmark, start_date, end_date)

if len(price_list) < 3 or market_price.empty:
    st.error("❌ **Không thể tải đầy đủ dữ liệu cho cả 3 cổ phiếu hoặc Benchmark.**\nHãy kiểm tra lại kết nối internet, mã cổ phiếu hoặc khoảng thời gian đầu vào.")
    st.stop()

# Ghép dữ liệu thành một bảng chung
try:
    stock_prices = pd.concat(price_list, axis=1)
    prices = stock_prices.join(market_price, how="inner").dropna()
    
    if prices.empty or len(prices) < 2:
        st.error("❌ **Không có đủ dữ liệu khớp ngày giữa các cổ phiếu và thị trường.** Vui lòng chọn khoảng thời gian rộng hơn hoặc các cổ phiếu khác.")
        st.stop()
except Exception as e:
    st.error(f"❌ Lỗi khi xử lý dữ liệu: {e}")
    st.stop()

# ==========================================
# TIÊU ĐỀ CHÍNH
# ==========================================
st.markdown('<h1 class="main-title">📈 Phân tích Hiệu quả Danh mục Đầu tư 3 Cổ phiếu</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Ứng dụng trực quan hóa biến động giá và đo lường rủi ro hệ thống, hiệu suất điều chỉnh theo rủi ro (Sharpe, Treynor, Jensen Alpha) theo lý thuyết tài chính hiện đại.</p>', unsafe_allow_html=True)

# ==========================================
# TÍNH TOÁN LỢI SUẤT & CHỈ SỐ
# ==========================================
# Lợi suất ngày
stock_returns = prices[tickers].pct_change().dropna()
market_returns = prices[actual_benchmark].pct_change().dropna()

# Lọc các ngày giao dịch chung
common_data = stock_returns.join(market_returns.rename("MARKET"), how="inner").dropna()
stock_returns = common_data[tickers]
market_returns = common_data["MARKET"]

# Lợi suất danh mục (Rp = w1*r1 + w2*r2 + w3*r3)
portfolio_returns = stock_returns.dot(weights)

TRADING_DAYS = 252

# Tính chỉ số năm hóa
portfolio_return_annual = portfolio_returns.mean() * TRADING_DAYS
portfolio_risk_annual = portfolio_returns.std() * np.sqrt(TRADING_DAYS)
market_return_annual = market_returns.mean() * TRADING_DAYS
market_risk_annual = market_returns.std() * np.sqrt(TRADING_DAYS)

# Beta = Cov(Rp, Rm) / Var(Rm)
cov_matrix = np.cov(portfolio_returns, market_returns)
beta = cov_matrix[0, 1] / cov_matrix[1, 1]

# Sharpe = (Rp - Rf) / Risk_p
sharpe_ratio = (portfolio_return_annual - risk_free_rate) / portfolio_risk_annual

# Treynor = (Rp - Rf) / Beta
if beta != 0:
    treynor_ratio = (portfolio_return_annual - risk_free_rate) / beta
else:
    treynor_ratio = np.nan

# Jensen's Alpha = Rp - [Rf + Beta * (Rm - Rf)]
jensen_alpha = portfolio_return_annual - (
    risk_free_rate + beta * (market_return_annual - risk_free_rate)
)

# ==========================================
# CẤU TRÚC GIAO DIỆN DẠNG TAB
# ==========================================
tab_overview, tab_prices, tab_growth, tab_formulas = st.tabs([
    "📊 Tổng quan & Chỉ số",
    "📈 Diễn biến Giá Cổ phiếu",
    "⚖️ So sánh Tăng trưởng",
    "📖 Công thức & Ý nghĩa"
])

# ------------------------------------------
# TAB 1: TỔNG QUAN & CHỈ SỐ
# ------------------------------------------
with tab_overview:
    col_left, col_right = st.columns([2, 3])
    
    with col_left:
        st.markdown("### 📊 Thông tin Danh mục")
        
        # Tạo bảng thông tin cổ phiếu bao gồm Tên đầy đủ
        company_names_list = [get_company_name(ticker) for ticker in tickers]
        portfolio_info = pd.DataFrame({
            "Mã cổ phiếu": tickers,
            "Tên doanh nghiệp": company_names_list,
            "Tỷ trọng phân bổ": [f"{w:.1f}%" for w in [w1, w2, w3]]
        })
        st.table(portfolio_info)
        
        st.markdown("##### Tham số thiết lập:")
        st.write(f"- **Chỉ số tham chiếu (Benchmark):** `{benchmark}` ({get_company_name(actual_benchmark)})")
        st.write(f"- **Lãi suất phi rủi ro:** `{risk_free_rate*100:.2f}% / năm`")
        st.write(f"- **Số ngày giao dịch thực tế:** `{len(prices)} ngày` (từ {prices.index[0].strftime('%d/%m/%Y')} đến {prices.index[-1].strftime('%d/%m/%Y')})")

    with col_right:
        st.markdown("### 🎯 Chỉ số Hiệu quả Danh mục (Năm hóa)")
        
        # Vẽ các Card chỉ số tùy chỉnh bằng HTML & CSS
        cards_html = f"""
        <div class="metric-container">
            <div class="custom-card">
                <div class="card-label">Return Năm hóa</div>
                <div class="card-value" style="color: #10B981;">{portfolio_return_annual*100:.2f}%</div>
                <div class="card-desc">Lợi suất trung bình kỳ vọng của danh mục quy về đơn vị năm.</div>
            </div>
            <div class="custom-card">
                <div class="card-label">Risk Năm hóa</div>
                <div class="card-value" style="color: #EF4444;">{portfolio_risk_annual*100:.2f}%</div>
                <div class="card-desc">Độ lệch chuẩn năm hóa, biểu thị mức độ biến động tổng thể.</div>
            </div>
            <div class="custom-card">
                <div class="card-label">Hệ số Beta</div>
                <div class="card-value" style="color: #6366F1;">{beta:.3f}</div>
                <div class="card-desc">Độ nhạy cảm của danh mục so với Benchmark ({actual_benchmark}).</div>
            </div>
        </div>
        <div class="metric-container">
            <div class="custom-card">
                <div class="card-label">Sharpe Ratio</div>
                <div class="card-value" style="color: #F59E0B;">{sharpe_ratio:.3f}</div>
                <div class="card-desc">Lợi nhuận vượt trội thu được trên mỗi đơn vị tổng rủi ro.</div>
            </div>
            <div class="custom-card">
                <div class="card-label">Treynor Ratio</div>
                <div class="card-value" style="color: #8B5CF6;">{treynor_ratio:.3f}</div>
                <div class="card-desc">Lợi nhuận vượt trội thu được trên mỗi đơn vị rủi ro hệ thống.</div>
            </div>
            <div class="custom-card">
                <div class="card-label">Jensen's Alpha</div>
                <div class="card-value" style="color: #06B6D4;">{jensen_alpha*100:.2f}%</div>
                <div class="card-desc">Khả năng tạo lợi nhuận vượt kỳ vọng CAPM của người quản lý.</div>
            </div>
        </div>
        """
        st.markdown(cards_html, unsafe_allow_html=True)
        
    st.markdown("---")
    
    # BẢNG TỔNG HỢP KẾT QUẢ CỤ THỂ
    st.markdown("### 📋 Bảng tổng hợp kết quả chi tiết")
    summary = pd.DataFrame({
        "Chỉ số tài chính": [
            "Lợi suất năm hóa (Annualized Return)",
            "Mức độ biến động năm hóa (Annualized Risk)",
            "Hệ số Beta (Market Sensitivity)",
            "Tỷ số Sharpe (Sharpe Ratio)",
            "Tỷ số Treynor (Treynor Ratio)",
            "Chỉ số Jensen's Alpha"
        ],
        "Giá trị": [
            f"{portfolio_return_annual * 100:.2f}%",
            f"{portfolio_risk_annual * 100:.2f}%",
            f"{beta:.3f}",
            f"{sharpe_ratio:.3f}",
            f"{treynor_ratio:.3f}",
            f"{jensen_alpha * 100:.2f}%"
        ],
        "Ý nghĩa thực tiễn": [
            "Tốc độ sinh lời trung bình mỗi năm của danh mục.",
            "Rủi ro tổng thể đo bằng độ lệch chuẩn. Càng cao thì biến động giá càng lớn.",
            "Beta > 1: danh mục biến động mạnh hơn thị trường; Beta < 1: ít biến động hơn.",
            "Đo lường hiệu quả sinh lời trên một đơn vị tổng rủi ro. Sharpe > 1 được coi là tốt.",
            "Đo lường hiệu quả sinh lời dựa trên rủi ro hệ thống (Beta). Hữu ích cho danh mục đa dạng hóa tốt.",
            "Thặng dư lợi nhuận so với mô hình CAPM. Alpha > 0 thể hiện danh mục hiệu quả vượt trội."
        ]
    })
    st.dataframe(summary, use_container_width=True)

    st.markdown("---")

    # NHẬN XÉT TỰ ĐỘNG CHUYÊN NGHIỆP
    st.markdown("### 💬 Nhận xét và Đánh giá Tự động")
    
    # Đánh giá Sharpe
    if sharpe_ratio > 1.0:
        st.success(f"🌟 **Tỷ số Sharpe đạt mức xuất sắc ({sharpe_ratio:.2f})**: Danh mục của bạn tạo ra mức lợi nhuận vượt trội so với rủi ro gánh chịu. Đây là dấu hiệu của cấu trúc danh mục tối ưu.")
    elif sharpe_ratio > 0.5:
        st.info(f"👍 **Tỷ số Sharpe khá tốt ({sharpe_ratio:.2f})**: Danh mục đem lại hiệu suất sinh lời điều chỉnh theo rủi ro ở mức chấp nhận được, cao hơn lãi suất phi rủi ro đáng kể.")
    elif sharpe_ratio > 0:
        st.warning(f"⚠️ **Tỷ số Sharpe dương nhưng thấp ({sharpe_ratio:.2f})**: Lợi nhuận bù đắp rủi ro chưa thực sự hấp dẫn. Có thể xem xét cơ cấu lại tỷ trọng.")
    else:
        st.error(f"❌ **Tỷ số Sharpe âm ({sharpe_ratio:.2f})**: Danh mục có hiệu quả kém hơn việc gửi tiết kiệm không rủi ro ({risk_free_rate*100:.2f}%). Bạn nên cân nhắc điều chỉnh cổ phiếu hoặc rút vốn.")

    # Đánh giá Jensen Alpha
    if jensen_alpha > 0.02:
        st.success(f"📈 **Jensen's Alpha tích cực (+{jensen_alpha*100:.2f}%)**: Danh mục này đã đánh bại kỳ vọng của thị trường dựa trên mô hình định giá tài sản vốn (CAPM). Bạn đang tạo ra lợi nhuận vượt trội.")
    elif jensen_alpha >= 0:
        st.info(f"🤝 **Jensen's Alpha cân bằng (+{jensen_alpha*100:.2f}%)**: Hiệu quả danh mục tương đương với mức kỳ vọng dựa trên mức độ rủi ro hệ thống.")
    else:
        st.error(f"📉 **Jensen's Alpha âm ({jensen_alpha*100:.2f}%)**: Danh mục sinh lời kém hơn kỳ vọng đối với mức rủi ro hệ thống hiện có. Điều này có nghĩa là bạn đang chịu nhiều rủi ro hơn nhưng lợi nhuận không tương xứng.")

# ------------------------------------------
# TAB 2: BIỂU ĐỒ GIÁ CỔ PHIẾU CHUẨN HÓA
# ------------------------------------------
with tab_prices:
    st.markdown("### 📈 Biểu đồ Giá cổ phiếu đã chuẩn hóa (Gốc 100)")
    st.markdown("Việc đưa giá cổ phiếu về cùng mốc **100** tại ngày đầu kỳ giúp dễ dàng so sánh hiệu suất tăng trưởng tương đối giữa các cổ phiếu có giá trị danh nghĩa khác nhau.")
    
    # Tính giá chuẩn hóa
    normalized_prices = prices[tickers] / prices[tickers].iloc[0] * 100
    
    # Vẽ biểu đồ tương tác bằng Plotly
    fig_prices = go.Figure()
    
    colors = ['#10B981', '#6366F1', '#F59E0B']
    for idx, ticker in enumerate(tickers):
        fig_prices.add_trace(go.Scatter(
            x=normalized_prices.index,
            y=normalized_prices[ticker],
            mode='lines',
            name=f"{ticker} ({get_company_name(ticker)})",
            line=dict(width=2.5, color=colors[idx]),
            hovertemplate="<b>%{x|%d/%m/%Y}</b><br>" + ticker + ": %{y:.2f}<extra></extra>"
        ))
        
    fig_prices.update_layout(
        xaxis_title="Ngày giao dịch",
        yaxis_title="Giá trị chuẩn hóa (Bắt đầu từ 100)",
        hovermode="x unified",
        margin=dict(l=20, r=20, t=10, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)'),
        yaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)')
    )
    
    st.plotly_chart(fig_prices, use_container_width=True, theme="streamlit")

# ------------------------------------------
# TAB 3: SO SÁNH TĂNG TRƯỞNG DANH MỤC
# ------------------------------------------
with tab_growth:
    st.markdown("### ⚖️ Tích lũy Tăng trưởng: Danh mục đầu tư vs Thị trường")
    st.markdown("Biểu đồ thể hiện mức tăng trưởng lũy kế của 100 đồng đầu tư vào Danh mục đầu tư so với 100 đồng đầu tư vào chỉ số Thị trường (Benchmark) bắt đầu từ đầu kỳ.")
    
    # Tính tăng trưởng tích lũy bắt đầu từ 100
    portfolio_growth = pd.concat([pd.Series(1.0, index=[prices.index[0]]), (1 + portfolio_returns).cumprod()]) * 100
    market_growth = pd.concat([pd.Series(1.0, index=[prices.index[0]]), (1 + market_returns).cumprod()]) * 100
    
    # Vẽ biểu đồ tương tác bằng Plotly
    fig_growth = go.Figure()
    
    fig_growth.add_trace(go.Scatter(
        x=portfolio_growth.index,
        y=portfolio_growth,
        mode='lines',
        name="Danh mục đầu tư của bạn",
        line=dict(width=3, color='#10B981'),
        hovertemplate="<b>%{x|%d/%m/%Y}</b><br>Danh mục: %{y:.2f}%<extra></extra>"
    ))
    
    fig_growth.add_trace(go.Scatter(
        x=market_growth.index,
        y=market_growth,
        mode='lines',
        name=f"Thị trường ({actual_benchmark})",
        line=dict(width=2.5, color='#64748B', dash='dash'),
        hovertemplate="<b>%{x|%d/%m/%Y}</b><br>Thị trường: %{y:.2f}%<extra></extra>"
    ))
    
    fig_growth.update_layout(
        xaxis_title="Ngày giao dịch",
        yaxis_title="Giá trị tài sản tích lũy (Gốc 100)",
        hovermode="x unified",
        margin=dict(l=20, r=20, t=10, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)'),
        yaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)')
    )
    
    st.plotly_chart(fig_growth, use_container_width=True, theme="streamlit")

# ------------------------------------------
# TAB 4: CÔNG THỨC & Ý NGHĨA
# ------------------------------------------
with tab_formulas:
    st.markdown("### 📖 Chi tiết Công thức và Định nghĩa Tài chính")
    
    st.markdown("""
    #### 1. Lợi suất Danh mục ($R_p$)
    Lợi suất của danh mục là trung bình có trọng số lợi suất của các tài sản cấu thành:
    $$R_p = w_1 \\cdot r_1 + w_2 \\cdot r_2 + w_3 \\cdot r_3$$
    *Trong đó $w_i$ là tỷ trọng và $r_i$ là lợi suất của cổ phiếu $i$.*
    
    #### 2. Lợi suất & Rủi ro Năm hóa (Annualized Return & Risk)
    Để đưa các chỉ số đo lường theo ngày về đơn vị năm nhằm dễ so sánh:
    - **Lợi suất năm hóa:**
      $$\\text{Return}_{\\text{năm}} = \\text{Mean}(R_{p,\\text{ngày}}) \\times 252$$
    - **Rủi ro năm hóa:**
      $$\\text{Risk}_{\\text{năm}} = \\text{Std}(R_{p,\\text{ngày}}) \\times \\sqrt{252}$$
    *(Với số ngày giao dịch quy ước một năm là 252 ngày).*

    #### 3. Hệ số Beta (Rủi ro hệ thống)
    Đo lường mức độ nhạy cảm biến động của danh mục đầu tư đối với thị trường:
    $$\\beta = \\frac{\\text{Cov}(R_p, R_m)}{\\text{Var}(R_m)}$$
    - $\\beta = 1$: Biến động cùng chiều và bằng mức biến động thị trường.
    - $\\beta > 1$: Biến động mạnh hơn thị trường (rủi ro cao hơn, sinh lời cao hơn khi thị trường tăng và ngược lại).
    - $\\beta < 1$: Biến động ít hơn thị trường (an toàn hơn).

    #### 4. Tỷ số Sharpe (Sharpe Ratio)
    Đo lường hiệu suất sinh lời thặng dư trên mỗi đơn vị tổng rủi ro (độ lệch chuẩn):
    $$\\text{Sharpe} = \\frac{R_p - R_f}{\\sigma_p}$$
    *Trong đó $R_f$ là lãi suất phi rủi ro, $\\sigma_p$ là rủi ro năm hóa của danh mục.*

    #### 5. Tỷ số Treynor (Treynor Ratio)
    Đo lường hiệu suất sinh lời thặng dư trên mỗi đơn vị rủi ro hệ thống (Beta):
    $$\\text{Treynor} = \\frac{R_p - R_f}{\\beta}$$
    *Treynor Ratio phù hợp để đánh giá các danh mục đã đa dạng hóa tốt (loại bỏ hầu hết rủi ro phi hệ thống).*

    #### 6. Chỉ số Jensen's Alpha
    Đo lường phần lợi nhuận vượt trội của danh mục so với kỳ vọng lý thuyết của mô hình CAPM:
    $$\\alpha_{\\text{Jensen}} = R_p - [R_f + \\beta \\cdot (R_m - R_f)]$$
    - $\\alpha > 0$: Danh mục sinh lời tốt hơn kỳ vọng đối với mức rủi ro gánh chịu.
    - $\\alpha < 0$: Lợi nhuận thực tế chưa tương xứng với rủi ro hệ thống của danh mục.
    """)
