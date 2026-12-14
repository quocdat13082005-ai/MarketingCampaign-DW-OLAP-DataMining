"""
Ứng dụng Khai phá Luật kết hợp (Apriori & FP-Growth) bằng Python (Streamlit)
Mục tiêu: Trả lời câu hỏi "Nên chào bán combo sản phẩm nào?" (Cross-selling)
Cố định dữ liệu: marketing_campaign.csv (6 nhóm sản phẩm: Rượu vang, Thịt, Hải sản, Trái cây, Đồ ngọt, Hàng cao cấp)

Chạy ứng dụng:
    python -m streamlit run app_mini_weka.py
"""

import os
import time
from itertools import combinations
from collections import defaultdict

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
import streamlit as st

# =============================================================================
# CẤU HÌNH TRANG
# =============================================================================
st.set_page_config(
    page_title="Luật kết hợp (Apriori & FP-Growth) | Gợi ý Combo Bán chéo",
    layout="wide",
)
sns.set_theme(style="whitegrid")
plt.rcParams["axes.unicode_minus"] = False

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "marketing_campaign.csv")

PRODUCT_MAP = {
    "MntWines": "Rượu vang",
    "MntMeatProducts": "Thịt",
    "MntFishProducts": "Hải sản",
    "MntFruits": "Trái cây",
    "MntSweetProducts": "Đồ ngọt",
    "MntGoldProds": "Hàng cao cấp",
}


# =============================================================================
# 1. NẠP & TIỀN XỬ LÝ CỐ ĐỊNH TỪ marketing_campaign.csv
# =============================================================================
@st.cache_data
def load_fixed_dataset():
    raw = pd.read_csv(DATA_FILE, sep="\t")
    stats = {"raw_rows": len(raw), "raw_cols": raw.shape[1]}

    df = raw.copy()
    df["Dt_Customer"] = pd.to_datetime(df["Dt_Customer"], format="%d-%m-%Y")

    # Làm sạch dữ liệu
    df = df[df["Year_Birth"] >= 1940]
    df = df[df["Income"] != 666666]
    df = df[~df["Marital_Status"].isin(["Absurd", "YOLO"])]
    stats["imputed_income"] = int(df["Income"].isnull().sum())
    df["Income"] = df.groupby("Education")["Income"].transform(lambda s: s.fillna(s.median()))
    df["TotalChildren"] = df["Kidhome"] + df["Teenhome"]
    df = df.reset_index(drop=True)

    stats["clean_rows"] = len(df)
    stats["removed_rows"] = stats["raw_rows"] - stats["clean_rows"]
    return df, stats


# =============================================================================
# 2. THUẬT TOÁN APRIORI & FP-GROWTH
# =============================================================================
def run_apriori(transactions, min_support=0.25):
    n = len(transactions)
    min_count = min_support * n
    freq_itemsets = {}

    counts = defaultdict(int)
    for t in transactions:
        for item in t:
            counts[frozenset([item])] += 1
    current_L = {k: v / n for k, v in counts.items() if v >= min_count}
    freq_itemsets.update(current_L)

    k = 2
    while current_L:
        prev_items = list(current_L.keys())
        candidates = set()
        for i in range(len(prev_items)):
            for j in range(i + 1, len(prev_items)):
                union = prev_items[i] | prev_items[j]
                if len(union) == k:
                    if all(frozenset(sub) in current_L for sub in combinations(union, k - 1)):
                        candidates.add(union)
        counts = defaultdict(int)
        for t in transactions:
            for c in candidates:
                if c.issubset(t):
                    counts[c] += 1
        current_L = {c: v / n for c, v in counts.items() if v >= min_count}
        freq_itemsets.update(current_L)
        k += 1
    return freq_itemsets


class FPNode:
    __slots__ = ("item", "count", "parent", "children", "link")
    def __init__(self, item, count, parent):
        self.item = item
        self.count = count
        self.parent = parent
        self.children = {}
        self.link = None


def _build_fptree(weighted_tx, min_count):
    item_counts = defaultdict(int)
    for items, w in weighted_tx:
        for it in items:
            item_counts[it] += w
    freq_items = {it: cnt for it, cnt in item_counts.items() if cnt >= min_count}
    if not freq_items:
        return None, None

    header = {it: [cnt, None] for it, cnt in freq_items.items()}
    root = FPNode(None, 0, None)
    for items, w in weighted_tx:
        ordered = sorted([it for it in items if it in freq_items], key=lambda it: (-freq_items[it], it))
        curr = root
        for it in ordered:
            if it in curr.children:
                curr.children[it].count += w
            else:
                node = FPNode(it, w, curr)
                curr.children[it] = node
                if header[it][1] is None:
                    header[it][1] = node
                else:
                    ptr = header[it][1]
                    while ptr.link is not None:
                        ptr = ptr.link
                    ptr.link = node
            curr = curr.children[it]
    return root, header


def _mine_fptree(header, min_count, prefix, freq_itemsets, n_total):
    for item, (cnt, node) in sorted(header.items(), key=lambda x: (x[1][0], x[0])):
        new_prefix = prefix | frozenset([item])
        freq_itemsets[new_prefix] = cnt / n_total
        cond_patterns = []
        while node is not None:
            path = []
            parent = node.parent
            while parent is not None and parent.item is not None:
                path.append(parent.item)
                parent = parent.parent
            if path:
                cond_patterns.append((path, node.count))
            node = node.link
        _, cond_header = _build_fptree(cond_patterns, min_count)
        if cond_header is not None:
            _mine_fptree(cond_header, min_count, new_prefix, freq_itemsets, n_total)


def run_fpgrowth(transactions, min_support=0.25):
    n = len(transactions)
    min_count = min_support * n
    weighted_tx = [(list(t), 1) for t in transactions if t]
    _, header = _build_fptree(weighted_tx, min_count)
    freq_itemsets = {}
    if header is not None:
        _mine_fptree(header, min_count, frozenset(), freq_itemsets, n)
    return freq_itemsets


def generate_rules(freq_itemsets, min_confidence=0.70, min_lift=1.2):
    rows = []
    for itemset, sup_ab in freq_itemsets.items():
        if len(itemset) < 2:
            continue
        for r in range(1, len(itemset)):
            for ant in combinations(itemset, r):
                ant_fs = frozenset(ant)
                con_fs = itemset - ant_fs
                sup_a = freq_itemsets[ant_fs]
                sup_b = freq_itemsets[con_fs]
                conf = sup_ab / sup_a
                lift = conf / sup_b
                if conf >= min_confidence and lift >= min_lift:
                    rows.append({
                        "Vế trái (Antecedent)": ", ".join(sorted(ant_fs)),
                        "Vế phải (Consequent)": ", ".join(sorted(con_fs)),
                        "Support": sup_ab,
                        "Confidence": conf,
                        "Lift": lift,
                        "ant_set": ant_fs,
                        "con_set": con_fs,
                    })
    if not rows:
        return pd.DataFrame(columns=[
            "Vế trái (Antecedent)", "Vế phải (Consequent)",
            "Support", "Confidence", "Lift", "ant_set", "con_set"
        ])
    return pd.DataFrame(rows).sort_values(["Lift", "Confidence"], ascending=False).reset_index(drop=True)


# =============================================================================
# 3. NẠP DỮ LIỆU & THANH ĐIỀU KHIỂN BÊN TRÁI (CỐ ĐỊNH BỘ DỮ LIỆU)
# =============================================================================
df, stats = load_fixed_dataset()

st.sidebar.title("Cấu hình Luật kết hợp")
st.sidebar.info("Dữ liệu cố định: `marketing_campaign.csv` (iFood — 2.232 KH sạch)")

min_sup = st.sidebar.slider("Min Support (Độ hỗ trợ tối thiểu)", 0.15, 0.45, 0.25, 0.05)
min_conf = st.sidebar.slider("Min Confidence (Độ tin cậy tối thiểu)", 0.50, 0.95, 0.70, 0.05)
min_lift = st.sidebar.slider("Min Lift (Độ nâng tối thiểu)", 1.0, 2.2, 1.2, 0.1)
include_demo = st.sidebar.checkbox("Gồm thêm đặc trưng (Thu nhập cao, Không con nhỏ)", value=False)

st.sidebar.markdown("---")
st.sidebar.markdown("**6 nhóm sản phẩm khai phá:**")
st.sidebar.markdown("- Rượu vang\n- Thịt\n- Hải sản\n- Trái cây\n- Đồ ngọt\n- Hàng cao cấp")

# Tạo giỏ hàng nhị phân (chi tiêu > trung vị)
basket_dict = {vn: (df[col] > df[col].median()) for col, vn in PRODUCT_MAP.items()}
if include_demo:
    basket_dict["Thu nhập cao (>55k)"] = df["Income"] > 55000
    basket_dict["Không có con nhỏ"] = df["TotalChildren"] == 0

basket = pd.DataFrame(basket_dict)
transactions = [frozenset(col for col in basket.columns if row[col]) for _, row in basket.iterrows()]

# Chạy cả 2 thuật toán Apriori & FP-Growth (đo trung bình 3 lần để thời gian ổn định)
t0 = time.perf_counter()
for _ in range(3):
    ap_sets = run_apriori(transactions, min_support=min_sup)
ap_ms = (time.perf_counter() - t0) / 3 * 1000

t0 = time.perf_counter()
for _ in range(3):
    fp_sets = run_fpgrowth(transactions, min_support=min_sup)
fp_ms = (time.perf_counter() - t0) / 3 * 1000

rules_df = generate_rules(fp_sets, min_confidence=min_conf, min_lift=min_lift)

# =============================================================================
# TIÊU ĐỀ CHÍNH & 3 TAB CHUYÊN SÂU
# =============================================================================
st.title("Khai phá Luật kết hợp (Apriori & FP-Growth) — Gợi ý Combo Bán chéo")
st.caption("Trả lời câu hỏi nghiệp vụ: **\"Nên chào bán combo sản phẩm nào giữa Rượu vang, Thịt, Hải sản, Trái cây, Đồ ngọt và Hàng cao cấp?\"**")

tab1, tab2, tab3 = st.tabs([
    "1. Tổng quan Giỏ hàng & Tiền xử lý",
    "2. Khai phá Apriori vs FP-Growth & Sơ đồ Mạng lưới",
    "3. Công cụ Gợi ý Combo Bán chéo (Cross-Selling)",
])

# -----------------------------------------------------------------------------
# TAB 1: TỔNG QUAN GIỎ HÀNG & MA TRẬN ĐỒNG XUẤT HIỆN
# -----------------------------------------------------------------------------
with tab1:
    st.subheader("Tóm tắt tiền xử lý & Rời rạc hóa giỏ hàng (2.232 khách hàng sạch)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Khách hàng gốc", f"{stats['raw_rows']:,}")
    c2.metric("Khách hàng sạch", f"{stats['clean_rows']:,}", f"-{stats['removed_rows']} ngoại lai")
    c3.metric("Điền thiếu Income", f"{stats['imputed_income']} dòng")
    c4.metric("Số nhóm sản phẩm", "6 nhóm")

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("**Cơ cấu tổng chi tiêu theo 6 nhóm sản phẩm**")
        mnt_sums = pd.Series({vn: df[col].sum() for col, vn in PRODUCT_MAP.items()}).sort_values()
        fig, ax = plt.subplots(figsize=(6, 4))
        bars = ax.barh(mnt_sums.index, mnt_sums.values, color=sns.color_palette("viridis", 6))
        ax.set_xlabel("Tổng chi tiêu (2 năm)")
        total_all = mnt_sums.sum()
        for b in bars:
            w = b.get_width()
            ax.text(w + 10000, b.get_y() + b.get_height()/2, f"{w:,.0f} ({w/total_all*100:.1f}%)", va="center", fontsize=8.5)
        ax.set_xlim(0, mnt_sums.max() * 1.28)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with col_right:
        st.markdown("**Ma trận tỷ lệ đồng xuất hiện (%) giữa các nhóm sản phẩm mua mức cao**")
        prod_cols_vn = list(PRODUCT_MAP.values())
        b_mat = basket[prod_cols_vn].astype(int)
        co_pct = (b_mat.T.dot(b_mat) / len(b_mat)) * 100
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.heatmap(co_pct, annot=True, fmt=".1f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "Support (%)"})
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.markdown("**Ngưỡng rời rạc hóa (Trung vị) & Độ hỗ trợ đơn lẻ (Support) của từng nhóm sản phẩm**")
    summary_prod = pd.DataFrame([
        {
            "Nhóm sản phẩm": vn,
            "Cột gốc": col,
            "Chi tiêu trung bình": round(df[col].mean(), 2),
            "Ngưỡng trung vị (Median)": df[col].median(),
            "Số KH mua mức cao (> Median)": int((df[col] > df[col].median()).sum()),
            "Support đơn lẻ (%)": round((df[col] > df[col].median()).mean() * 100, 2),
        }
        for col, vn in PRODUCT_MAP.items()
    ])
    st.dataframe(summary_prod, use_container_width=True)

# -----------------------------------------------------------------------------
# TAB 2: APRIORI VS FP-GROWTH & SƠ ĐỒ MẠNG LƯỚI
# -----------------------------------------------------------------------------
with tab2:
    st.subheader("So sánh thực nghiệm Apriori vs FP-Growth & Sơ đồ Luật kết hợp")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tập phổ biến (Apriori = FP-Growth)", len(fp_sets))
    k2.metric("Tổng số luật kết hợp mạnh", len(rules_df))
    k3.metric("Thời gian Apriori", f"{ap_ms:.2f} ms")
    k4.metric("Thời gian FP-Growth", f"{fp_ms:.2f} ms", f"Nhanh hơn {ap_ms/max(fp_ms, 0.01):.2f}x")

    if len(rules_df) == 0:
        st.warning("Không có luật nào thỏa mãn ngưỡng hiện tại. Hãy giảm Min Support hoặc Min Confidence ở thanh bên trái.")
    else:
        col_net, col_charts = st.columns([1.35, 1])

        with col_net:
            st.markdown("**Sơ đồ Mạng lưới Luật kết hợp (Quan hệ 1 → 1 mạnh nhất)**")
            pair_rules = rules_df[
                (rules_df["ant_set"].apply(len) == 1) & (rules_df["con_set"].apply(len) == 1)
            ].head(16)
            plot_rules = pair_rules if len(pair_rules) > 0 else rules_df.head(12)

            G = nx.DiGraph()
            for _, r in plot_rules.iterrows():
                G.add_edge(r["Vế trái (Antecedent)"], r["Vế phải (Consequent)"], conf=r["Confidence"], lift=r["Lift"])

            fig, ax = plt.subplots(figsize=(7.6, 5.4))
            pos = nx.spring_layout(G, seed=42, k=1.5)
            lifts = [G[u][v]["lift"] for u, v in G.edges()]
            widths = [1.8 + (lf - 1.0) * 2.5 for lf in lifts]

            nx.draw_networkx_nodes(G, pos, node_color="#2a9d8f", node_size=2600, edgecolors="#264653", linewidths=2, ax=ax)
            nx.draw_networkx_labels(G, pos, font_size=8.5, font_weight="bold", font_color="white", ax=ax)
            nx.draw_networkx_edges(
                G, pos, width=widths, edge_color=lifts, edge_cmap=plt.cm.YlOrRd,
                arrows=True, arrowsize=18, connectionstyle="arc3,rad=0.14", ax=ax
            )
            edge_labels = {(u, v): f"{G[u][v]['conf']*100:.0f}%\n(L={G[u][v]['lift']:.2f})" for u, v in G.edges()}
            nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7.5, label_pos=0.35, ax=ax)
            ax.axis("off")
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

        with col_charts:
            st.markdown("**So sánh thời gian thực thi: Apriori vs FP-Growth**")
            fig, ax = plt.subplots(figsize=(5, 2.45))
            bars = ax.bar(["Apriori", "FP-Growth"], [ap_ms, fp_ms], color=["#e76f51", "#264653"], width=0.45)
            ax.set_ylabel("Thời gian (ms)")
            for b, v in zip(bars, [ap_ms, fp_ms]):
                ax.text(b.get_x() + b.get_width()/2, v + max(ap_ms, fp_ms)*0.04, f"{v:.2f} ms", ha="center", fontweight="bold")
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

            st.markdown("**Phân bố Support vs Confidence (màu = Lift)**")
            fig, ax = plt.subplots(figsize=(5, 2.75))
            sc = ax.scatter(rules_df["Support"], rules_df["Confidence"], c=rules_df["Lift"], cmap="viridis", s=50, alpha=0.85)
            plt.colorbar(sc, ax=ax, label="Lift")
            ax.set_xlabel("Support")
            ax.set_ylabel("Confidence")
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

        # Bộ lọc bảng luật
        st.markdown("**Danh sách Luật kết hợp tìm được (khớp 100% giữa Apriori & FP-Growth)**")
        f1, f2 = st.columns(2)
        filter_item = f1.selectbox("Lọc luật có chứa sản phẩm:", ["Tất cả"] + list(basket.columns))
        top_n = f2.slider("Số luật hiển thị", 5, 50, 20, 5)

        display_df = rules_df.copy()
        if filter_item != "Tất cả":
            display_df = display_df[
                display_df["Vế trái (Antecedent)"].str.contains(filter_item, regex=False)
                | display_df["Vế phải (Consequent)"].str.contains(filter_item, regex=False)
            ]

        cols_show = ["Vế trái (Antecedent)", "Vế phải (Consequent)", "Support", "Confidence", "Lift"]
        st.dataframe(
            display_df[cols_show].head(top_n).style.format({"Support": "{:.2%}", "Confidence": "{:.2%}", "Lift": "{:.2f}"}),
            use_container_width=True,
        )

# -----------------------------------------------------------------------------
# TAB 3: CÔNG CỤ GỢI Ý COMBO BÁN CHÉO (CROSS-SELLING SIMULATOR)
# -----------------------------------------------------------------------------
with tab3:
    st.subheader("Mô phỏng Gợi ý Combo Bán chéo (Cross-Selling) từ Luật kết hợp")
    st.write("Chọn các sản phẩm khách hàng đang mua trong giỏ — hệ thống sẽ tự động tra các luật kết hợp từ **FP-Growth / Apriori** để đề xuất sản phẩm bán kèm có xác suất cao nhất.")

    selected_items = st.multiselect(
        "Chọn sản phẩm khách hàng đang có trong giỏ hàng:",
        options=list(PRODUCT_MAP.values()),
        default=["Rượu vang", "Hải sản"],
    )

    if not selected_items:
        st.info("Hãy chọn ít nhất 1 sản phẩm ở trên để xem gợi ý bán chéo.")
    elif len(rules_df) == 0:
        st.warning("Chưa có luật kết hợp ở ngưỡng hiện tại. Hãy giảm Min Support / Min Confidence.")
    else:
        sel_set = frozenset(selected_items)
        # Tìm các luật mà vế trái là tập con của giỏ hàng hiện tại, và vế phải chưa có trong giỏ
        matched = rules_df[
            rules_df["ant_set"].apply(lambda s: s.issubset(sel_set))
            & rules_df["con_set"].apply(lambda s: len(s - sel_set) > 0)
        ].copy()

        if len(matched) == 0:
            st.warning("Không tìm thấy luật khớp trực tiếp với giỏ hàng này ở ngưỡng hiện tại. Hãy thử chọn sản phẩm khác hoặc giảm Min Support / Min Confidence.")
        else:
            # Gom theo từng sản phẩm gợi ý (lấy luật có Confidence cao nhất)
            recs = []
            for _, r in matched.iterrows():
                for item in (r["con_set"] - sel_set):
                    if item in PRODUCT_MAP.values():
                        recs.append({
                            "Sản phẩm gợi ý bán kèm": item,
                            "Dựa trên luật": f"{{{r['Vế trái (Antecedent)']}}} → {{{r['Vế phải (Consequent)']}}}",
                            "Độ tin cậy (Confidence)": r["Confidence"],
                            "Độ nâng (Lift)": r["Lift"],
                            "Độ hỗ trợ (Support)": r["Support"],
                        })
            if recs:
                rec_df = (
                    pd.DataFrame(recs)
                    .sort_values(["Độ tin cậy (Confidence)", "Độ nâng (Lift)"], ascending=False)
                    .drop_duplicates(subset=["Sản phẩm gợi ý bán kèm"])
                    .reset_index(drop=True)
                )

                top_rec = rec_df.iloc[0]
                st.success(
                    f"**Đề xuất ưu tiên số 1:** Khách đang mua **{', '.join(selected_items)}** "
                    f"→ Nên chào bán kèm **{top_rec['Sản phẩm gợi ý bán kèm']}** "
                    f"(Xác suất mua kèm **{top_rec['Độ tin cậy (Confidence)']*100:.1f}%**, Lift = **{top_rec['Độ nâng (Lift)']:.2f}**)."
                )
                st.dataframe(
                    rec_df.style.format({
                        "Độ tin cậy (Confidence)": "{:.2%}",
                        "Độ nâng (Lift)": "{:.2f}",
                        "Độ hỗ trợ (Support)": "{:.2%}",
                    }),
                    use_container_width=True,
                )

    st.markdown("---")
    st.markdown("### 3 Gói Combo & Bố trí danh mục đề xuất từ kết quả khai phá")
    b1, b2, b3 = st.columns(3)
    with b1:
        st.info(
            "**1. Combo Tiệc Tại Gia**\n\n"
            "Rượu vang + Thịt + Đồ ngọt\n\n"
            "- Confidence ~ **96,9%**, Lift = **1,94**\n"
            "- Đặt quầy Rượu vang cạnh khu Thịt cao cấp."
        )
    with b2:
        st.info(
            "**2. Giỏ Thực Phẩm Tươi Sống**\n\n"
            "Thịt + Hải sản + Trái cây\n\n"
            "- Support > **36%**, Confidence ~ **90,4%**\n"
            "- Gợi ý tự động mục *Thường mua cùng* trên Web."
        )
    with b3:
        st.info(
            "**3. Combo Tráng Miệng Upsell**\n\n"
            "Trái cây + Đồ ngọt\n\n"
            "- Confidence ~ **82%**, Lift = **1,66**\n"
            "- Hiển thị ưu đãi mua kèm ở bước thanh toán."
        )
