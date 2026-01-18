"""
----------------
PROJECT RAINFALL
----------------
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression


# ===================== Utility =====================

def clear_screen():
    """Clear console screen."""
    os.system("cls" if os.name == "nt" else "clear")


def get_base_dir():
    """Directory where this script is located."""
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()
IMAGE_DIR = os.path.join(BASE_DIR, "imageFolder")


def ensure_dir(folder):
    """Create a directory if it doesn't exist."""
    if not os.path.exists(folder):
        os.makedirs(folder)


def pause():
    input("\nPress Enter to continue... ")


def ask_to_save_figure(fig, filename):
    """
    Ask whether to save current figure to IMAGE_DIR.
    If yes, save with filename.
    """
    ans = input("Save this figure to imageFolder? (y/n): ").strip().lower()
    if ans.startswith("y"):
        ensure_dir(IMAGE_DIR)
        out_path = os.path.join(IMAGE_DIR, filename)
        fig.savefig(out_path, dpi=300, bbox_inches="tight")
        print(f"[INFO] Figure saved to: {out_path}")
    else:
        print("[INFO] Figure not saved.")
    plt.close(fig)


# ===================== Auto-detect Columns =====================

def auto_detect_columns(df):
    """
    Try to auto-detect Date and Rainfall columns using
    keywords in column names.
    Returns (date_col, rain_col) – each can be None.
    """
    cols = list(df.columns)
    date_col = None
    rain_col = None

    # Date detection
    for col in cols:
        low = col.lower()
        if ("date" in low or "time" in low or
                "day" in low or "timestamp" in low):
            date_col = col
            break

    # Rainfall detection
    for col in cols:
        low = col.lower()
        if ("rain" in low or "precip" in low or "mm" in low):
            rain_col = col
            break

    return date_col, rain_col


# ===================== File Loading =====================

def load_any_table(file_name):
    """
    Load CSV or Excel based on extension.
    Returns DataFrame or None if failed.
    """
    ext = os.path.splitext(file_name)[1].lower()

    try:
        if ext == ".csv":
            return pd.read_csv(file_name)
        elif ext in (".xlsx", ".xls"):
            return pd.read_excel(file_name)
        else:
            print(f"[ERROR] Unsupported file type: {ext}")
            print("        Use .csv, .xlsx, or .xls")
            return None
    except Exception as e:
        print(f"[ERROR] Failed to read file: {e}")
        print("        (For Excel, you may need: pip install openpyxl)")
        return None


def load_data():
    """
    Ask ONLY for file name.
    Then:
      - load data
      - show columns
      - try auto-detect Date & Rainfall columns
      - if fails -> ask user for column names
    Returns cleaned DataFrame with columns:
      Date, Rainfall, Year, Month, Day
    """
    print("Enter data file name (.csv / .xlsx / .xls)")
    print("Example: Srimangal_Daily_Rainfall_CHIRPS_2001_2024.csv")
    file_name = input("File name: ").strip()

    if not os.path.exists(file_name):
        print(f"[ERROR] File '{file_name}' not found. Exiting.")
        sys.exit(1)

    df_raw = load_any_table(file_name)
    if df_raw is None:
        sys.exit(1)

    print("\nColumns found in the file:")
    print(list(df_raw.columns))

    # Try auto-detect
    date_col, rain_col = auto_detect_columns(df_raw)
    print("\nAuto-detection result:")
    print(f"  Date column     → {date_col}")
    print(f"  Rainfall column → {rain_col}")

    if not (date_col and rain_col):
        # Auto-detect failed -> ask manually
        print("\n[WARNING] Could not auto-detect both columns.")
        print("Please enter column names manually.\n")

        while True:
            date_col = input("Date column name (e.g., Date): ").strip()
            rain_col = input("Rainfall column name (e.g., Daily_Rainfall_mm): ").strip()

            missing = []
            if date_col not in df_raw.columns:
                missing.append(date_col)
            if rain_col not in df_raw.columns:
                missing.append(rain_col)

            if missing:
                print(f"[ERROR] These columns do not exist: {missing}")
                print("Columns available:", list(df_raw.columns))
                print("Try again.\n")
            else:
                break

    else:
        print("\n[INFO] Auto-detection successful. Using these columns.")

    df = df_raw.copy()

    # Convert Date column
    try:
        df[date_col] = pd.to_datetime(df[date_col])
    except Exception as e:
        print(f"[ERROR] Failed to convert '{date_col}' to datetime: {e}")
        sys.exit(1)

    # Standard names
    df = df.rename(columns={date_col: "Date", rain_col: "Rainfall"})

    # Sort and clean
    df = df.sort_values(by="Date").reset_index(drop=True)
    df["Rainfall"] = df["Rainfall"].clip(lower=0)
    df["Rainfall"] = df["Rainfall"].fillna(0)

    # Extra time columns
    df["Year"] = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    df["Day"] = df["Date"].dt.day

    print("\n[INFO] Data loaded and cleaned successfully!")
    print(df.head())
    print(df.info())

    return df


# ===================== Computation =====================

def compute_yearly_total(df):
    """Total rainfall per year."""
    return (
        df.groupby("Year")["Rainfall"]
        .sum()
        .reset_index()
        .rename(columns={"Rainfall": "Total_Rainfall"})
    )


def compute_monthly_mean(df):
    """Average rainfall per month (across all years)."""
    return (
        df.groupby("Month")["Rainfall"]
        .mean()
        .reset_index()
        .rename(columns={"Rainfall": "Avg_Rainfall"})
    )


# ===================== Plotting =====================

def plot_yearly_with_trend(yearly):
    x = yearly["Year"].values
    y = yearly["Total_Rainfall"].values

    trend = np.polyval(np.polyfit(x, y, 1), x)

    fig = plt.figure(figsize=(14, 6))
    ax = fig.add_subplot(111)

    ax.plot(x, y, marker="o", linewidth=2, label="Yearly Total")
    ax.plot(x, trend, linestyle="--", linewidth=2, label="Trend Line")

    ax.set_title("PROJECT RAINFALL – Yearly Total Rainfall", fontsize=14)
    ax.set_xlabel("Year")
    ax.set_ylabel("Total Rainfall (mm)")
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.show()
    ask_to_save_figure(fig, "yearly_with_trend.png")


def plot_monthly_pattern(monthly):
    fig = plt.figure(figsize=(10, 5))
    ax = fig.add_subplot(111)

    ax.plot(monthly["Month"], monthly["Avg_Rainfall"], marker="o", linewidth=2)

    ax.set_title("PROJECT RAINFALL – Average Monthly Rainfall", fontsize=14)
    ax.set_xlabel("Month")
    ax.set_ylabel("Average Rainfall (mm)")
    ax.set_xticks(range(1, 13))
    ax.grid(True, alpha=0.3)

    plt.show()
    ask_to_save_figure(fig, "monthly_pattern.png")


def plot_future_forecast(yearly, future_df, years_ahead):
    fig = plt.figure(figsize=(14, 6))
    ax = fig.add_subplot(111)

    ax.plot(yearly["Year"], yearly["Total_Rainfall"],
            marker="o", linewidth=2, label="Historical")
    ax.plot(future_df["Year"], future_df["Predicted_Rainfall"],
            marker="o", linestyle="--", linewidth=2,
            label="Predicted")

    ax.axvline(yearly["Year"].max(), linestyle=":", linewidth=1)

    ax.set_title(f"PROJECT RAINFALL – {years_ahead} Year Forecast", fontsize=14)
    ax.set_xlabel("Year")
    ax.set_ylabel("Total Rainfall (mm)")
    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.show()
    ask_to_save_figure(fig, f"forecast_{years_ahead}_years.png")


# ===================== Forecasting =====================

def train_linear_model(yearly):
    X = yearly["Year"].values.reshape(-1, 1)
    y = yearly["Total_Rainfall"].values

    model = LinearRegression()
    model.fit(X, y)

    print("\n[INFO] Linear Regression model trained.")
    print(f"  Trend slope : {model.coef_[0]:.6f}")
    print(f"  Intercept   : {model.intercept_:.2f}")

    return model


def predict_future(yearly, model, years_ahead):
    last_year = yearly["Year"].max()
    future_years = np.arange(last_year + 1, last_year + years_ahead + 1)
    preds = model.predict(future_years.reshape(-1, 1))

    future_df = pd.DataFrame({
        "Year": future_years,
        "Predicted_Rainfall": preds
    })

    print("\n[INFO] Future Prediction:")
    print(future_df)

    return future_df


# ===================== Menu Helpers =====================

def show_basic_info(df, yearly):
    print("\n========== PROJECT RAINFALL – Dataset Info ==========")
    print(f"Total daily rows : {len(df)}")
    print(f"Year range       : {df['Year'].min()} - {df['Year'].max()}")
    print(f"Number of years  : {len(yearly)}")
    print("\nSample rows:")
    print(df.head())


def show_extreme_years(yearly):
    max_row = yearly.loc[yearly["Total_Rainfall"].idxmax()]
    min_row = yearly.loc[yearly["Total_Rainfall"].idxmin()]

    print("\n========== PROJECT RAINFALL – Extreme Years ==========")
    print(f"Highest Rainfall Year: {int(max_row['Year'])} "
          f"→ {max_row['Total_Rainfall']:.2f} mm")
    print(f"Lowest  Rainfall Year: {int(min_row['Year'])} "
          f"→ {min_row['Total_Rainfall']:.2f} mm")


def print_menu():
    print("""
==================== PROJECT RAINFALL ====================
1) Show dataset info
2) Plot yearly total rainfall with trend line
3) Plot average monthly rainfall pattern
4) Show highest & lowest rainfall years
5) Predict future rainfall (with graph)
6) Exit
==========================================================
""")


# ===================== Main =====================

def main():
    clear_screen()
    print("============== PROJECT RAINFALL ==============\n")

    df = load_data()  # only file name asked here
    yearly = compute_yearly_total(df)
    monthly = compute_monthly_mean(df)

    while True:
        print_menu()
        choice = input("Your choice (1-6): ").strip()

        if choice == "1":
            show_basic_info(df, yearly)
            pause()

        elif choice == "2":
            plot_yearly_with_trend(yearly)
            pause()

        elif choice == "3":
            plot_monthly_pattern(monthly)
            pause()

        elif choice == "4":
            show_extreme_years(yearly)
            pause()

        elif choice == "5":
            try:
                years_ahead = int(input("Predict how many future years? "))
            except ValueError:
                print("[ERROR] Please enter a valid integer.")
                pause()
                continue

            if years_ahead <= 0:
                print("[ERROR] Number of years must be at least 1.")
                pause()
                continue

            model = train_linear_model(yearly)
            future_df = predict_future(yearly, model, years_ahead)
            plot_future_forecast(yearly, future_df, years_ahead)
            pause()

        elif choice == "6":
            print("\nThank you for using PROJECT RAINFALL. Goodbye!")
            break

        else:
            print("[ERROR] Invalid choice. Please select 1–6.")
            pause()


if __name__ == "__main__":
    main()
