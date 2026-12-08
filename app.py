import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Retirement Calculator", layout="wide")
st.title("Retirement Calculator")

# Returns compound daily: the annual rate is the effective annual rate, converted to a daily
# rate, and each month applies 365/12 days of growth.

def money_slider(label, max_value, step, value):
    # st.slider cannot add thousands separators, so use select_slider with formatted labels.
    options = list(range(0, max_value + 1, step))
    return st.sidebar.select_slider(
        label, options=options, value=value, format_func=lambda x: f"${x:,}"
    )


st.sidebar.header("Inputs")
current_age = st.sidebar.slider("Current Age", min_value=0, max_value=65, value=30)
retirement_age = st.sidebar.slider("Retirement Age", min_value=0, max_value=100, value=65)
current_portfolio_value = money_slider("Current Portfolio Value", 500_000, 1_000, 2_000)
monthly_contribution = money_slider("Monthly Contribution", 4_000, 50, 250)
expected_annual_return = st.sidebar.slider(
    "Expected Annual Return (%)", min_value=0.0, max_value=20.0, value=8.0, step=0.1
)
expected_inflation_rate = st.sidebar.slider(
    "Expected Inflation Rate (%)", min_value=0.0, max_value=10.0, value=1.0, step=0.1
)
retirement_income_annually = money_slider("Expected Annual Retirement Income", 500_000, 5_000, 0)
leftover_balance = money_slider("Leftover Balance After Retirement", 1_000_000, 10_000, 0)
expected_retirement_return = st.sidebar.slider(
    "Expected Retirement Return (%)", min_value=0.0, max_value=20.0, value=8.0, step=0.1
)
years_in_retirement = st.sidebar.slider("Years in Retirement", min_value=0, max_value=50, value=20)

years_to_retirement = retirement_age - current_age
if years_to_retirement <= 0:
    st.error("Retirement age must be greater than current age.")
    st.stop()

daily_return_rate = (1 + expected_annual_return / 100) ** (1 / 365) - 1
monthly_factor = (1 + daily_return_rate) ** (365 / 12)
# Present value of annual retirement income over the retirement years, plus the leftover
# balance at the end of retirement, both discounted at the real retirement return.
real_retirement_return = (1 + expected_retirement_return / 100) / (1 + expected_inflation_rate / 100) - 1
if real_retirement_return == 0:
    income_pv = retirement_income_annually * years_in_retirement
    leftover_pv = leftover_balance
else:
    income_pv = (
        retirement_income_annually
        * (1 - (1 + real_retirement_return) ** -years_in_retirement)
        / real_retirement_return
    )
    leftover_pv = leftover_balance * (1 + real_retirement_return) ** -years_in_retirement
portfolio_value_needed = income_pv + leftover_pv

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
# Portfolio Value Needed is in today's dollars, so compare against the future value in today's dollars.
future_value_today = future_portfolio_value / (1 + expected_inflation_rate / 100) ** years_to_retirement

portfolio_gap = future_value_today - portfolio_value_needed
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
st.caption(
    f"Gap compares today's dollars: future value deflated by {expected_inflation_rate:.1f}% "
    f"inflation over {years_to_retirement} years = ${future_value_today:,.0f}."
)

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

st.subheader("Monthly Schedule Until Retirement")
schedule_df = pd.DataFrame(schedule)
for column in ["Starting Balance", "Contribution", "Interest", "Ending Value"]:
    schedule_df[column] = schedule_df[column].map(lambda x: f"${x:,.2f}")
st.dataframe(schedule_df, hide_index=True)

# Retirement phase, yearly. Figures are in today's dollars, so the starting balance is the
# future portfolio value deflated back to today. Withdrawals happen at each year end, which
# matches the Portfolio Value Needed formula, so the final balance equals the leftover target.
st.subheader("Yearly Retirement Schedule")
retirement_start = future_value_today
retirement_schedule = []
retirement_balance = retirement_start
for year in range(1, years_in_retirement + 1):
    start_balance = retirement_balance
    interest_earned = start_balance * real_retirement_return
    withdrawal = min(retirement_income_annually, max(start_balance + interest_earned, 0))
    end_balance = max(start_balance + interest_earned - withdrawal, 0)
    retirement_schedule.append(
        {
            "Year": year,
            "Starting Balance": start_balance,
            "Withdrawal": withdrawal,
            "Interest": interest_earned,
            "Ending Value": end_balance,
        }
    )
    retirement_balance = end_balance
retirement_df = pd.DataFrame(retirement_schedule)
for column in ["Starting Balance", "Withdrawal", "Interest", "Ending Value"]:
    retirement_df[column] = retirement_df[column].map(lambda x: f"${x:,.2f}")
st.dataframe(retirement_df, hide_index=True)

