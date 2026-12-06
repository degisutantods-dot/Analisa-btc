import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import date, timedelta

st.set_page_config(page_title="Bitcoin 2029 | Research Dashboard", page_icon="₿", layout="wide")

st.title("₿ BITCOIN 2029")
st.caption("Long-term accumulation research • Data historis, siklus, risiko, dan simulasi virtual")
st.info(
    "Dashboard ini untuk penelitian dan simulasi, bukan rekomendasi membeli/menjual. "
    "BTC sangat volatil; jangan gunakan dana kebutuhan hidup, dana darurat, atau uang pinjaman."
)

@st.cache_data(ttl=900, show_spinner=False)
def load_btc(period="10y", interval="1d"):
    ticker = yf.Ticker("BTC-USD")
    df = ticker.history(period=period, interval=interval, auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.rename_axis("Date").reset_index()
    df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    return df

@st.cache_data(ttl=900, show_spinner=False)
def load_weekly():
    ticker = yf.Ticker("BTC-USD")
    df = ticker.history(period="max", interval="1wk", auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.rename_axis("Date").reset_index()
    df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    return df

def money(x):
    return f"${x:,.2f}"

with st.sidebar:
    st.header("Pengaturan simulasi")
    monthly_usd = st.number_input("Setoran virtual per bulan (USD)", min_value=1.0, value=50.0, step=10.0)
    start_date = st.date_input("Mulai simulasi", value=date(2021, 1, 1), min_value=date(2016, 1, 1), max_value=date.today())
    target_date = st.date_input("Tanggal evaluasi", value=date(2029, 12, 31), min_value=date.today())
    st.caption("Setoran hanya untuk simulasi DCA. Tidak ada transaksi sungguhan.")

with st.spinner("Mengambil data BTC dari Yahoo Finance..."):
    daily = load_btc()
    weekly = load_weekly()

if daily.empty:
    st.error("Data BTC tidak berhasil dimuat. Coba muat ulang beberapa saat lagi. Pastikan aplikasi memiliki akses internet.")
    st.stop()

daily = daily.sort_values("Date").dropna(subset=["Close"]).copy()
weekly = weekly.sort_values("Date").dropna(subset=["Close"]).copy()
latest = daily.iloc[-1]
prev = daily.iloc[-2] if len(daily) > 1 else latest
price = float(latest["Close"])
change = (price / float(prev["Close"]) - 1) * 100 if float(prev["Close"]) else 0

# Weekly 200-period moving average
if not weekly.empty:
    weekly["SMA200"] = weekly["Close"].rolling(200).mean()
    weekly["Drawdown"] = weekly["Close"] / weekly["Close"].cummax() - 1
    current_sma = float(weekly["SMA200"].dropna().iloc[-1]) if weekly["SMA200"].notna().any() else np.nan
    current_dd = float(weekly["Drawdown"].iloc[-1] * 100)
else:
    current_sma, current_dd = np.nan, np.nan

# KPI cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Harga BTC terbaru", money(price), f"{change:+.2f}% vs hari sebelumnya")
c2.metric("Tanggal data", latest["Date"].strftime("%d %b %Y"))
c3.metric("SMA 200 minggu", money(current_sma) if pd.notna(current_sma) else "Belum cukup data",
          "Di atas SMA" if pd.notna(current_sma) and price > current_sma else ("Di bawah SMA" if pd.notna(current_sma) else ""))
c4.metric("Drawdown dari puncak historis", f"{current_dd:.1f}%" if pd.notna(current_dd) else "N/A")

st.caption("Sumber harga: Yahoo Finance (BTC-USD). Harga dan indikator dapat terlambat, berubah, atau mengalami koreksi data.")

tab1, tab2, tab3, tab4 = st.tabs(["Ringkasan pasar", "Siklus & risiko", "Simulasi DCA", "Metodologi"])

with tab1:
    st.subheader("Pergerakan harga Bitcoin — 10 tahun")
    chart_df = daily.set_index("Date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=chart_df.index, y=chart_df["Close"], name="BTC (USD)", line=dict(width=1.5)))
    if not weekly.empty and weekly["SMA200"].notna().any():
        fig.add_trace(go.Scatter(x=weekly["Date"], y=weekly["SMA200"], name="SMA 200 minggu", line=dict(width=2)))
    fig.update_layout(height=520, yaxis_title="Harga (USD)", xaxis_title="", hovermode="x unified",
                      legend=dict(orientation="h", y=1.02, x=0))
    fig.update_yaxes(type="log", title="Harga (USD, skala log)")
    st.plotly_chart(fig, use_container_width=True)

    # Annual returns from daily closes
    annual = daily.set_index("Date")["Close"].resample("YE").last().dropna()
    annual_ret = annual.pct_change() * 100
    annual_table = pd.DataFrame({"Tahun": annual.index.year.astype(str), "Return tahunan (%)": annual_ret.values})
    if len(annual_table):
        st.subheader("Return tahunan berdasarkan data yang tersedia")
        st.bar_chart(annual_table.set_index("Tahun")["Return tahunan (%)"])
        st.dataframe(annual_table.dropna().style.format({"Return tahunan (%)": "{:.2f}%"}), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Siklus Bitcoin dan pengukuran risiko")
    halvings = pd.DataFrame({
        "Tanggal": pd.to_datetime(["2012-11-28", "2016-07-09", "2020-05-11", "2024-04-20"]),
        "Peristiwa": ["Halving 2012", "Halving 2016", "Halving 2020", "Halving 2024"]
    })
    st.dataframe(halvings, use_container_width=True, hide_index=True)
    st.caption("Tanggal halving adalah penanda historis, bukan jadwal pasti puncak atau dasar harga.")
    if not weekly.empty:
        risk = weekly[["Date", "Close", "Drawdown"]].copy()
        risk["Drawdown (%)"] = risk["Drawdown"] * 100
        figdd = go.Figure()
        figdd.add_trace(go.Scatter(x=risk["Date"], y=risk["Drawdown (%)"], name="Drawdown", fill="tozeroy"))
        figdd.update_layout(height=350, yaxis_title="Dari puncak sebelumnya (%)", xaxis_title="")
        st.plotly_chart(figdd, use_container_width=True)
        max_dd = risk["Drawdown (%)"].min()
        st.metric("Penurunan maksimum pada data yang dimuat", f"{max_dd:.1f}%")
        st.caption("Drawdown adalah penurunan dari puncak sebelumnya ke harga berikutnya. Nilai historis bukan batas maksimum kerugian masa depan.")
    else:
        st.warning("Data mingguan belum tersedia untuk menghitung indikator risiko.")

with tab3:
    st.subheader("Simulasi pembelian berkala (DCA) — virtual")
    st.write("Model membeli BTC secara virtual pada penutupan bulanan. Tidak termasuk biaya, spread, pajak, atau perubahan kurs USD/IDR.")
    monthly = daily.set_index("Date")["Close"].resample("ME").last().dropna()
    sim_start = pd.Timestamp(start_date)
    sim_end = pd.Timestamp(min(target_date, date.today()))
    prices = monthly[(monthly.index >= sim_start) & (monthly.index <= sim_end)]
    if len(prices) < 2:
        st.warning("Rentang tanggal terlalu pendek atau data belum mencukupi. Pilih tanggal mulai yang lebih lama.")
    else:
        units = monthly_usd / prices
        cumulative_btc = units.cumsum()
        contributions = monthly_usd * len(prices)
        market_value = float(cumulative_btc.iloc[-1] * prices.iloc[-1])
        invested = float(contributions)
        pnl = market_value - invested
        ret = (market_value / invested - 1) * 100 if invested else 0
        a, b, c, d = st.columns(4)
        a.metric("Total setoran virtual", money(invested))
        b.metric("BTC terkumpul", f"{cumulative_btc.iloc[-1]:.8f} BTC")
        c.metric("Nilai akhir simulasi", money(market_value))
        d.metric("Untung/rugi simulasi", f"{pnl:+,.2f} USD", f"{ret:+.2f}%")
        sim = pd.DataFrame({
            "Nilai portofolio (USD)": cumulative_btc * prices,
            "Total setoran (USD)": monthly_usd * np.arange(1, len(prices) + 1)
        })
        figsim = go.Figure()
        figsim.add_trace(go.Scatter(x=sim.index, y=sim["Nilai portofolio (USD)"], name="Nilai portofolio"))
        figsim.add_trace(go.Scatter(x=sim.index, y=sim["Total setoran (USD)"], name="Total setoran"))
        figsim.update_layout(height=380, xaxis_title="", yaxis_title="USD", hovermode="x unified")
        st.plotly_chart(figsim, use_container_width=True)
        st.caption(f"Periode simulasi: {prices.index[0].strftime('%b %Y')} sampai {prices.index[-1].strftime('%b %Y')} ({len(prices)} pembelian bulanan).")
        st.warning("Hasil masa lalu tidak menjamin hasil masa depan. Simulasi ini tidak memproyeksikan keuntungan 2029.")

with tab4:
    st.subheader("Metodologi dan batasan")
    st.markdown("""
    - **Harga:** BTC-USD dari Yahoo Finance melalui paket `yfinance`.
    - **Grafik utama:** data harian selama sekitar 10 tahun, ditampilkan dengan skala log agar perubahan jangka panjang terbaca.
    - **SMA 200 minggu:** rata-rata bergerak dari 200 candle mingguan; indikator tren jangka panjang, bukan sinyal beli/jual otomatis.
    - **Drawdown:** persentase jarak harga dari puncak historis sebelumnya.
    - **DCA virtual:** membeli nominal USD tetap pada penutupan setiap bulan dalam rentang data yang dipilih.
    - **Keterbatasan:** tidak memperhitungkan biaya transaksi, pajak, spread, slippage, kurs rupiah, keamanan kustodian, maupun perubahan regulasi.
    - **Penting:** data historis dan indikator tidak dapat memastikan harga BTC pada Desember 2029.
    """)
    st.subheader("Status data")
    st.write(f"Rentang data harian: {daily['Date'].min().date()} sampai {daily['Date'].max().date()}")
    st.write(f"Jumlah observasi harian: {len(daily):,}")
    st.write(f"Rentang data mingguan: {weekly['Date'].min().date() if not weekly.empty else 'Tidak tersedia'} sampai {weekly['Date'].max().date() if not weekly.empty else 'Tidak tersedia'}")
    if st.button("Bersihkan cache dan muat ulang data"):
        st.cache_data.clear()
        st.rerun()

st.divider()
st.caption("BITCOIN 2029 • Research dashboard • Simulasi virtual saja")
