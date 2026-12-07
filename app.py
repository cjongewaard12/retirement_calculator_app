import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Retirement Calculator", layout="wide")
st.title("Retirement Calculator")

# Assumes returns compound daily, so the annual rate is effective per year.
# Monthly steps below use the equivalent monthly factor (1 + annual) ** (1/12).

def money_slider(label, max_value, step, value):
    # st.slider cannot add thousands separators, so use select_slider with formatted labels.
    options = list(range(0, max_value + 1, step))
    return st.sidebar.select_slider(
        label, options=options, value=value, format_func=lambda x: f"${x:,}"
    )


st.sidebar.header("Inputs")
current_age = st.sidebar.slider("Current Age", min_value=0, max_value=65, value=30)
retirement_age = st.sidebar.slider("Retirement Age", min_value=0, max_value=100, value=65)
current_portfolio_value = money_slider("Current Portfolio Value", 100_000, 1_000, 2_000)
monthly_contribution = money_slider("Monthly Contribution", 4_000, 50, 250)
expected_annual_return = st.sidebar.slider(
    "Expected Annual Return (%)", min_value=0.0, max_value=20.0, value=8.0, step=0.1
)
expected_inflation_rate = st.sidebar.slider(
    "Expected Inflation Rate (%)", min_value=0.0, max_value=10.0, value=1.0, step=0.1
)
retirement_income_annually = money_slider("Expected Annual Retirement Income", 500_000, 5_000, 0)
retirement_withdrawal_rate = st.sidebar.slider(
    "Retirement Withdrawal Rate (%)", min_value=0.0, max_value=20.0, value=4.0, step=0.1
)
years_in_retirement = st.sidebar.slider("Years in Retirement", min_value=0, max_value=50, value=20)

years_to_retirement = retirement_age - current_age
if years_to_retirement <= 0:
    st.error("Retirement age must be greater than current age.")
    st.stop()

monthly_factor = (1 + expected_annual_return / 100) ** (1 / 12)
portfolio_value_needed = (
    retirement_income_annually / (retirement_withdrawal_rate / 100)
    if retirement_withdrawal_rate > 0
    else float("inf")
)

# Accumulation phase: growth each month, then this month's contribution.
# Each row of the schedule feeds both the line chart and the table.
schedule = []
portfolio_values = [current_portfolio_value]
for month in range(1, years_to_retirement * 12 + 1):
    start_balance = portfolio_values[-1]
    interest_earned = start_balance * (monthly_factor - 1)
    end_balance = start_balance + interest_earned + monthly_contribution
    schedule.append(
        {
            "Month": month,
            "Starting Balance": start_balance,
            "Contribution": monthly_contribution,
            "Interest": interest_earned,
            "Ending Value": end_balance,
        }
    )
    portfolio_values.append(end_balance)
future_portfolio_value = portfolio_values[-1]

# Retirement phase: level monthly withdrawal that depletes the balance to zero
# by the end of retirement (standard annuity payment formula).
retirement_months = years_in_retirement * 12
monthly_rate = monthly_factor - 1
if retirement_months == 0:
    monthly_withdrawal = 0.0
elif monthly_rate == 0:
    monthly_withdrawal = future_portfolio_value / retirement_months
else:
    monthly_withdrawal = (
        future_portfolio_value * monthly_rate / (1 - (1 + monthly_rate) ** -retirement_months)
    )
portfolio_values_retirement = [future_portfolio_value]
for _ in range(retirement_months):
    next_value = portfolio_values_retirement[-1] * monthly_factor - monthly_withdrawal
    portfolio_values_retirement.append(max(next_value, 0.0))

portfolio_gap = future_portfolio_value - portfolio_value_needed
contributions = current_portfolio_value + monthly_contribution * years_to_retirement * 12
interest = future_portfolio_value - contributions

if portfolio_gap >= 0:
    st.success(
        f"You are on track for retirement. Portfolio surplus: ${portfolio_gap:,.0f}"
    )
else:
    st.warning(
        f"You have a portfolio gap of ${abs(portfolio_gap):,.0f}. "
        "Consider increasing contributions or adjusting expectations."
    )

col1, col2, col3 = st.columns(3)
col1.metric("Future Portfolio Value", f"${future_portfolio_value:,.0f}")
col2.metric("Portfolio Value Needed", f"${portfolio_value_needed:,.0f}")
col3.metric("Portfolio Gap", f"${portfolio_gap:,.0f}")

st.subheader("Charts")
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown("**Future Portfolio Value Breakdown**")
    metric_col1, metric_col2 = st.columns(2)
    metric_col1.metric("Total Contributions", f"${contributions:,.0f}")
    metric_col2.metric("Total Interest", f"${max(interest, 0):,.0f}")
    if future_portfolio_value > 0:
        fig1, ax1 = plt.subplots(figsize=(5, 4))
        ax1.pie(
            [contributions, max(interest, 0)],
            labels=["Contributions", "Interest"],
            colors=["#ff9999", "#66b3ff"],
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "black"},
        )
        ax1.axis("equal")
        st.pyplot(fig1)
        plt.close(fig1)

with chart_col2:
    st.markdown("**Portfolio Value Over Time**")
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    ax2.plot(
        [m / 12 for m in range(len(portfolio_values))],
        [v / 1e6 for v in portfolio_values],
        label="Portfolio Value",
    )
    ax2.set_xlabel("Years")
    ax2.set_ylabel("$mm")
    ax2.set_title("Portfolio Value Over Time")
    ax2.legend()
    st.pyplot(fig2)
    plt.close(fig2)

st.subheader("Portfolio Value During Retirement")
fig3, ax3 = plt.subplots(figsize=(8, 4))
ax3.plot(
    [m / 12 for m in range(len(portfolio_values_retirement))],
    [v / 1e6 for v in portfolio_values_retirement],
)
ax3.set_xlabel("Years")
ax3.set_ylabel("$mm")
ax3.set_title("Portfolio Value During Retirement")
st.pyplot(fig3, width=800)
plt.close(fig3)

st.subheader("Monthly Schedule Until Retirement")
st.dataframe(
    pd.DataFrame(schedule),
    hide_index=True,
    column_config={
        "Month": st.column_config.NumberColumn("Month", format="%d"),
        "Starting Balance": st.column_config.NumberColumn("Starting Balance", format="$%,.0f"),
        "Contribution": st.column_config.NumberColumn("Contribution", format="$%,.0f"),
        "Interest": st.column_config.NumberColumn("Interest", format="$%,.0f"),
        "Ending Value": st.column_config.NumberColumn("Ending Value", format="$%,.0f"),
    },
)

