import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# --- 1. ตั้งค่าหน้าเว็บ ---
st.set_page_config(page_title="My Trading Journal", page_icon="📒", layout="wide")

# CSS ปรับแต่งธีม
st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 1.8rem !important; }
    h3 { border-bottom: 2px solid #444; padding-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

# --- 2. ระบบจัดการข้อมูล (Session State) ---
# หมายเหตุ: ข้อมูลในนี้จะหายไปเมื่อ Refresh หน้าเว็บ (สำหรับการใช้งานจริงควรต่อ Google Sheets/Database)
if 'transactions' not in st.session_state:
    st.session_state.transactions = pd.DataFrame(columns=['Date', 'Type', 'Ticker', 'Amount', 'Note'])

# ฟังก์ชันเพิ่มรายการ
def add_transaction(date, type_, ticker, amount, note):
    new_data = pd.DataFrame({
        'Date': [date],
        'Type': [type_],
        'Ticker': [ticker],
        'Amount': [amount],
        'Note': [note]
    })
    st.session_state.transactions = pd.concat([st.session_state.transactions, new_data], ignore_index=True)

# --- 3. Sidebar: ฟอร์มบันทึกรายการ ---
with st.sidebar:
    st.header("📝 บันทึกรายการใหม่")
    
    with st.form("entry_form", clear_on_submit=True):
        date_input = st.date_input("วันที่", datetime.now())
        type_input = st.selectbox("ประเภทรายการ", ["Deposit (ฝากเงิน)", "Withdraw (ถอนเงิน)", "Dividend (ปันผล)", "Realized Gain (กำไรขาย)", "Realized Loss (ขาดทุนขาย)", "Fee (ค่าธรรมเนียม)"])
        ticker_input = st.text_input("หุ้น/Ticker (ถ้ามี)", "").upper()
        amount_input = st.number_input("จำนวนเงิน ($)", min_value=0.0, format="%.2f")
        note_input = st.text_input("บันทึกช่วยจำ", "")
        
        submitted = st.form_submit_button("💾 บันทึกข้อมูล")
        
        if submitted:
            # ปรับเครื่องหมายบวก/ลบ ตามประเภท
            final_amount = amount_input
            if type_input in ["Withdraw (ถอนเงิน)", "Realized Loss (ขาดทุนขาย)", "Fee (ค่าธรรมเนียม)"]:
                final_amount = -amount_input
            
            add_transaction(date_input, type_input, ticker_input, final_amount, note_input)
            st.success("บันทึกสำเร็จ!")

# --- 4. หน้า Dashboard หลัก ---
st.title("📒 My Trading Journal & Cashflow")
st.caption("บันทึกรายรับ-รายจ่าย และกระแสเงินสดของพอร์ต")

if not st.session_state.transactions.empty:
    df = st.session_state.transactions
    
    # คำนวณยอดรวม
    total_balance = df['Amount'].sum()
    total_income = df[df['Amount'] > 0]['Amount'].sum()
    total_expense = df[df['Amount'] < 0]['Amount'].sum()

    # --- 4.1 Scorecard ---
    c1, c2, c3 = st.columns(3)
    c1.metric("💰 Cash Balance (คงเหลือ)", f"${total_balance:,.2f}")
    c2.metric("📈 Total Inflow (เงินเข้า)", f"${total_income:,.2f}", delta="Deposit, Gain, Div")
    c3.metric("📉 Total Outflow (เงินออก)", f"${total_expense:,.2f}", delta_color="inverse", delta="Withdraw, Loss, Fee")

    st.markdown("---")

    # --- 4.2 Charts ---
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.subheader("📊 สัดส่วนรายการ (By Type)")
        # จัดกลุ่มข้อมูลตามประเภท
        df_grouped = df.groupby('Type')['Amount'].sum().reset_index()
        df_grouped['Abs_Amount'] = df_grouped['Amount'].abs() # ใช้ค่าสัมบูรณ์ทำกราฟ
        
        fig_pie = px.pie(df_grouped, values='Abs_Amount', names='Type', hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_chart2:
        st.subheader("🌊 กระแสเงินสด (Cashflow Over Time)")
        # กราฟแท่งรายวัน
        fig_bar = px.bar(df, x='Date', y='Amount', color='Type', title="Timeline ธุรกรรม")
        st.plotly_chart(fig_bar, use_container_width=True)

    # --- 4.3 ตารางข้อมูล (Transaction Log) ---
    st.subheader("📜 ประวัติรายการทั้งหมด")
    
    # แต่งสีตาราง
    def color_amount(val):
        color = '#28a745' if val >= 0 else '#dc3545'
        return f'color: {color}; font-weight: bold;'

    st.dataframe(
        df.sort_index(ascending=False).style.format({"Amount": "${:,.2f}"}).applymap(color_amount, subset=['Amount']),
        use_container_width=True
    )
    
    # ปุ่มล้างข้อมูล
    if st.button("🗑️ ล้างข้อมูลทั้งหมด (Reset)"):
        st.session_state.transactions = pd.DataFrame(columns=['Date', 'Type', 'Ticker', 'Amount', 'Note'])
        st.rerun()

else:
    st.info("👋 ยังไม่มีรายการบันทึก กรุณาเพิ่มรายการแรกที่เมนูด้านซ้ายครับ")
    # ข้อมูลตัวอย่าง (Demo Data) เพื่อให้เห็นภาพ
    if st.button("Load Demo Data"):
        add_transaction(datetime.now(), "Deposit (ฝากเงิน)", "", 1000, "Initial Deposit")
        add_transaction(datetime.now(), "Buy Stock", "AAPL", -150, "Buy 1 Share") # Buy is technically cash out from balance
        add_transaction(datetime.now(), "Dividend (ปันผล)", "KO", 5.20, "Q3 Dividend")
        add_transaction(datetime.now(), "Fee (ค่าธรรมเนียม)", "", -1.50, "Trading Fee")
        st.rerun()