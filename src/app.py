import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from utils.data_processing import read_weight_data, calculate_weekly_average, prepare_data_for_visualization


def read_and_prepare_historical_data(file_path):
    h_data = pd.read_csv(file_path)
    h_data.rename(columns={'date': 'Date (US)', 'weight': 'Weight in LB'}, inplace=True)
    h_data['Date (US)'] = pd.to_datetime(h_data['Date (US)'])
    return h_data[['Date (US)', 'Weight in LB']]


def build_weight_tracker_table(data):
    daily_table = data.copy().sort_values('Date (US)', ascending=False).reset_index(drop=True)
    daily_table['Date'] = daily_table['Date (US)']
    daily_table['Weight (LB)'] = daily_table['Weight in LB'].round(1)
    daily_table['Entry Type'] = 'Daily'
    daily_table['Highlight'] = False
    daily_table = daily_table[['Date', 'Entry Type', 'Weight (LB)', 'Highlight']]

    weekly_data = data.copy()
    weekly_data['Week Start'] = weekly_data['Date (US)'].dt.to_period('W-SUN').dt.start_time
    weekly_average = (
        weekly_data.groupby('Week Start', as_index=False)['Weight in LB']
        .mean()
        .rename(columns={'Weight in LB': 'Weight (LB)'})
    )
    weekly_average['Weight (LB)'] = weekly_average['Weight (LB)'].round(1)
    weekly_average['Date'] = weekly_average['Week Start']
    weekly_average['Entry Type'] = 'Weekly Average'
    weekly_average['Highlight'] = True
    weekly_average = weekly_average[['Date', 'Entry Type', 'Weight (LB)', 'Highlight']]

    combined = pd.concat([daily_table, weekly_average], ignore_index=True, sort=False)
    combined = combined.sort_values('Date', ascending=False, kind='mergesort').reset_index(drop=True)
    combined['Weight (LB)'] = combined['Weight (LB)'].round(1)
    return combined


def main():
    st.title("Health and Fitness Tracker")

    current_data = read_weight_data('/Users/Katie/Dropbox/Fitness/Weight.csv')
    historical_data = read_and_prepare_historical_data('/Users/Katie/Dropbox/Fitness/prepped/historical/historical_weight_data.csv')

    data = pd.concat([historical_data, current_data], ignore_index=True)

    outlier_date = pd.Timestamp('2020-08-22 06:08:16')
    data = data[data['Date (US)'] != outlier_date]

    st.subheader("Weight Tracker")
    table = build_weight_tracker_table(data)
    styled_table = table.style.apply(
        lambda row: ['background-color: #fff3cd; font-weight: bold' if row['Highlight'] else ''] * len(row),
        axis=1,
    )
    st.dataframe(styled_table, use_container_width=True)

    # Reintroduce the original chart views below the table.
    weekly_avg = calculate_weekly_average(data)
    visualization_data = prepare_data_for_visualization(weekly_avg)

    st.subheader("Weight Over Time")
    fig1, ax1 = plt.subplots()
    ax1.plot(visualization_data['Date (US)'], visualization_data['Weight in LB'])
    ax1.set_xlabel('Date (US)')
    ax1.set_ylabel('Weight in LB')
    ax1.set_title('Weekly Average Weight')
    ax1.axhline(y=155, color='green', linestyle='--', label='Goal Weight 155')
    ax1.axvline(pd.Timestamp('2022-11-01'), color='b', linestyle='--', label='Quit Coffee Nov 2022')
    ax1.axvline(pd.Timestamp('2023-06-01'), color='purple', linestyle='--', label='Tried Intuitive Eating Jun 2023')
    ax1.axvline(pd.Timestamp('2018-09-18'), color='pink', linestyle='--', label='J')
    ax1.axvline(pd.Timestamp('2020-07-20'), color='pink', linestyle='--', label='R')
    ax1.axvline(pd.Timestamp('2022-07-15'), color='pink', linestyle='--', label='B')
    ax1.axvline(pd.Timestamp('2024-01-05'), color='pink', linestyle='--', label='S')
    ax1.axvline(pd.Timestamp('2025-05-01'), color='orange', linestyle='--', label='Carnivore')
    ax1.legend()
    st.pyplot(fig1)

    future_dates = pd.date_range(start='2025-01-01', end='2026-12-31', freq='W')
    future_data = pd.DataFrame({'Date (US)': future_dates})
    extended_data = pd.concat([visualization_data, future_data], ignore_index=True)

    goal_dates = [pd.Timestamp('2025-01-01'), pd.Timestamp('2026-12-31')]
    goal_weights = [175, 155]
    slope = (goal_weights[1] - goal_weights[0]) / (goal_dates[1] - goal_dates[0]).days
    extended_data['Goal Weight'] = extended_data['Date (US)'].apply(
        lambda date: goal_weights[0] + slope * (date - goal_dates[0]).days if date >= goal_dates[0] else None
    )

    st.subheader("Weekly Average Weight and Goal Weight")
    fig2, ax2 = plt.subplots()
    ax2.plot(extended_data['Date (US)'], extended_data['Weight in LB'], label='Weekly Average Weight')
    ax2.plot(goal_dates, goal_weights, linestyle='--', color='purple', label='Goal Trajectory')
    ax2.set_xlim([pd.Timestamp('2025-01-01'), pd.Timestamp('2026-12-31')])
    ax2.axvline(pd.Timestamp('2025-05-01'), color='orange', linestyle='--', label='Carnivore')
    ax2.axhline(y=155, color='green', linestyle='--')
    ax2.axhline(y=175, color='red', linestyle='--')
    ax2.set_ylim(bottom=150)
    ax2.set_xlabel('Date (US)')
    ax2.set_ylabel('Weight in LB')
    ax2.set_title('Weekly Average Weight and Goal Trajectory')
    ax2.legend(loc='lower left')
    plt.xticks(rotation=45)
    ax2.grid(True, which='both', axis='x', color='lightgrey', linestyle='-', linewidth=0.5)

    monthly_dates = pd.date_range(start='2025-01-01', end='2025-06-30', freq='M')
    for date in monthly_dates:
        closest_date = extended_data['Date (US)'].iloc[(extended_data['Date (US)'] - date).abs().argsort()[:1]].values[0]
        weight = extended_data.loc[extended_data['Date (US)'] == closest_date, 'Goal Weight'].values
        if len(weight) > 0:
            ax2.annotate(f'{weight[0]:.1f}', xy=(closest_date, weight[0]), xytext=(5, 5), textcoords='offset points', color='g')

    most_recent_date = visualization_data['Date (US)'].max()
    most_recent_weight = extended_data.loc[extended_data['Date (US)'] == most_recent_date, 'Weight in LB'].values[0]
    ax2.annotate(f'{most_recent_weight:.1f}', xy=(most_recent_date, most_recent_weight), xytext=(5, 10), textcoords='offset points', color='blue')
    st.pyplot(fig2)

    monthly_avg = data.resample('M').mean().reset_index()
    st.subheader("Monthly Average Weight")
    fig3, ax3 = plt.subplots()
    ax3.plot(monthly_avg['Date (US)'], monthly_avg['Weight in LB'], marker='o')
    ax3.set_xlabel('Date (US)')
    ax3.set_ylabel('Weight in LB')
    ax3.set_title('Monthly Average Weight')
    ax3.axhline(y=155, color='r', linestyle='--', label='Goal Weight 155')
    ax3.legend()
    st.pyplot(fig3)


if __name__ == "__main__":
    main()