import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import date

st.set_page_config(page_title="Bitcoin 2029 Research V2", page_icon="₿", layout="wide")
st.title("₿ BITCOIN 2029 — RESEARCH DASHBOARD V2")
st.caption("Historical regime • Bear-market risk • Virtual DCA • Scenario testing")

st.warning(
    "Mode penelitian dan simulasi saja. Label di dashboard bukan sinyal beli/jual dan bukan prediksi. "
    "Jangan gunakan uang kebutuhan hidup, dana darurat, atau uang pinjaman untuk aset kripto."
)

@st.cache_data(ttl=900, show_spinner=False)
def fetch(period, interval):
    data = yf.Ticker("BTC-USD").history(period=period, interval=interval, auto_adjust=True)
    if data is None or data.empty:
        return pd.DataFrame()
    data = data.rename_axis("Date").reset_index()
    data["Date"] = pd.to_datetime(data["Date"]).dt.tz_localize(None)
    return data.sort_values("Date")

def fmt_usd(value):
    return f"${value:,.2f}" if pd.notna(value) else "N/A"

def rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

daily = fetch("10y", "1d")
weekly = fetch("max", "1wk")

if daily.empty or weekly.empty:
    st.error("Data BTC belum berhasil dimuat. Periksa koneksi internet atau coba lagi nanti.")
    st.stop()

daily = daily.dropna(subset=["Close"]).copy()
weekly = weekly.dropna(subset=["Close"]).copy()
daily["RSI14"] = rsi(daily["Close"])
daily["SMA50"] = daily["Close"].rolling(50).mean()
daily["SMA200"] = daily["Close"].rolling(200).mean()
daily["Return30D"] = daily["Close"].pct_change(30) * 100
daily["Volatility30D"] = daily["Close"].pct_change().rolling(30).std() * np.sqrt(365) * 100

weekly["SMA200W"] = weekly["Close"].rolling(200).mean()
weekly["Peak"] = weekly["Close"].cummax()
weekly["DrawdownPct"] = (weekly["Close"] / weekly["Peak"] - 1) * 100
weekly["Return52W"] = weekly["Close"].pct_change(52) * 100

last = daily.iloc[-1]
wlast = weekly.iloc[-1]
price = float(last["Close"])
sma200w = float(wlast["SMA200W"]) if pd.notna(wlast["SMA200W"]) else np.nan
dd = float(wlast["DrawdownPct"])
rsi_now = float(last["RSI14"]) if pd.notna(last["RSI14"]) else np.nan
vol_now = float(last["Volatility30D"]) if pd.notna(last["Volatility30D"]) else np.nan

# Regime classification is descriptive, not a trading signal.
if pd.isna(sma200w):
    regime = "Data belum cukup"
    regime_note = "Belum tersedia 200 candle mingguan untuk menghitung SMA 200 minggu."
elif price > sma200w and dd > -20:
    regime = "Di atas tren jangka panjang"
    regime_note = "Harga berada di atas SMA 200 minggu dan drawdown mingguan saat ini kurang dari 20%."
elif price < sma200w and dd <= -20:
    regime = "Di bawah tren + drawdown dalam"
    regime_note = "Harga berada di bawah SMA 200 minggu dan mengalami drawdown setidaknya 20%."
elif price < sma200w:
    regime = "Di bawah tren jangka panjang"
    regime_note = "Harga berada di bawah SMA 200 minggu. Ini bukan bukti bahwa harga sudah murah."
else:
    regime = "Di atas tren, tetapi masih berisiko"
    regime_note = "Harga di atas SMA 200 minggu, tetapi drawdown masih besar."

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("BTC terbaru", fmt_usd(price))
k2.metric("Tanggal data", last["Date"].strftime("%d %b %Y"))
k3.metric("SMA 200 minggu", fmt_usd(sma200w))
k4.metric("Drawdown saat ini", f"{dd:.1f}%")
k5.metric("RSI 14 hari", f"{rsi_now:.1f}" if pd.notna(rsi_now) else "N/A")

st.subheader(f"Klasifikasi kondisi: {regime}")
st.write(regime_note)
st.caption("Sumber data: Yahoo Finance BTC-USD. Data dapat tertunda atau direvisi. Indikator teknikal memiliki keterbatasan.")

t1, t2, t3, t4, t5 = st.tabs([
    "Harga & tren", "Bear-market detector", "Kondisi historis", "DCA virtual", "Simulasi 2029"
])

with t1:
    st.subheader("Harga BTC dan SMA 200 minggu")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily["Date"], y=daily["Close"], name="BTC USD", line=dict(width=1.4)))
    fig.add_trace(go.Scatter(x=weekly["Date"], y=weekly["SMA200W"], name="SMA 200 minggu", line=dict(width=2)))
    fig.update_layout(height=470, yaxis_type="log", yaxis_title="USD (skala log)", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.metric("Return 30 hari", f"{float(last['Return30D']):+.2f}%" if pd.notna(last["Return30D"]) else "N/A")
    with c2:
        st.metric("Volatilitas tahunan tersirat dari 30 hari", f"{vol_now:.1f}%" if pd.notna(vol_now) else "N/A")
    st.caption("Volatilitas dihitung dari simpangan baku return harian 30 hari terakhir, lalu disetahunkan.")

with t2:
    st.subheader("Bear-market detector")
    st.write("Panel ini mengukur tekanan harga melalui drawdown dan posisi terhadap SMA 200 minggu. Bukan alat untuk menentukan dasar harga.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=weekly["Date"], y=weekly["DrawdownPct"], name="Drawdown dari puncak", fill="tozeroy"))
    fig.add_hline(y=-20, line_dash="dash", annotation_text="-20%")
    fig.add_hline(y=-40, line_dash="dash", annotation_text="-40%")
    fig.add_hline(y=-60, line_dash="dash", annotation_text="-60%")
    fig.update_layout(height=380, yaxis_title="Drawdown (%)", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    if dd <= -60:
        risk_label = "Drawdown historis sangat dalam"
    elif dd <= -40:
        risk_label = "Drawdown dalam"
    elif dd <= -20:
        risk_label = "Koreksi besar"
    else:
        risk_label = "Drawdown di bawah 20%"
    st.metric("Kategori drawdown saat ini", risk_label)
    st.write(f"Drawdown maksimum dalam data mingguan yang dimuat: **{weekly['DrawdownPct'].min():.1f}%**")
    st.caption("Kategori hanya ambang deskriptif. Penurunan masa depan dapat lebih besar dari seluruh contoh historis.")

with t3:
    st.subheader("Riwayat return tahunan")
    annual_close = daily.set_index("Date")["Close"].resample("YE").last().dropna()
    annual_ret = annual_close.pct_change() * 100
    annual = pd.DataFrame({"Tahun": annual_ret.index.year.astype(str), "Return (%)": annual_ret.values}).dropna()
    if not annual.empty:
        fig = go.Figure(go.Bar(x=annual["Tahun"], y=annual["Return (%)"], name="Return tahunan"))
        fig.update_layout(height=400, yaxis_title="Return (%)", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(annual.style.format({"Return (%)": "{:+.2f}%"}), use_container_width=True, hide_index=True)
    st.subheader("Penanda halving")
    halving = pd.DataFrame({
        "Tanggal": ["28 Nov 2012", "9 Jul 2016", "11 Mei 2020", "20 Apr 2024"],
        "Peristiwa": ["Halving 1", "Halving 2", "Halving 3", "Halving 4"]
    })
    st.dataframe(halving, use_container_width=True, hide_index=True)
    st.caption("Korelasi waktu antara halving dan harga tidak membuktikan sebab-akibat. Siklus mendatang dapat berbeda.")

with t4:
    st.subheader("Dollar-cost averaging (DCA) — simulasi historis virtual")
    col1, col2 = st.columns(2)
    with col1:
        monthly_usd = st.number_input("Nominal virtual per bulan (USD)", min_value=1.0, value=25.0, step=5.0)
        sim_start = st.date_input("Tanggal mulai", value=date(2020, 1, 1), min_value=date(2016, 1, 1), max_value=date.today())
    with col2:
        st.write("Pembelian diasumsikan terjadi pada harga penutupan bulanan. Biaya dan pajak tidak dihitung.")
        st.write("Hasil ini hanya mengulang masa lalu, bukan jaminan hasil masa depan.")
    monthly_prices = daily.set_index("Date")["Close"].resample("ME").last().dropna()
    selected = monthly_prices[monthly_prices.index >= pd.Timestamp(sim_start)]
    if len(selected) < 2:
        st.warning("Data terlalu sedikit untuk simulasi. Pilih tanggal mulai yang lebih lama.")
    else:
        btc_bought = monthly_usd / selected
        btc_total = btc_bought.cumsum()
        paid = monthly_usd * np.arange(1, len(selected) + 1)
        value = btc_total * selected
        final_value = float(value.iloc[-1])
        total_paid = float(paid[-1])
        pnl = final_value - total_paid
        a, b, c, d = st.columns(4)
        a.metric("Total setoran virtual", f"${total_paid:,.2f}")
        b.metric("BTC terkumpul", f"{btc_total.iloc[-1]:.8f}")
        c.metric("Nilai akhir", f"${final_value:,.2f}")
        d.metric("Untung/rugi historis", f"${pnl:+,.2f}", f"{(pnl/total_paid*100):+.2f}%")
        simdf = pd.DataFrame({"Nilai portofolio": value, "Total setoran": paid}, index=selected.index)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=simdf.index, y=simdf["Nilai portofolio"], name="Nilai portofolio"))
        fig.add_trace(go.Scatter(x=simdf.index, y=simdf["Total setoran"], name="Total setoran"))
        fig.update_layout(height=370, yaxis_title="USD", hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)

with t5:
    st.subheader("Uji skenario sampai 31 Desember 2029")
    st.write("Masukkan asumsi return tahunan untuk melihat sensitivitas nilai. Angka ini bukan target harga atau ramalan.")
    base_value = st.number_input("Nilai awal portofolio virtual (USD)", min_value=0.0, value=1000.0, step=100.0)
    years = st.number_input("Lama simulasi (tahun)", min_value=0.25, max_value=3.1, value=3.0, step=0.25)
    st.markdown("**Asumsi return tahunan — dapat diubah**")
    bear = st.slider("Skenario tekanan (%)", -80, 10, -30)
    middle = st.slider("Skenario tengah (%)", -30, 40, 10)
    bull = st.slider("Skenario optimistis (%)", -10, 100, 25)
    rows = []
    for label, annual_return in [("Tekanan", bear), ("Tengah", middle), ("Optimistis", bull)]:
        ending = base_value * ((1 + annual_return / 100) ** years)
        rows.append({"Skenario": label, "Asumsi return tahunan": annual_return, "Nilai akhir (USD)": ending,
                     "Untung/rugi (USD)": ending - base_value})
    result = pd.DataFrame(rows)
    st.dataframe(result.style.format({
        "Asumsi return tahunan": "{:+.1f}%",
        "Nilai akhir (USD)": "${:,.2f}",
        "Untung/rugi (USD)": "${:+,.2f}"
    }), use_container_width=True, hide_index=True)
    fig = go.Figure(go.Bar(x=result["Skenario"], y=result["Nilai akhir (USD)"], name="Nilai akhir"))
    fig.update_layout(height=350, yaxis_title="USD")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Model mengasumsikan return majemuk tetap setiap tahun, tanpa setoran tambahan, biaya, pajak, inflasi, atau kurs. Realisasi pasar tidak bergerak mulus seperti model ini.")

with st.expander("Metodologi, definisi, dan keterbatasan"):
    st.markdown("""
    - **SMA 200 minggu:** rata-rata harga penutupan 200 candle mingguan terakhir.
    - **RSI 14 hari:** indikator momentum; tidak menunjukkan nilai intrinsik dan tidak cukup sebagai dasar keputusan.
    - **Drawdown:** persentase harga terhadap puncak tertinggi sebelumnya.
    - **Volatilitas 30 hari:** standar deviasi return harian 30 hari terakhir yang disetahunkan.
    - **DCA:** nominal USD tetap dibagi harga penutupan setiap bulan.
    - **Skenario 2029:** perhitungan matematis berdasarkan asumsi return yang dimasukkan pengguna, bukan proyeksi model.
    - Tidak memasukkan biaya transaksi, spread, slippage, pajak, kurs IDR/USD, risiko bursa/kustodian, maupun perubahan aturan.
    - Harga historis tidak menjamin hasil masa depan. BTC dapat kehilangan sebagian besar nilainya.
    """)
    st.write(f"Data harian: {daily['Date'].min().date()} s.d. {daily['Date'].max().date()} ({len(daily):,} baris)")
    st.write(f"Data mingguan: {weekly['Date'].min().date()} s.d. {weekly['Date'].max().date()} ({len(weekly):,} baris)")

if st.button("Bersihkan cache dan muat ulang"):
    st.cache_data.clear()
    st.rerun()

st.divider()
st.caption("BITCOIN 2029 Research V2 • Simulasi virtual • Bukan nasihat keuangan")
