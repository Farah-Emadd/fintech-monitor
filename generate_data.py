import numpy as np
import pandas as pd

np.random.seed(42)
n = 500

platforms = ["iOS", "Android", "Web"]
channels = ["Bank Transfer", "Digital Wallet"]
providers = ["Bank Gateway A", "Wallet Hub B", "Clearing Node C"]
statuses = ["Success", "Stuck / Pending", "Failed"]
status_probs = np.array([0.77, 0.112, 0.118], dtype=float)
status_probs /= status_probs.sum()

reasons_map = {
    "Success": ["None"],
    "Stuck / Pending": ["Inter-Bank Sync Error", "Peak Hour Congestion", "Server Timeout"],
    "Failed": ["Inter-Bank Sync Error", "Server Timeout", "App Version Bug", "Peak Hour Congestion"],
}

error_codes_map = {
    "None": "000",
    "Inter-Bank Sync Error": "ERR_SYNC_502",
    "Server Timeout": "ERR_TMO_504",
    "Peak Hour Congestion": "ERR_CONG_429",
    "App Version Bug": "ERR_APP_400",
}

raw_p = np.array([
    1, 1, 1, 3, 2, 1, 1, 1,
    2, 4, 5, 3, 2, 2, 4, 6,
    11, 9, 10, 9, 11, 4, 5, 4,
], dtype=float)
hours = np.random.choice(np.arange(24), size=n, p=raw_p / raw_p.sum())
platform_col = np.random.choice(platforms, size=n)
channel_col = np.random.choice(channels, size=n)
provider_col = np.random.choice(providers, size=n)
status_col = np.random.choice(statuses, size=n, p=status_probs)

reason_col = []
error_code_col = []
latency_col = []
amount_col = []

for st, hr in zip(status_col, hours):
    r = np.random.choice(reasons_map[st])
    reason_col.append(r)
    error_code_col.append(error_codes_map[r])

    base_lat = np.random.normal(2400, 750)
    if 16 <= hr <= 20:
        base_lat += 950
    if st != "Success":
        base_lat += 650
    latency_col.append(max(350, int(round(base_lat))))

    amt = np.round(np.random.lognormal(mean=4.3, sigma=0.75), 2)
    amount_col.append(float(np.clip(amt, 10.0, 2500.0)))

df = pd.DataFrame({
    "transaction_id": [f"TXN-{10000 + i}" for i in range(n)],
    "hour": hours,
    "platform": platform_col,
    "channel": channel_col,
    "provider": provider_col,
    "status": status_col,
    "failure_reason": reason_col,
    "error_code": error_code_col,
    "amount": amount_col,
    "currency": "USD",
    "latency_ms": latency_col,
})

df.to_csv("transactions_data.csv", index=False)
print("Generated transactions_data.csv successfully:", df.shape)