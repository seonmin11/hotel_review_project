import pandas as pd
import matplotlib.pyplot as plt

# 한글 글꼴 설정 (윈도우: Malgun Gothic, 맥: AppleGothic)
plt.rcParams["font.family"] = ["Malgun Gothic", "AppleGothic", "Noto Sans CJK KR", "Noto Sans CJK JP"]
plt.rcParams["axes.unicode_minus"] = False
GREEN, GRAY, ORANGE, INK = "#2F7D5B", "#8B9A92", "#B5622E", "#12372A"

# 1. 데이터 불러오기: 한국과 영국 고객의 리뷰만 사용
df = pd.read_csv("data/Hotel_Reviews.csv")
df["국적"] = df["Reviewer_Nationality"].str.strip().map({"South Korea": "한국", "United Kingdom": "영국"})
df = df.dropna(subset=["국적"]).drop_duplicates()

# 앞뒤 공백을 없애고 소문자로 통일
df["부정"] = df["Negative_Review"].fillna("").str.strip().str.lower()
df["긍정"] = df["Positive_Review"].fillna("").str.strip().str.lower()
df = df[(df["부정"] != "") & (df["긍정"] != "")]
print("전체 리뷰 수")
print(df["국적"].value_counts())

# 2. 의미 없는 답변 거르기 (내용이 없어 불만이나 칭찬을 알 수 없는 답변)
no_negative = ["no negative", "all good", "nothing", "n a", "na", "nothing at all", "none", "nothing really",
               "nothing to dislike", "no complaints", "nothing not to like", "can t think of anything", "nothing all good"]
no_positive = ["no positive", "nothing"]

# 긍정과 부정을 따로 거른다
# (한쪽이 비었다고 고객을 통째로 빼면, 불만이 없는 고객의 칭찬까지 사라진다)
reviews = {
    "긍정": df[~df["긍정"].isin(no_positive)],
    "부정": df[~df["부정"].isin(no_negative)],
}

# 3. 주제별 단어 정하기 (단수형과 복수형을 모두 포함)
topics = {
    "위치·교통": r"\b(?:locations?|located|stations?|metro|tube|subway|central|centre|center)\b",
    "직원·서비스": r"\b(?:staffs?|receptions?|receptionists?|employees?|service)\b",
    "청결": r"\b(?:clean\w*|tidy|dirty|dust\w*)\b",
    "조식": r"\bbreakfasts?\b",
    "침대": r"\b(?:beds?|mattress\w*|pillows?)\b",
    "방 크기": r"\b(?:small\w*|tiny|cramped|narrow|size|big\w*|large\w*|spacious)\b",
    "욕실": r"\b(?:bathrooms?|showers?|toilets?|bath|bathtub)\b",
    "소음": r"\b(?:noise|noisy|loud|quiet)\b",
    "가격": r"\b(?:prices?|pricey|expensive|costs?|costly|overpriced|value)\b",
    "와이파이": r"\b(?:wifi|wi fi|internet)\b",
    "음식·바": r"\b(?:foods?|restaurants?|bars?|coffee|tea|drinks?)\b",
    "온도·냉난방": r"\b(?:air con\w*|aircon\w*|ac|heating|heater|hot|cold|temperature)\b",
    "주차": r"\bparking\b",
    "엘리베이터": r"\b(?:lifts?|elevators?)\b",
}


def compare(data, column):
    """국적별로 주제를 언급한 리뷰의 비율(%)과 차이를 구한다."""
    n = data["국적"].value_counts()
    rows = []
    for topic, words in topics.items():
        rate = data[column].str.contains(words).groupby(data["국적"]).mean()
        diff = rate["한국"] - rate["영국"]
        # 차이의 95% 신뢰구간: 0을 포함하면 차이가 있다고 말하기 어렵다
        error = 1.96 * sum(rate[c] * (1 - rate[c]) / n[c] for c in ["한국", "영국"]) ** 0.5
        # 언급이 10건도 안 되면 이 계산식이 정확하지 않으므로 판단하지 않는다
        mentions = min(round(rate[c] * n[c]) for c in ["한국", "영국"])
        if mentions < 10:
            judge = "언급이 적음"
        elif abs(diff) <= error:
            judge = "차이를 말하기 어려움"
        else:
            judge = "한국이 더 자주" if diff > 0 else "영국이 더 자주"
        rows.append([topic, rate["한국"] * 100, rate["영국"] * 100, diff * 100,
                     (diff - error) * 100, (diff + error) * 100, round(rate["한국"] * n["한국"]), judge])
    return pd.DataFrame(rows, columns=["주제", "한국", "영국", "차이", "하한", "상한", "한국언급수", "판단"]).set_index("주제")


results = []
for name, data in reviews.items():
    # 영국 고객은 영국 호텔 리뷰가 많아서, 영국 호텔만으로도 다시 비교한다
    uk_hotel = data[data["Hotel_Address"].str.endswith("United Kingdom")]
    for scope, part in [("전체 호텔", data), ("영국 호텔만", uk_hotel)]:
        count = part["국적"].value_counts()
        table = compare(part, name)
        print(f"\n[{name} 리뷰 / {scope}] 한국 {count['한국']:,}건, 영국 {count['영국']:,}건")
        print(table.round(1))
        results.append(table.round(1).reset_index().assign(리뷰=name, 범위=scope, 한국건수=count["한국"], 영국건수=count["영국"]))

result = pd.concat(results)
result.to_csv("data/result.csv", index=False, encoding="utf-8-sig")

# 4. 그래프: 주제별 언급 비율 비교
for name, filename in [("긍정", "positive"), ("부정", "negative")]:
    table = compare(reviews[name], name).sort_values("차이")
    count = reviews[name]["국적"].value_counts()
    fig, ax = plt.subplots(figsize=(9, 7))
    for y, (topic, row) in enumerate(table.iterrows()):
        ax.plot([row["영국"], row["한국"]], [y, y], color="#C9D3CD", linewidth=3, zorder=1)
        left, right = sorted(["한국", "영국"], key=lambda c: row[c])
        ax.text(row[left] - 0.02 * table["한국"].max(), y, f"{row[left]:.1f}", ha="right", va="center", color=INK, fontsize=9)
        ax.text(row[right] + 0.02 * table["한국"].max(), y, f"{row[right]:.1f}", ha="left", va="center", color=INK, fontsize=9)
    ax.scatter(table["한국"], range(len(table)), s=80, color=GREEN, zorder=2, label=f"한국 ({count['한국']:,}건)")
    ax.scatter(table["영국"], range(len(table)), s=80, color=GRAY, marker="s", zorder=2, label=f"영국 ({count['영국']:,}건)")
    ax.set_yticks(range(len(table)))
    ax.set_yticklabels(table.index)
    ax.set_xlim(-0.06 * table["한국"].max(), max(table["한국"].max(), table["영국"].max()) * 1.12)
    ax.set_xlabel(f"{name} 리뷰 100개 중 언급한 리뷰 수")
    ax.set_title(f"한국과 영국 고객이 {name} 리뷰에서 언급한 주제", loc="left", fontweight="bold", color=INK, pad=34)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1), ncol=2)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(f"images/{filename}.png", dpi=160)

# 5. 그래프: 차이와 95% 신뢰구간 (차이를 확인하기 어려운 주제도 빼지 않고 모두 표시)
order = result[(result["리뷰"] == "긍정") & (result["범위"] == "전체 호텔")].sort_values("차이")["주제"].tolist()
fig, axes = plt.subplots(2, 2, figsize=(12, 13), sharex=True, sharey=True)
for i, scope in enumerate(["전체 호텔", "영국 호텔만"]):
    for j, name in enumerate(["긍정", "부정"]):
        ax = axes[i][j]
        table = result[(result["리뷰"] == name) & (result["범위"] == scope)].set_index("주제").loc[order]
        ax.axvline(0, color=INK, linewidth=1.3)
        for y, (topic, row) in enumerate(table.iterrows()):
            colors = {"한국이 더 자주": (GREEN, GREEN), "영국이 더 자주": (ORANGE, ORANGE)}
            color, fill = colors.get(row["판단"], (GRAY, "white"))
            ax.plot([row["하한"], row["상한"]], [y, y], color=color, linewidth=3)
            ax.scatter(row["차이"], y, s=60, facecolor=fill, edgecolor=color, linewidth=2, zorder=3)
        ax.set_title(f"{name} 리뷰, {scope} (한국 {table['한국건수'].iloc[0]:,}건, 영국 {table['영국건수'].iloc[0]:,}건)",
                     loc="left", fontweight="bold", color=INK, fontsize=11)
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels(order)
        ax.grid(axis="x", color="#E8EEEA")
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.tick_params(axis="x", labelbottom=True)
for ax in axes[1]:
    ax.set_xlabel("언급 비율의 차이 (한국 - 영국, %p)")
labels = [("한국이 더 자주 언급", GREEN, GREEN), ("영국이 더 자주 언급", ORANGE, ORANGE), ("차이가 있다고 말하기 어려움 (0을 포함하거나 언급 10건 미만)", GRAY, "white")]
handles = [plt.Line2D([], [], color=c, linewidth=3, marker="o", markersize=8, markerfacecolor=f, markeredgewidth=2, label=t) for t, c, f in labels]
fig.suptitle("한국과 영국 고객의 차이와 95% 신뢰구간", x=0.02, ha="left", fontweight="bold", fontsize=16, color=INK)
fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.965), ncol=3, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2)
fig.savefig("images/confidence_interval.png", dpi=150)
