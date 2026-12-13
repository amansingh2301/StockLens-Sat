import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

# -----------------------------
# 1. PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="StockLens India",
    page_icon="📈",
    layout="wide"
)

st.title("📈 StockLens India")
st.caption("Indian Stock Market Analysis Dashboard")

st.divider()

# -----------------------------
# 2. STOCK SEARCH
# -----------------------------

st.sidebar.header("Stock Search")

symbol = st.sidebar.text_input(
    "Enter NSE/BSE symbol",
    value="RELIANCE.NS"
).strip().upper()

period = st.sidebar.selectbox(
    "Select historical period",
    ["1mo", "3mo", "6mo", "1y", "2y", "5y"]
)

st.sidebar.info(
    "NSE example: RELIANCE.NS\n\n"
    "BSE example: RELIANCE.BO"
)

# -----------------------------
# 3. FETCH STOCK DATA
# -----------------------------

@st.cache_data(ttl=900)
def get_stock_data(stock_symbol, selected_period):

    stock = yf.Ticker(stock_symbol)

    data = stock.history(
        period=selected_period,
        interval="1d",
        auto_adjust=True
    )

    return data


if st.sidebar.button("Analyse Stock"):

    st.cache_data.clear()

    st.session_state["symbol"] = symbol
    st.session_state["period"] = period


if "symbol" not in st.session_state:
    st.session_state["symbol"] = symbol
    st.session_state["period"] = period


# -----------------------------
# 4. LOAD DATA
# -----------------------------

selected_symbol = st.session_state["symbol"]
selected_period = st.session_state["period"]

if selected_symbol:

    try:
        with st.spinner("Fetching stock data..."):

            data = get_stock_data(
                selected_symbol,
                selected_period
            )

        if data.empty:
            st.error(
                "No stock data found. Check your symbol."
            )

        else:

            # -----------------------------
            # 5. CALCULATE INDICATORS
            # -----------------------------

            data["EMA_50"] = (
                data["Close"].ewm(
                    span=50,
                    adjust=False
                ).mean()
            )

            data["EMA_200"] = (
                data["Close"].ewm(
                    span=200,
                    adjust=False
                ).mean()
            )

            delta = data["Close"].diff()

            gain = delta.clip(lower=0)
            loss = -delta.clip(upper=0)

            avg_gain = gain.ewm(
                alpha=1/14,
                min_periods=14,
                adjust=False
            ).mean()

            avg_loss = loss.ewm(
                alpha=1/14,
                min_periods=14,
                adjust=False
            ).mean()

            rs = avg_gain / avg_loss

            data["RSI"] = 100 - (100 / (1 + rs))

            # -----------------------------
            # 6. STOCK INFORMATION
            # -----------------------------

            latest_price = data["Close"].iloc[-1]

            previous_price = data["Close"].iloc[-2]

            daily_change = (
                (latest_price - previous_price)
                / previous_price
            ) * 100

            st.subheader(
                f"{selected_symbol} - Stock Overview"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Latest Price",
                f"₹{latest_price:,.2f}",
                f"{daily_change:.2f}%"
            )

            col2.metric(
                "50 EMA",
                f"₹{data['EMA_50'].iloc[-1]:,.2f}"
            )

            col3.metric(
                "200 EMA",
                f"₹{data['EMA_200'].iloc[-1]:,.2f}"
            )

            # -----------------------------
            # 7. PRICE CHART
            # -----------------------------

            st.subheader("Historical Price Analysis")

            fig = go.Figure()

            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data["Close"],
                    name="Stock Price"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data["EMA_50"],
                    name="50 EMA"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data["EMA_200"],
                    name="200 EMA"
                )
            )

            fig.update_layout(
                xaxis_title="Date",
                yaxis_title="Price (₹)",
                hovermode="x unified",
                height=500
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            # -----------------------------
            # 8. RSI ANALYSIS
            # -----------------------------

            st.subheader("RSI Analysis")

            latest_rsi = data["RSI"].iloc[-1]

            st.metric(
                "RSI (14)",
                f"{latest_rsi:.2f}"
            )

            if latest_rsi > 70:
                st.warning(
                    "RSI is above 70: potentially overbought."
                )

            elif latest_rsi < 30:
                st.warning(
                    "RSI is below 30: potentially oversold."
                )

            else:
                st.info(
                    "RSI is between 30 and 70."
                )

            # -----------------------------
            # 9. RAW DATA
            # -----------------------------

            with st.expander("View historical stock data"):

                st.dataframe(
                    data.tail(20),
                    use_container_width=True
                )

            st.caption(
                "Data source: Yahoo Finance via yfinance. "
                "Data may be delayed, incomplete or unavailable. "
                "This application is for educational research only."
            )

    except Exception as error:

        st.error(
            f"Unable to analyse stock: {error}"
        )

else:
    st.warning("Please enter a valid stock symbol.")